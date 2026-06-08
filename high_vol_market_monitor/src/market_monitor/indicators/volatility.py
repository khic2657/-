"""Realized volatility and related indicators.

All computations use **past data only** — no look-ahead.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def realized_volatility(
    close: pd.Series,
    window: int = 20,
    annualize: bool = True,
    annualization_factor: int = 252,
) -> pd.Series:
    """Rolling realized volatility from log returns.

    Args:
        close: Close price series.
        window: Lookback window in trading days.
        annualize: Whether to annualize.
        annualization_factor: Trading days per year (default 252).

    Returns:
        Annualized (or not) realized vol series.
    """
    log_ret = np.log(close / close.shift(1))
    vol = log_ret.rolling(window=window, min_periods=window).std()
    if annualize:
        vol = vol * np.sqrt(annualization_factor)
    return vol


def volatility_percentile(
    vol: pd.Series,
    lookback: int = 252,
) -> pd.Series:
    """Rolling percentile rank of current vol within *lookback* window.

    Output in [0, 1].
    """
    return vol.rolling(window=lookback, min_periods=lookback).apply(
        lambda x: pd.Series(x).rank(pct=True).iloc[-1],
        raw=False,
    )


def volatility_zscore(
    vol: pd.Series,
    lookback: int = 252,
) -> pd.Series:
    """Rolling z-score of volatility.

    Returns NaN (not inf) when std == 0 within the lookback window.
    """
    mean = vol.rolling(window=lookback, min_periods=lookback).mean()
    std = vol.rolling(window=lookback, min_periods=lookback).std()
    # Replace zero std with NaN to avoid inf
    std = std.replace(0, np.nan)
    return (vol - mean) / std


def volatility_change(vol: pd.Series, period: int = 5) -> pd.Series:
    """Change in volatility over *period* days (absolute change)."""
    return vol - vol.shift(period)


# ── Convenience ──────────────────────────────────────────────────────

def compute_all_volatility(
    close: pd.Series,
    windows: list[int] | None = None,
    annualization_factor: int = 252,
    percentile_lookback: int = 252,
) -> pd.DataFrame:
    """Compute a suite of volatility indicators.

    Returns:
        DataFrame with columns like ``rv_20d``, ``rv_60d``, ``rv_pct``, ``rv_zscore``.
    """
    if windows is None:
        windows = [20, 60]

    out = pd.DataFrame(index=close.index)
    for w in windows:
        out[f"rv_{w}d"] = realized_volatility(close, w, annualize=True,
                                               annualization_factor=annualization_factor)

    # Use the shortest window vol for percentile / z-score
    primary_vol = out[f"rv_{windows[0]}d"]
    out["rv_pct"] = volatility_percentile(primary_vol, percentile_lookback)
    out["rv_zscore"] = volatility_zscore(primary_vol, percentile_lookback)
    out["rv_change_5d"] = volatility_change(primary_vol, 5)
    return out
