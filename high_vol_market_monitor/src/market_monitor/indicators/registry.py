"""Indicator registry — computes all Phase 1 indicators for a given asset
and returns a unified DataFrame.

This is the main entry point called by analysis / scoring layers.
"""

from __future__ import annotations

import pandas as pd

from market_monitor.indicators.returns import compute_all_returns
from market_monitor.indicators.volatility import compute_all_volatility
from market_monitor.indicators.trend import compute_all_trends
from market_monitor.indicators.correlation import rolling_correlation, relative_strength
from market_monitor.indicators.options import volatility_index_return, volatility_stress_flag
from market_monitor.indicators.anomaly import compute_all_anomalies
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)

# ── Composite name → sector / asset_class resolution ─────────────────
# Maps synthetic aggregate names (used in cross_asset.pairs config) to
# a filter that selects the underlying individual assets.
_COMPOSITE_SECTOR_MAP: dict[str, tuple[str, str]] = {
    "commodity_avg":          ("asset_class", "commodity"),
    "equity_avg":             ("asset_class", "equity_index"),
    "black_avg":              ("sector", "black_commodities"),
    "industrial_metals_avg":  ("sector", "industrial_metals"),
    "china_equity_avg":       ("sector", "china_equity"),
    "us_equity_avg":          ("sector", "us_equity"),
}


def _resolve_close_series(
    df: pd.DataFrame,
    name: str,
) -> pd.Series | None:
    """Return a close-price series for *name*.

    If *name* is a real asset symbol present in ``df["asset"]``, return
    its close column sorted by date.  If it is a composite name (e.g.
    ``commodity_avg``), compute the cross-sectional mean of close prices
    for the matching sector / asset_class, grouped by date.

    Returns ``None`` when no data can be resolved.
    """
    if name in df["asset"].unique():
        sub = df[df["asset"] == name].sort_values("date")
        return sub["close"].reset_index(drop=True)

    if name in _COMPOSITE_SECTOR_MAP:
        col, val = _COMPOSITE_SECTOR_MAP[name]
        sub = df[df[col] == val]
        if sub.empty:
            logger.warning("No data for composite '%s' (%s=%s)", name, col, val)
            return None
        avg = sub.groupby("date")["close"].mean().sort_index()
        return avg.reset_index(drop=True)

    logger.warning("Unknown asset/composite name: '%s'", name)
    return None


def _resolve_dates(df: pd.DataFrame, name: str) -> pd.Series:
    """Return the date series aligned with the resolved close series."""
    if name in df["asset"].unique():
        sub = df[df["asset"] == name].sort_values("date")
        return sub["date"].reset_index(drop=True)

    if name in _COMPOSITE_SECTOR_MAP:
        col, val = _COMPOSITE_SECTOR_MAP[name]
        sub = df[df[col] == val]
        dates = sub.groupby("date")["close"].mean().sort_index().index
        return pd.Series(dates).reset_index(drop=True)

    return pd.Series(dtype="datetime64[ns]")


def compute_asset_indicators(
    asset_df: pd.DataFrame,
    return_windows: list[int] | None = None,
    vol_windows: list[int] | None = None,
    ma_windows: list[int] | None = None,
    momentum_windows: list[int] | None = None,
) -> pd.DataFrame:
    """Compute all Phase 1 indicators for a single asset.

    The input *asset_df* must contain at least ``date`` and ``close``
    columns and be sorted by date.

    Args:
        asset_df: Single-asset daily DataFrame.
        return_windows: Override return windows.
        vol_windows: Override vol windows.
        ma_windows: Override MA windows.
        momentum_windows: Override momentum windows.

    Returns:
        DataFrame with original columns plus all indicator columns,
        keyed by ``date``.
    """
    close = asset_df["close"].reset_index(drop=True)
    dates = asset_df["date"].reset_index(drop=True)

    ret_df = compute_all_returns(close, dates, return_windows)
    vol_df = compute_all_volatility(close, vol_windows)
    trend_df = compute_all_trends(close, ma_windows, momentum_windows)

    # ── Derived columns needed by scoring / snapshot ──────────────────
    extra = pd.DataFrame(index=close.index)

    # 5-day absolute change in close price (for VIX/IV scoring)
    extra["abs_change_5d"] = close - close.shift(5)

    # 5-day percentage change in volume (for equity sentiment scoring)
    if "volume" in asset_df.columns:
        volume = asset_df["volume"].reset_index(drop=True).astype(float)
        extra["volume_pct_change_5d"] = volume / volume.shift(5) - 1
    else:
        extra["volume_pct_change_5d"] = 0.0

    result = pd.concat(
        [asset_df.reset_index(drop=True), ret_df, vol_df, trend_df, extra],
        axis=1,
    )

    # ── Anomaly detection ─────────────────────────────────────────────
    anomaly_df = compute_all_anomalies(result)
    # compute_all_anomalies returns a copy with anomaly + anomaly_type cols
    result["anomaly"] = anomaly_df["anomaly"]
    result["anomaly_type"] = anomaly_df["anomaly_type"]

    return result


