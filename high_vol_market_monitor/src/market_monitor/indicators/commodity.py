"""Commodity-specific indicators (placeholder for Phase 2+).

Currently delegates to generic indicators; will be extended with
term-structure, roll-yield, and basis indicators in later phases.
"""

from __future__ import annotations

import pandas as pd

from market_monitor.indicators.returns import rolling_return
from market_monitor.indicators.volatility import realized_volatility


def commodity_breadth(
    df: pd.DataFrame,
    date_col: str = "date",
    asset_col: str = "asset",
    close_col: str = "close",
    window: int = 20,
) -> pd.DataFrame:
    """Compute commodity breadth: fraction of commodities with positive
    rolling return on each date.

    Returns:
        DataFrame with ``[date, breadth]``.
    """
    ret = df.groupby(asset_col)[close_col].transform(lambda s: rolling_return(s, window))
    pos = (ret > 0).astype(float)
    breadth = df.assign(_pos=pos).groupby(date_col)["_pos"].mean().reset_index()
    breadth.columns = [date_col, "commodity_breadth"]
    return breadth
