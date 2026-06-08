"""Tests for indicator calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from market_monitor.indicators.returns import (
    daily_return,
    rolling_return,
    ytd_return,
    compute_all_returns,
)
from market_monitor.indicators.volatility import (
    realized_volatility,
    volatility_zscore,
    compute_all_volatility,
)
from market_monitor.indicators.trend import (
    price_vs_ma,
    momentum,
    compute_all_trends,
)
from market_monitor.indicators.registry import (
    compute_asset_indicators,
    compute_universe_indicators,
)


class TestReturns:
    def test_daily_return(self):
        close = pd.Series([100, 102, 101, 105])
        ret = daily_return(close)
        assert ret.iloc[0] != ret.iloc[0]  # NaN check
        assert abs(ret.iloc[1] - 0.02) < 1e-10
        assert abs(ret.iloc[2] - (-1 / 102)) < 1e-10

    def test_rolling_return(self):
        close = pd.Series([100, 102, 104, 106, 108])
        ret = rolling_return(close, 3)
        assert pd.isna(ret.iloc[0])
        assert pd.isna(ret.iloc[1])
        assert pd.isna(ret.iloc[2])
        assert abs(ret.iloc[3] - (106 / 100 - 1)) < 1e-10

    def test_compute_all_returns(self):
        close = pd.Series(range(100, 200), dtype=float)
        dates = pd.Series(pd.date_range("2024-01-01", periods=100))
        result = compute_all_returns(close, dates, windows=[1, 5, 20])
        assert "ret_1d" in result.columns
        assert "ret_5d" in result.columns
        assert "ret_20d" in result.columns
        assert "ret_ytd" in result.columns


class TestVolatility:
    def test_realized_vol_positive(self, mock_df):
        au = mock_df[mock_df["asset"] == "AU"].sort_values("date")
        vol = realized_volatility(au["close"], window=20)
        valid = vol.dropna()
        assert (valid >= 0).all()

    def test_zscore_range(self):
        # Create a series with known stats
        np.random.seed(42)
        vol = pd.Series(np.random.lognormal(0, 0.5, 300))
        z = volatility_zscore(vol, lookback=252)
        valid = z.dropna()
        # Most z-scores should be within [-3, 3]
        assert (valid.abs() < 5).mean() > 0.95

    def test_compute_all_volatility(self):
        close = pd.Series(np.cumsum(np.random.randn(300)) + 100)
        result = compute_all_volatility(close, windows=[20, 60])
        assert "rv_20d" in result.columns
        assert "rv_60d" in result.columns
        assert "rv_pct" in result.columns
        assert "rv_zscore" in result.columns


class TestTrend:
    def test_price_vs_ma(self):
        close = pd.Series(range(1, 51), dtype=float)
        result = price_vs_ma(close, 20)
        # At index 19, MA = mean(1..20), price = 20
        expected = 20 / np.mean(range(1, 21)) - 1
        assert abs(result.iloc[19] - expected) < 1e-10

    def test_momentum(self):
        close = pd.Series([100, 110, 120, 130])
        mom = momentum(close, 2)
        assert pd.isna(mom.iloc[0])
        assert pd.isna(mom.iloc[1])
        assert abs(mom.iloc[2] - 0.2) < 1e-10  # 120/100 - 1


class TestRegistry:
    def test_compute_asset_indicators(self, mock_df):
        au = mock_df[mock_df["asset"] == "AU"].sort_values("date").reset_index(drop=True)
        result = compute_asset_indicators(au)
        assert "ret_1d" in result.columns
        assert "rv_20d" in result.columns
        assert "price_vs_ma20" in result.columns
        assert len(result) == len(au)

    def test_compute_universe_indicators(self, mock_df):
        result = compute_universe_indicators(mock_df)
        assert result["asset"].nunique() == mock_df["asset"].nunique()
        assert "ret_1d" in result.columns
        assert "rv_20d" in result.columns
