"""Trend-following indicators: moving average deviation and momentum."""

from __future__ import annotations

import pandas as pd


def price_vs_ma(close: pd.Series, window: int) -> pd.Series:
    """Price deviation from moving average: ``close / MA - 1``."""
    ma = close.rolling(window=window, min_periods=window).mean()
    return close / ma - 1


def ma_cross(fast: pd.Series, slow: pd.Series) -> pd.Series:
    """Moving average crossover signal: ``fast / slow - 1``."""
    return fast / slow - 1


def momentum(close: pd.Series, window: int) -> pd.Series:
    """Simple price momentum: ``close / close.shift(window) - 1``.

    Identical to ``rolling_return`` but placed here for semantic clarity.
    """
    return close / close.shift(window) - 1


def compute_all_trends(
    close: pd.Series,
    ma_windows: list[int] | None = None,
    momentum_windows: list[int] | None = None,
) -> pd.DataFrame:
    """Compute a suite of trend indicators.

    Returns:
        DataFrame with columns like ``price_vs_ma20``, ``mom_20d``, etc.
    """
    if ma_windows is None:
        ma_windows = [20, 60]
    if momentum_windows is None:
        momentum_windows = [20, 60, 120]

    out = pd.DataFrame(index=close.index)

    # Price vs MA
    mas: dict[int, pd.Series] = {}
    for w in ma_windows:
        mas[w] = close.rolling(window=w, min_periods=w).mean()
        out[f"price_vs_ma{w}"] = close / mas[w] - 1

    # MA crossover (fast / slow - 1)
    if len(ma_windows) >= 2:
        fast_w, slow_w = sorted(ma_windows)[:2]
        out[f"ma{fast_w}_vs_ma{slow_w}"] = mas[fast_w] / mas[slow_w] - 1

    # Momentum
    for w in momentum_windows:
        out[f"mom_{w}d"] = momentum(close, w)

    return out
