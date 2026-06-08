"""Shared type aliases for the market monitor framework."""

from __future__ import annotations

from typing import Literal

import pandas as pd

# Asset classification literals
AssetClass = Literal[
    "commodity",
    "equity_index",
    "equity_sector",
    "option",
    "volatility_index",
    "fx",
    "rates",
    "macro",
]

Sector = Literal[
    "precious_metals",
    "energy",
    "industrial_metals",
    "black_commodities",
    "agriculture",
    "china_equity",
    "hongkong_equity",
    "us_equity",
    "volatility",
    "fx",
    "rates",
]

# Common DataFrame types
DailyBarDF = pd.DataFrame  # columns: date, asset, open, high, low, close, volume, ...
IndicatorDF = pd.DataFrame  # columns: date, asset, indicator_name, value
ScoreDF = pd.DataFrame  # columns: date, score_name, score, interpretation
