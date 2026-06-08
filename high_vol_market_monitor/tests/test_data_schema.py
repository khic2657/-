"""Tests for data schema and validation."""

from __future__ import annotations

import pandas as pd
import pytest

from market_monitor.data.data_schema import (
    CANONICAL_COLUMNS,
    REQUIRED_COLUMNS,
    AssetMeta,
    DailyBar,
    cast_daily_df,
    empty_daily_df,
)
from market_monitor.data.data_validator import validate_daily_bars


class TestDailyBar:
    """Test the DailyBar pydantic model."""

    def test_valid_bar(self):
        bar = DailyBar(
            date="2024-01-15",
            asset="AU",
            asset_class="commodity",
            sector="precious_metals",
            open=400.0,
            high=405.0,
            low=398.0,
            close=403.0,
        )
        assert bar.asset == "AU"
        assert bar.close == 403.0

    def test_defaults(self):
        bar = DailyBar(
            date="2024-01-15",
            asset="AU",
            asset_class="commodity",
            sector="precious_metals",
            open=400.0,
            high=405.0,
            low=398.0,
            close=403.0,
        )
        assert bar.volume == 0.0
        assert bar.asset_name == ""


class TestAssetMeta:
    def test_creation(self):
        meta = AssetMeta(symbol="AU", asset_class="commodity", sector="precious_metals")
        assert meta.symbol == "AU"
        assert meta.exchange == ""


class TestCastDailyDf:
    def test_adds_missing_columns(self):
        df = pd.DataFrame({
            "date": ["2024-01-15"],
            "asset": ["AU"],
            "asset_class": ["commodity"],
            "sector": ["precious_metals"],
            "open": [400.0],
            "high": [405.0],
            "low": [398.0],
            "close": [403.0],
        })
        result = cast_daily_df(df)
        for col in CANONICAL_COLUMNS:
            assert col in result.columns

    def test_sorts_by_date_asset(self):
        df = pd.DataFrame({
            "date": ["2024-01-16", "2024-01-15", "2024-01-15"],
            "asset": ["AG", "AU", "AG"],
            "asset_class": ["commodity", "commodity", "commodity"],
            "sector": ["precious_metals", "precious_metals", "precious_metals"],
            "open": [5000, 400, 5000],
            "high": [5100, 405, 5100],
            "low": [4900, 398, 4900],
            "close": [5050, 403, 5050],
        })
        result = cast_daily_df(df)
        assert result.iloc[0]["asset"] == "AG"
        assert result.iloc[1]["asset"] == "AU"


class TestEmptyDf:
    def test_has_canonical_columns(self):
        df = empty_daily_df()
        for col in CANONICAL_COLUMNS:
            assert col in df.columns


class TestValidation:
    def test_valid_df(self, mock_df):
        result = validate_daily_bars(mock_df)
        assert result.is_valid

    def test_missing_columns(self):
        df = pd.DataFrame({"date": ["2024-01-15"], "close": [100.0]})
        result = validate_daily_bars(df)
        assert not result.is_valid
        assert any("Missing" in e for e in result.errors)

    def test_empty_df(self):
        df = pd.DataFrame(columns=list(REQUIRED_COLUMNS))
        result = validate_daily_bars(df)
        assert not result.is_valid

    def test_all_nan_close(self):
        df = pd.DataFrame({
            "date": ["2024-01-15"],
            "asset": ["AU"],
            "asset_class": ["commodity"],
            "sector": ["precious_metals"],
            "open": [400.0],
            "high": [405.0],
            "low": [398.0],
            "close": [float("nan")],
        })
        result = validate_daily_bars(df)
        assert not result.is_valid
