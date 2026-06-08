"""Return-based indicators.

All functions operate on a per-asset time series (sorted by date) and
return a Series aligned to the same index.  No look-ahead bias is
introduced — every computation uses only current and past data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def daily_return(close: pd.Series) -> pd.Series:
    """Simple daily percentage return: ``close / close.shift(1) - 1``."""
    return close.pct_change()


def log_return(close: pd.Series) -> pd.Series:
    """Daily log return: ``ln(close / close.shift(1))``."""
    return np.log(close / close.shift(1))


def rolling_return(close: pd.Series, window: int) -> pd.Series:
    """Rolling cumulative return over *window* days.

    ``close / close.shift(window) - 1``
    """
    return close / close.shift(window) - 1


def ytd_return(close: pd.Series, dates: pd.Series | pd.DatetimeIndex) -> pd.Series:
    """Year-to-date return.

    For each date, compute ``close / close[first_day_of_same_year] - 1``.
    """
    s = close.copy()
    dt = pd.DatetimeIndex(dates)
    years = dt.year
    result = pd.Series(np.nan, index=close.index)
    for year in years.unique():
        mask = years == year
        year_prices = s[mask]
        if year_prices.empty:
            continue
        first_price = year_prices.iloc[0]
        result[mask] = year_prices / first_price - 1
    return result


# ── Convenience: compute all return indicators for a single asset ────

def compute_all_returns(
    close: pd.Series,
    dates: pd.Series | pd.DatetimeIndex,
    windows: list[int] | None = None,
) -> pd.DataFrame:
    """Compute a suite of return indicators.

    Args:
        close: Close price series.
        dates: Corresponding dates.
        windows: Rolling-return windows. Defaults to ``[1, 5, 20, 60]``.

    Returns:
        DataFrame with columns like ``ret_1d``, ``ret_5d``, etc.
    """
    if windows is None:
        windows = [1, 5, 20, 60]

    out = pd.DataFrame(index=close.index)
    for w in windows:
        if w == 1:
            out["ret_1d"] = daily_return(close)
        else:
            out[f"ret_{w}d"] = rolling_return(close, w)

    out["ret_ytd"] = ytd_return(close, dates)
    return out