def compute_universe_indicators(
    df: pd.DataFrame,
    **kwargs,
) -> pd.DataFrame:
    """Compute indicators for every asset in a long-format DataFrame.

    Args:
        df: Canonical daily-bars DataFrame.
        **kwargs: Forwarded to :func:`compute_asset_indicators`.

    Returns:
        DataFrame with all indicator columns appended.
    """
    parts: list[pd.DataFrame] = []
    for asset, grp in df.groupby("asset"):
        part = compute_asset_indicators(grp.sort_values("date").reset_index(drop=True), **kwargs)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def compute_cross_asset_indicators(
    df: pd.DataFrame,
    pairs_config: list[list[str]],
    corr_window: int = 60,
    strength_window: int = 20,
) -> pd.DataFrame:
    """Compute cross-asset correlation and relative-strength indicators.

    Args:
        df: Long-format daily-bars DataFrame (must contain ``date``,
            ``asset``, ``close`` columns).
        pairs_config: List of ``[asset_a, asset_b]`` pairs from config.
            Each element can be a real asset symbol or a composite name
            (e.g. ``commodity_avg``, ``equity_avg``).
        corr_window: Rolling window for correlation (default 60).
        strength_window: Rolling window for relative strength (default 20).

    Returns:
        DataFrame indexed by date with columns like
        ``{a}__{b}__corr_60d`` and ``{a}__{b}__rel_strength_20d``
        for each pair.
    """
    # Build a date-indexed DataFrame of resolved close series
    close_map: dict[str, pd.Series] = {}
    date_series: pd.Series | None = None

    all_names: set[str] = set()
    for pair in pairs_config:
        all_names.update(pair)

    for name in all_names:
        s = _resolve_close_series(df, name)
        if s is not None and not s.empty:
            close_map[name] = s
            if date_series is None:
                date_series = _resolve_dates(df, name)

    if date_series is None or not close_map:
        logger.warning("No resolvable data for any cross-asset pairs")
        return pd.DataFrame()

    result = pd.DataFrame({"date": date_series})

    for pair in pairs_config:
        if len(pair) != 2:
            logger.warning("Invalid pair (expected 2 elements): %s", pair)
            continue
        a, b = pair
        if a not in close_map or b not in close_map:
            logger.warning("Skipping pair [%s, %s]: missing data", a, b)
            continue

        ca, cb = close_map[a], close_map[b]
        # Align lengths (composites may have different lengths)
        min_len = min(len(ca), len(cb))
        ca = ca.iloc[:min_len]
        cb = cb.iloc[:min_len]

        pair_label = f"{a}__{b}"

        # Rolling correlation on daily returns
        ret_a = ca.pct_change()
        ret_b = cb.pct_change()
        result[f"{pair_label}__corr_{corr_window}d"] = rolling_correlation(
            ret_a, ret_b, window=corr_window,
        )

        # Relative strength (close-price based)
        result[f"{pair_label}__rel_strength_{strength_window}d"] = relative_strength(
            ca, cb, window=strength_window,
        )

    return result


def compute_options_indicators(
    df: pd.DataFrame,
    options_config: dict,
) -> pd.DataFrame:
    """Compute options / volatility-index indicators.

    Args:
        df: Long-format daily-bars DataFrame.
        options_config: The ``options`` section from indicator config.
            Expected keys: ``volatility_indices`` (list of symbols),
            ``stress_zscore_threshold`` (float, default 1.5).

    Returns:
        DataFrame indexed by date with columns like
        ``{sym}__iv_return_1d`` and ``{sym}__stress_flag``
        for each volatility index.
    """
    vol_indices: list[str] = options_config.get("volatility_indices", [])
    threshold: float = options_config.get("stress_zscore_threshold", 1.5)

    if not vol_indices:
        logger.warning("No volatility_indices in options config")
        return pd.DataFrame()

    # Use one reference symbol to build the date index
    ref_sym = vol_indices[0]
    ref_sub = df[df["asset"] == ref_sym].sort_values("date")
    if ref_sub.empty:
        logger.warning("No data for reference volatility index '%s'", ref_sym)
        return pd.DataFrame()

    result = pd.DataFrame({"date": ref_sub["date"].reset_index(drop=True)})

    for sym in vol_indices:
        sub = df[df["asset"] == sym].sort_values("date").reset_index(drop=True)
        if sub.empty:
            logger.warning("No data for volatility index '%s', skipping", sym)
            continue

        iv = sub["close"]
        result[f"{sym}__iv_return_1d"] = volatility_index_return(iv, period=1)
        result[f"{sym}__stress_flag"] = volatility_stress_flag(
            iv, lookback=252, threshold=threshold,
        ).astype(float)  # float so it can live in a numeric DataFrame

    return result
