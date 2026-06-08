"""Equity-specific indicators (placeholder for Phase 2+).

Currently delegates to generic indicators; will be extended with
style, sector rotation, and breadth indicators.
"""

from __future__ import annotations

import pandas as pd

from market_monitor.indicators.returns import rolling_return


def equity_breadth(
    df: pd.DataFrame,
    date_col: str = "date",
    asset_col: str = "asset",
    close_col: str = "close",
    window: int = 20,
) -> pd.DataFrame:
    """Fraction of equity indices with positive rolling return."""
    ret = df.groupby(asset_col)[close_col].transform(lambda s: rolling_return(s, window))
    pos = (ret > 0).astype(float)
    breadth = df.assign(_pos=pos).groupby(date_col)["_pos"].mean().reset_index()
    breadth.columns = [date_col, "equity_breadth"]
    return breadth
