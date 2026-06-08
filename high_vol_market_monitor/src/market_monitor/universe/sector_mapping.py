"""Sector-level aggregation helpers.

Provides convenience functions to compute sector-average indicators
from individual asset data.
"""

from __future__ import annotations

import pandas as pd


def compute_sector_average(
    df: pd.DataFrame,
    value_col: str = "close",
    group_col: str = "sector",
    date_col: str = "date",
) -> pd.DataFrame:
    """Compute daily cross-sectional mean of *value_col* per *group_col*.

    Args:
        df: DataFrame with at least ``date_col``, ``group_col``, ``value_col``.
        value_col: Column to average.
        group_col: Column to group by (e.g. ``sector``).
        date_col: Date column.

    Returns:
        DataFrame with columns ``[date_col, group_col, value_col]``.
    """
    return (
        df.groupby([date_col, group_col])[value_col]
        .mean()
        .reset_index()
        .rename(columns={value_col: f"{value_col}_avg"})
    )
