"""Options / volatility-index indicators.

In Phase 1 we use simulated IV index data (e.g. CHINA_OPTION_IV,
COMMODITY_OPTION_IV) rather than real options data.  The interface
is designed so that real IV data can be plugged in later.
"""

from __future__ import annotations

import pandas as pd

from market_monitor.indicators.volatility import (
    realized_volatility,
    volatility_zscore,
)


def volatility_index_return(iv: pd.Series, period: int = 1) -> pd.Series:
    """Return of a volatility index over *period* days."""
    return iv / iv.shift(period) - 1


def volatility_index_zscore(
    iv: pd.Series,
    lookback: int = 252,
) -> pd.Series:
    """Z-score of the current IV level relative to its recent history."""
    return volatility_zscore(iv, lookback)


def volatility_stress_flag(
    iv: pd.Series,
    lookback: int = 252,
    threshold: float = 1.5,
) -> pd.Series:
    """Boolean flag: ``True`` when IV z-score exceeds *threshold*."""
    z = volatility_index_zscore(iv, lookback)
    return z > threshold
