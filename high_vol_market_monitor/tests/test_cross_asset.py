"""Tests for cross-asset and options indicator computations."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from market_monitor.indicators.registry import (
    compute_cross_asset_indicators,
    compute_options_indicators,
    compute_universe_indicators,
    _resolve_close_series,
)
from market_monitor.indicators.correlation import rolling_correlation, relative_strength
from market_monitor.indicators.options import volatility_index_return, volatility_stress_flag
from market_monitor.analysis.market_snapshot import (
    extract_snapshot,
    compute_daily_scores,
    SnapshotMetrics,
)
from market_monitor.scoring.risk_appetite import compute_risk_appetite_score


# ── Fixtures ────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def mock_df(mock_provider) -> pd.DataFrame:
    """Full mock DataFrame (reuses session-scoped provider from conftest)."""
    return mock_provider.get_daily_bars(
        mock_provider.list_assets(), "2023-01-01", "2024-12-31"
    )


@pytest.fixture(scope="module")
def indicator_config() -> dict:
    """Minimal indicator config for testing."""
    return {
        "cross_asset": {
            "pairs": [
                ["commodity_avg", "equity_avg"],
                ["GOLD", "equity_avg"],
                ["china_equity_avg", "us_equity_avg"],
            ],
        },
        "options": {
            "volatility_indices": ["VIX", "CHINA_OPTION_IV", "COMMODITY_OPTION_IV"],
            "stress_zscore_threshold": 1.5,
        },
    }


# ── Unit tests: correlation helpers ─────────────────────────────────────

class TestCorrelationHelpers:
    def test_rolling_correlation_basic(self):
        np.random.seed(42)
        s1 = pd.Series(np.random.randn(100).cumsum())
        s2 = s1 + np.random.randn(100) * 0.1  # highly correlated
        corr = rolling_correlation(s1, s2, window=20)
        valid = corr.dropna()
        assert len(valid) > 0
        assert (valid > 0.5).mean() > 0.8  # most should be strongly correlated

    def test_rolling_correlation_length(self):
        s1 = pd.Series(np.random.randn(100))
        s2 = pd.Series(np.random.randn(100))
        corr = rolling_correlation(s1, s2, window=20)
        assert len(corr) == 100

    def test_relative_strength_basic(self):
        # A grows at 1% per step, B is flat
        a = pd.Series([100 * 1.01**i for i in range(100)])
        b = pd.Series([100.0] * 100)
        rs = relative_strength(a, b, window=10)
        valid = rs.dropna()
        assert len(valid) > 0
        # A grows faster, so relative strength should be positive
        assert (valid > 0).mean() > 0.5


# ── Unit tests: options helpers ─────────────────────────────────────────

class TestOptionsHelpers:
    def test_volatility_index_return(self):
        iv = pd.Series([20, 22, 21, 25, 23])
        ret = volatility_index_return(iv, period=1)
        assert pd.isna(ret.iloc[0])
        assert abs(ret.iloc[1] - 0.1) < 1e-10  # 22/20 - 1 = 0.1

    def test_volatility_stress_flag(self):
        # Create a series that spikes at the end
        np.random.seed(42)
        iv = pd.Series(np.random.normal(20, 2, 300))
        iv.iloc[-1] = 50  # spike
        flag = volatility_stress_flag(iv, lookback=252, threshold=1.5)
        assert flag.dtype == bool
        # The spike should trigger the flag
        assert flag.iloc[-1] is True or flag.iloc[-1] == True


# ── Integration: compute_cross_asset_indicators ─────────────────────────

class TestCrossAssetIndicators:
    def test_basic_output_shape(self, mock_df, indicator_config):
        pairs = indicator_config["cross_asset"]["pairs"]
        result = compute_cross_asset_indicators(mock_df, pairs)
        assert not result.empty
        assert "date" in result.columns
        # Should have corr and rel_strength columns for each pair
        for pair in pairs:
            label = f"{pair[0]}__{pair[1]}"
            assert f"{label}__corr_60d" in result.columns
            assert f"{label}__rel_strength_20d" in result.columns

    def test_composite_resolution(self, mock_df):
        """Composite names like commodity_avg resolve to averaged data."""
        s = _resolve_close_series(mock_df, "commodity_avg")
        assert s is not None
        assert len(s) > 0

    def test_real_asset_resolution(self, mock_df):
        """Real asset symbols resolve directly."""
        s = _resolve_close_series(mock_df, "GOLD")
        assert s is not None
        assert len(s) > 0

    def test_unknown_name_returns_none(self, mock_df):
        s = _resolve_close_series(mock_df, "NONEXISTENT_ASSET")
        assert s is None

    def test_correlation_range(self, mock_df, indicator_config):
        """Correlations should be in [-1, 1]."""
        pairs = indicator_config["cross_asset"]["pairs"]
        result = compute_cross_asset_indicators(mock_df, pairs)
        corr_cols = [c for c in result.columns if "corr" in c]
        for col in corr_cols:
            valid = result[col].dropna()
            if not valid.empty:
                assert valid.min() >= -1.0 - 1e-10
                assert valid.max() <= 1.0 + 1e-10

    def test_empty_pairs_returns_empty(self, mock_df):
        result = compute_cross_asset_indicators(mock_df, [])
        assert result.empty

    def test_single_real_pair(self, mock_df):
        """A pair of two real assets should work."""
        result = compute_cross_asset_indicators(
            mock_df, [["GOLD", "WTI"]]
        )
        assert not result.empty
        assert "GOLD__WTI__corr_60d" in result.columns


# ── Integration: compute_options_indicators ──────────────────────────────

class TestOptionsIndicators:
    def test_basic_output(self, mock_df, indicator_config):
        cfg = indicator_config["options"]
        result = compute_options_indicators(mock_df, cfg)
        assert not result.empty
        assert "date" in result.columns
        for sym in cfg["volatility_indices"]:
            assert f"{sym}__iv_return_1d" in result.columns
            assert f"{sym}__stress_flag" in result.columns

    def test_stress_flag_is_binary(self, mock_df, indicator_config):
        result = compute_options_indicators(mock_df, indicator_config["options"])
        for sym in indicator_config["options"]["volatility_indices"]:
            col = f"{sym}__stress_flag"
            if col in result.columns:
                unique = result[col].dropna().unique()
                # Should be 0.0 or 1.0 (stored as float)
                assert set(unique).issubset({0.0, 1.0})

    def test_empty_config_returns_empty(self, mock_df):
        result = compute_options_indicators(mock_df, {})
        assert result.empty


# ── Integration: extract_snapshot with new fields ───────────────────────

class TestSnapshotWithCrossAsset:
    def test_snapshot_has_cross_asset_fields(self, mock_df, indicator_config):
        pairs = indicator_config["cross_asset"]["pairs"]
        ca_df = compute_cross_asset_indicators(mock_df, pairs)
        opt_df = compute_options_indicators(mock_df, indicator_config["options"])

        universe_df = compute_universe_indicators(mock_df)
        m, date_str = extract_snapshot(
            universe_df, cross_asset_df=ca_df, options_df=opt_df,
        )
        assert isinstance(m, SnapshotMetrics)
        assert isinstance(date_str, str)
        # Cross-asset fields should be set (may be NaN for some pairs)
        assert hasattr(m, "equity_commodity_corr")
        assert hasattr(m, "vix_stress_flag")

    def test_snapshot_without_cross_asset_still_works(self, mock_df):
        """Backward compatibility: no cross_asset/options args."""
        universe_df = compute_universe_indicators(mock_df)
        m, date_str = extract_snapshot(universe_df)
        assert isinstance(m, SnapshotMetrics)
        # Defaults should be 0.0
        assert m.equity_commodity_corr == 0.0
        assert m.vix_stress_flag == 0.0


# ── Integration: compute_daily_scores ───────────────────────────────────

class TestDailyScoresIntegration:
    def test_daily_scores_with_config(self, mock_df, indicator_config):
        universe_df = compute_universe_indicators(mock_df)
        scores = compute_daily_scores(universe_df, indicator_config=indicator_config)
        assert scores.date
        assert -2 <= scores.risk_appetite <= 2

    def test_daily_scores_without_config(self, mock_df):
        """Should still work without config (auto-loads or falls back)."""
        universe_df = compute_universe_indicators(mock_df)
        scores = compute_daily_scores(universe_df)
        assert scores.date


# ── Risk appetite divergence warning ────────────────────────────────────

class TestRiskAppetiteDivergence:
    def test_low_correlation_adds_warning(self):
        score, label = compute_risk_appetite_score(
            equity_ret_20d=0.03,
            vix_change_5d=-0.05,
            gold_ret_20d=-0.02,
            dxy_ret_20d=0.01,
            commodity_ret_20d=0.02,
            equity_commodity_corr=0.1,  # very low
        )
        assert "跨资产分化警告" in label

    def test_normal_correlation_no_warning(self):
        score, label = compute_risk_appetite_score(
            equity_ret_20d=0.03,
            vix_change_5d=-0.05,
            gold_ret_20d=-0.02,
            dxy_ret_20d=0.01,
            commodity_ret_20d=0.02,
            equity_commodity_corr=0.7,  # normal
        )
        assert "跨资产分化警告" not in label

    def test_boundary_correlation(self):
        """Exactly 0.3 should NOT trigger warning (< 0.3, not <= 0.3)."""
        _, label = compute_risk_appetite_score(
            equity_ret_20d=0.03,
            vix_change_5d=-0.05,
            gold_ret_20d=-0.02,
            dxy_ret_20d=0.01,
            commodity_ret_20d=0.02,
            equity_commodity_corr=0.3,
        )
        assert "跨资产分化警告" not in label
