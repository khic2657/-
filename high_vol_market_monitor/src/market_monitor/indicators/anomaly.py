"""Anomaly detection indicators for high-volatility assets.

Detects return anomalies, volume spikes, new highs/lows, and VIX panic
moves.  All functions return boolean Series/DataFrames aligned to the
input index.  No look-ahead bias is introduced.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from market_monitor.utils.config_loader import load_yaml, resolve_config_path
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)

# ── Default config values ─────────────────────────────────────────────

_DEFAULT_ANOMALY_CFG: dict = {
    "zscore_lookback": 60,
    "volume_zscore_lookback": 20,
    "large_move_threshold": 2.0,
    "new_high_low_window": 20,
}


def _load_anomaly_config(config: dict | None = None) -> dict:
    """Return anomaly sub-config, merging caller overrides on top of defaults.

    Resolution order:
        1. Built-in defaults above.
        2. ``config/indicator_config.yaml`` ``anomaly`` section (if file exists).
        3. Caller-supplied *config* dict (highest priority).
    """
    merged = dict(_DEFAULT_ANOMALY_CFG)

    # Try loading from YAML
    try:
        cfg_path = resolve_config_path("indicator_config.yaml")
        full_cfg = load_yaml(cfg_path)
        if "anomaly" in full_cfg and isinstance(full_cfg["anomaly"], dict):
            merged.update(full_cfg["anomaly"])
    except FileNotFoundError:
        pass  # Use built-in defaults

    # Caller overrides
    if config is not None:
        # Accept either a full top-level config (with "anomaly" key) or
        # an anomaly-specific sub-dict.
        if "anomaly" in config:
            merged.update(config["anomaly"])
        else:
            merged.update(config)

    return merged


# ── Core detection functions ──────────────────────────────────────────


def detect_return_anomaly(
    close: pd.Series,
    lookback: int = 60,
    threshold: float = 2.0,
) -> pd.Series:
    """Detect return anomalies via Z-score of daily returns.

    A day is flagged as anomalous when the absolute Z-score of its daily
    return (computed over the trailing *lookback* window) exceeds
    *threshold*.

    Args:
        close: Close price series (sorted by date).
        lookback: Rolling window for mean / std of returns.
        threshold: Z-score threshold (standard deviations).

    Returns:
        Boolean Series — ``True`` where the daily return is anomalous.
        Rows with insufficient history (NaN) are ``False``.
    """
    daily_ret = close.pct_change()
    rolling_mean = daily_ret.rolling(window=lookback, min_periods=lookback).mean()
    rolling_std = daily_ret.rolling(window=lookback, min_periods=lookback).std()

    # Avoid division by zero — treat zero-std as NaN (no anomaly)
    rolling_std_safe = rolling_std.replace(0, np.nan)
    zscore = (daily_ret - rolling_mean) / rolling_std_safe

    result = zscore.abs() > threshold
    # NaN z-scores → False (not enough data)
    result = result.fillna(False)
    return result


def detect_volume_anomaly(
    volume: pd.Series,
    lookback: int = 20,
    threshold: float = 2.0,
) -> pd.Series:
    """Detect volume spikes via Z-score.

    A day is flagged when the volume Z-score over the trailing
    *lookback* window exceeds *threshold*.

    Args:
        volume: Volume series (sorted by date).
        lookback: Rolling window for mean / std of volume.
        threshold: Z-score threshold.

    Returns:
        Boolean Series — ``True`` on volume spikes.
    """
    vol = volume.astype(float)
    rolling_mean = vol.rolling(window=lookback, min_periods=lookback).mean()
    rolling_std = vol.rolling(window=lookback, min_periods=lookback).std()

    rolling_std_safe = rolling_std.replace(0, np.nan)
    zscore = (vol - rolling_mean) / rolling_std_safe

    result = zscore.abs() > threshold
    result = result.fillna(False)
    return result


def detect_new_high_low(
    close: pd.Series,
    window: int = 20,
) -> pd.DataFrame:
    """Detect new rolling highs and lows.

    Args:
        close: Close price series.
        window: Lookback window for computing rolling max / min.

    Returns:
        DataFrame with two boolean columns:
        - ``new_high``: ``True`` when today's close equals the rolling max.
        - ``new_low``: ``True`` when today's close equals the rolling min.
        Rows with insufficient history are ``False``.
    """
    rolling_max = close.rolling(window=window, min_periods=window).max()
    rolling_min = close.rolling(window=window, min_periods=window).min()

    new_high = (close >= rolling_max).fillna(False)
    new_low = (close <= rolling_min).fillna(False)

    return pd.DataFrame({"new_high": new_high, "new_low": new_low})


def detect_vix_spike(
    vix_level: pd.Series,
    vix_change: pd.Series,
    level_threshold: float = 30.0,
    change_threshold: float = 5.0,
) -> pd.Series:
    """Detect VIX panic spikes.

    A day is flagged when *either*:
    - The VIX level exceeds *level_threshold*, OR
    - The single-day VIX change exceeds *change_threshold*.

    Args:
        vix_level: VIX level series.
        vix_change: Single-day change in VIX (absolute).
        level_threshold: Level above which to flag.
        change_threshold: Single-day change above which to flag.

    Returns:
        Boolean Series — ``True`` on panic days.
    """
    level_flag = vix_level > level_threshold
    change_flag = vix_change.abs() > change_threshold
    result = (level_flag | change_flag).fillna(False)
    return result


def compute_all_anomalies(
    asset_df: pd.DataFrame,
    config: dict | None = None,
) -> pd.DataFrame:
    """Compute all anomaly signals for a single asset.

    Adds the following columns to *asset_df*:
    - ``anomaly`` (bool): ``True`` if any anomaly is detected.
    - ``anomaly_type`` (str): One of ``'return'``, ``'volume'``, ``'high'``,
      ``'low'``, ``'vix_spike'``, or ``''`` (empty — no anomaly).

    When multiple anomaly types fire on the same row, the *first* match
    in priority order wins: ``vix_spike > return > volume > high > low``.

    Args:
        asset_df: Single-asset daily DataFrame (must contain ``close``).
        config: Optional anomaly config overrides.

    Returns:
        DataFrame with ``anomaly`` and ``anomaly_type`` columns appended.
    """
    cfg = _load_anomaly_config(config)

    close = asset_df["close"].reset_index(drop=True)
    result = asset_df.reset_index(drop=True).copy()

    # ── Return anomaly ────────────────────────────────────────────────
    return_anom = detect_return_anomaly(
        close,
        lookback=cfg["zscore_lookback"],
        threshold=cfg["large_move_threshold"],
    )

    # ── Volume anomaly ────────────────────────────────────────────────
    if "volume" in asset_df.columns:
        volume = asset_df["volume"].reset_index(drop=True).astype(float)
        volume_anom = detect_volume_anomaly(
            volume,
            lookback=cfg["volume_zscore_lookback"],
            threshold=cfg["large_move_threshold"],
        )
    else:
        volume_anom = pd.Series(False, index=close.index)

    # ── New high / low ────────────────────────────────────────────────
    hl = detect_new_high_low(close, window=cfg["new_high_low_window"])

    # ── VIX spike (only for VIX-type assets) ──────────────────────────
    asset_id = asset_df["asset"].iloc[0] if "asset" in asset_df.columns else ""
    is_vix_asset = asset_id in ("VIX", "CHINA_OPTION_IV", "COMMODITY_OPTION_IV")

    if is_vix_asset:
        # Compute single-day absolute change in close (proxy for vix_change)
        vix_change = close - close.shift(1)
        vix_anom = detect_vix_spike(close, vix_change)
    else:
        vix_anom = pd.Series(False, index=close.index)

    # ── Combine — priority order ──────────────────────────────────────
    anomaly = vix_anom | return_anom | volume_anom | hl["new_high"] | hl["new_low"]

    anomaly_type = pd.Series("", index=close.index)
    anomaly_type = anomaly_type.where(~vix_anom, "vix_spike")
    anomaly_type = anomaly_type.where(~(return_anom & (anomaly_type == "")), "return")
    anomaly_type = anomaly_type.where(~(volume_anom & (anomaly_type == "")), "volume")
    anomaly_type = anomaly_type.where(~(hl["new_high"] & (anomaly_type == "")), "high")
    anomaly_type = anomaly_type.where(~(hl["new_low"] & (anomaly_type == "")), "low")

    result["anomaly"] = anomaly
    result["anomaly_type"] = anomaly_type
    return result
