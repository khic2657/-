"""Cross-asset correlation and relative-strength indicators."""

from __future__ import annotations

import numpy as np
import pandas as pd


def rolling_correlation(
    s1: pd.Series,
    s2: pd.Series,
    window: int = 60,
) -> pd.Series:
    """Rolling Pearson correlation between two return series."""
    return s1.rolling(window=window, min_periods=window).corr(s2)


def relative_strength(
    close_a: pd.Series,
    close_b: pd.Series,
    window: int = 20,
) -> pd.Series:
    """Relative strength: rolling return of A minus rolling return of B."""
    ret_a = close_a / close_a.shift(window) - 1
    ret_b = close_b / close_b.shift(window) - 1
    return ret_a - ret_b


def compute_sector_spread(
    df: pd.DataFrame,
    sector_a: str,
    sector_b: str,
    value_col: str = "close",
    date_col: str = "date",
    sector_col: str = "sector",
    window: int = 20,
) -> pd.Series:
    """Compute spread of sector-average rolling returns.

    Args:
        df: Long-format daily data.
        sector_a: Sector that is *long*.
        sector_b: Sector that is *short*.
        value_col: Price column.
        date_col: Date column.
        sector_col: Sector column.
        window: Return lookback.

    Returns:
        Spread series indexed by date.
    """
    avg = df.groupby([date_col, sector_col])[value_col].mean().unstack(sector_col)
    ret_a = avg[sector_a] / avg[sector_a].shift(window) - 1
    ret_b = avg[sector_b] / avg[sector_b].shift(window) - 1
    return ret_a - ret_b
