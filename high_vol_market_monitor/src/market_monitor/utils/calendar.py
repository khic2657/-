"""Trading calendar helpers."""

from __future__ import annotations

import pandas as pd


def get_trading_days(start: str, end: str) -> pd.DatetimeIndex:
    """Generate a simple weekday-based trading-day index.

    This is a placeholder — real calendars should account for exchange
    holidays (Chinese, US, HK). Replace with ``exchange_calendars``
    or ``pandas_market_calendars`` when integrating real data.

    Args:
        start: Start date string (``YYYY-MM-DD``).
        end: End date string (``YYYY-MM-DD``).

    Returns:
        :class:`pd.DatetimeIndex` of business days.
    """
    return pd.bdate_range(start=start, end=end, freq="B")


def is_month_end(date: pd.Timestamp) -> bool:
    """Check whether *date* is the last calendar day of its month."""
    return date == date + pd.offsets.MonthEnd(0)


def year_to_date_mask(dates: pd.DatetimeIndex, ref_date: pd.Timestamp) -> pd.Series:
    """Return a boolean mask for dates in the same calendar year as *ref_date*."""
    return dates.year == ref_date.year
