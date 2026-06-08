"""Tests for anomaly detection indicators and scanner."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from market_monitor.indicators.anomaly import (
    compute_all_anomalies,
    detect_new_high_low,
    detect_return_anomaly,
    detect_volume_anomaly,
    detect_vix_spike,
)
from market_monitor.analysis.anomaly_scanner import AnomalyItem, scan_anomalies


# ── Helpers ───────────────────────────────────────────────────────────

def _make_close_series(n: int = 100, seed: int = 42, spike_idx: int = 80) -> pd.Series:
    """Generate a synthetic close price series with a known spike."""
    rng = np.random.default_rng(seed)
    returns = rng.normal(0.0005, 0.02, n)
    # Inject a large move (guard against n being too small)
    idx = min(spike_idx, n - 1)
    returns[idx] = 0.10  # +10% spike
    prices = 100 * np.cumprod(1 + returns)
    return pd.Series(prices, name="close")


def _make_volume_series(n: int = 100, seed: int = 42, spike_idx: int = 85) -> pd.Series:
    """Generate a synthetic volume series with a known spike."""
    rng = np.random.default_rng(seed)
    volumes = rng.lognormal(10, 0.5, n)
    # Inject a volume spike (guard against n being too small)
    idx = min(spike_idx, n - 1)
    volumes[idx] = volumes.mean() + 5 * volumes.std()
    return pd.Series(volumes, name="volume")


def _make_asset_df(n: int = 100, seed: int = 42) -> pd.DataFrame:
    """Build a minimal single-asset DataFrame for testing."""
    close = _make_close_series(n, seed)
    volume = _make_volume_series(n, seed)
    dates = pd.bdate_range("2024-01-01", periods=n)
    return pd.DataFrame({
        "date": dates,
        "asset": "TEST",
        "asset_name": "测试资产",
        "close": close.values,
        "volume": volume.values,
    })


# ── detect_return_anomaly ─────────────────────────────────────────────

class TestDetectReturnAnomaly:
    def test_spike_detected(self):
        """A +10% return should be flagged as anomalous."""
        close = _make_close_series()
        result = detect_return_anomaly(close, lookback=60, threshold=2.0)
        # Index 80 has a +10% spike — should be True
        assert result.iloc[80] == True  # noqa: E712

    def test_normal_not_flagged(self):
        """Normal returns within the lookback should not be flagged."""
        close = _make_close_series()
        result = detect_return_anomaly(close, lookback=60, threshold=2.0)
        # Indices 61-79 are normal — most should be False
        normal_slice = result.iloc[61:80]
        assert normal_slice.sum() <= 2  # at most 1-2 false positives

    def test_insufficient_lookback_returns_false(self):
        """Rows before the lookback window should be False (NaN handling)."""
        close = _make_close_series()
        result = detect_return_anomaly(close, lookback=60, threshold=2.0)
        # First 60 rows should all be False (not enough data for Z-score)
        assert result.iloc[:60].all() == False  # noqa: E712

    def test_length_preserved(self):
        """Output length matches input length."""
        close = _make_close_series(n=80)
        result = detect_return_anomaly(close, lookback=20)
        assert len(result) == len(close)

    def test_dtype_is_bool(self):
        """Output should be boolean."""
        close = _make_close_series()
        result = detect_return_anomaly(close, lookback=20)
        assert result.dtype == bool


# ── detect_volume_anomaly ─────────────────────────────────────────────

class TestDetectVolumeAnomaly:
    def test_spike_detected(self):
        """A volume spike should be flagged."""
        volume = _make_volume_series()
        result = detect_volume_anomaly(volume, lookback=20, threshold=2.0)
        # Index 85 has a spike
        assert result.iloc[85] == True  # noqa: E712

    def test_normal_not_flagged(self):
        """Normal volumes should mostly not be flagged."""
        volume = _make_volume_series()
        result = detect_volume_anomaly(volume, lookback=20, threshold=2.0)
        # Exclude the spike region
        normal = result.drop(index=range(80, 90))
        assert normal.sum() <= 3

    def test_insufficient_lookback_returns_false(self):
        """Rows before lookback should be False."""
        volume = _make_volume_series()
        result = detect_volume_anomaly(volume, lookback=20, threshold=2.0)
        assert result.iloc[:20].all() == False  # noqa: E712


# ── detect_new_high_low ───────────────────────────────────────────────

class TestDetectNewHighLow:
    def test_monotonic_increase_flags_high(self):
        """A steadily rising series should flag new_high on every bar after window."""
        close = pd.Series(range(1, 51), dtype=float)
        result = detect_new_high_low(close, window=20)
        # After index 19, every bar is a new high
        assert result["new_high"].iloc[20:].all()
        assert result["new_low"].iloc[20:].any() == False  # noqa: E712

    def test_monotonic_decrease_flags_low(self):
        """A steadily falling series should flag new_low."""
        close = pd.Series(list(range(50, 0, -1)), dtype=float)
        result = detect_new_high_low(close, window=20)
        assert result["new_low"].iloc[20:].all()

    def test_insufficient_lookback_false(self):
        """Bars before the window should be False."""
        close = pd.Series(range(1, 51), dtype=float)
        result = detect_new_high_low(close, window=20)
        assert result["new_high"].iloc[:19].all() == False  # noqa: E712

    def test_has_correct_columns(self):
        """Output should have new_high and new_low columns."""
        close = pd.Series(range(1, 30), dtype=float)
        result = detect_new_high_low(close, window=10)
        assert "new_high" in result.columns
        assert "new_low" in result.columns


# ── detect_vix_spike ──────────────────────────────────────────────────

class TestDetectVixSpike:
    def test_high_level_flagged(self):
        """VIX above level_threshold should be flagged."""
        level = pd.Series([18, 20, 25, 32, 28])
        change = pd.Series([0, 2, 6, 7, 3])
        result = detect_vix_spike(level, change, level_threshold=30.0, change_threshold=5.0)
        assert result.iloc[3] == True  # level=32 > 30
        assert result.iloc[2] == True  # abs(change)=6 > 5

    def test_normal_not_flagged(self):
        """VIX below both thresholds should not be flagged."""
        level = pd.Series([18, 20, 22, 19, 21])
        change = pd.Series([0, 1, 2, -1, 1])
        result = detect_vix_spike(level, change, level_threshold=30.0, change_threshold=5.0)
        assert result.sum() == 0


# ── compute_all_anomalies ─────────────────────────────────────────────

class TestComputeAllAnomalies:
    def test_adds_anomaly_columns(self):
        """compute_all_anomalies should add anomaly and anomaly_type columns."""
        df = _make_asset_df()
        result = compute_all_anomalies(df)
        assert "anomaly" in result.columns
        assert "anomaly_type" in result.columns

    def test_anomaly_type_valid_values(self):
        """anomaly_type should only contain expected values."""
        df = _make_asset_df()
        result = compute_all_anomalies(df)
        valid_types = {"", "return", "volume", "high", "low", "vix_spike"}
        assert set(result["anomaly_type"].unique()).issubset(valid_types)

    def test_anomaly_bool_consistency(self):
        """If anomaly is False, anomaly_type should be empty string."""
        df = _make_asset_df()
        result = compute_all_anomalies(df)
        no_anom = result[result["anomaly"] == False]  # noqa: E712
        assert (no_anom["anomaly_type"] == "").all()

    def test_length_preserved(self):
        """Output length should match input length."""
        df = _make_asset_df(n=50)
        result = compute_all_anomalies(df)
        assert len(result) == len(df)

    def test_vix_asset_detection(self):
        """VIX assets should get vix_spike anomaly type when conditions met."""
        n = 100
        dates = pd.bdate_range("2024-01-01", periods=n)
        # Create a VIX series that spikes to 40
        close = np.full(n, 20.0)
        close[50] = 42.0  # VIX spike
        df = pd.DataFrame({
            "date": dates,
            "asset": "VIX",
            "asset_name": "VIX恐慌指数",
            "close": close,
            "volume": np.ones(n),
        })
        result = compute_all_anomalies(df)
        assert result.iloc[50]["anomaly"] == True  # noqa: E712
        assert result.iloc[50]["anomaly_type"] == "vix_spike"


# ── scan_anomalies ────────────────────────────────────────────────────

class TestScanAnomalies:
    def _make_ind_df_with_anomalies(self) -> pd.DataFrame:
        """Create a DataFrame with anomaly columns pre-populated."""
        n = 100
        dates = pd.bdate_range("2024-06-01", periods=n)
        # Last date will have anomalies
        rows = []
        for i in range(n):
            rows.append({
                "date": dates[i],
                "asset": "CU",
                "asset_name": "沪铜",
                "close": 55000 + i * 10,
                "volume": 100000.0,
                "ret_1d": 0.001,
                "rv_20d": 0.20,
                "anomaly": i == n - 1,
                "anomaly_type": "return" if i == n - 1 else "",
            })
        return pd.DataFrame(rows)

    def test_returns_list(self):
        """scan_anomalies should return a list."""
        df = self._make_ind_df_with_anomalies()
        result = scan_anomalies(df)
        assert isinstance(result, list)

    def test_returns_anomaly_items(self):
        """Each item should be an AnomalyItem."""
        df = self._make_ind_df_with_anomalies()
        result = scan_anomalies(df)
        for item in result:
            assert isinstance(item, AnomalyItem)

    def test_item_has_required_fields(self):
        """AnomalyItem should have all required fields populated."""
        df = self._make_ind_df_with_anomalies()
        result = scan_anomalies(df)
        assert len(result) > 0
        item = result[0]
        assert item.asset == "CU"
        assert item.asset_name == "沪铜"
        assert item.anomaly_type in ("large_move", "volume_spike", "new_high", "new_low", "vix_spike")
        assert isinstance(item.description, str) and len(item.description) > 0
        assert isinstance(item.zscore, float)
        assert item.severity in ("alert", "warning")

    def test_sorted_by_severity(self):
        """Alerts should come before warnings."""
        df = self._make_ind_df_with_anomalies()
        result = scan_anomalies(df)
        if len(result) >= 2:
            severities = [item.severity for item in result]
            # First alert index should be before first warning index
            if "alert" in severities and "warning" in severities:
                first_alert = severities.index("alert")
                first_warning = severities.index("warning")
                assert first_alert < first_warning

    def test_empty_when_no_anomalies(self):
        """Should return empty list when no anomalies on ref_date."""
        n = 100
        dates = pd.bdate_range("2024-06-01", periods=n)
        rows = []
        for i in range(n):
            rows.append({
                "date": dates[i],
                "asset": "CU",
                "asset_name": "沪铜",
                "close": 55000.0,
                "volume": 100000.0,
                "anomaly": False,
                "anomaly_type": "",
            })
        df = pd.DataFrame(rows)
        result = scan_anomalies(df)
        assert result == []

    def test_description_does_not_duplicate_asset_name(self):
        """Description should NOT contain asset name (template adds it separately)."""
        df = self._make_ind_df_with_anomalies()
        result = scan_anomalies(df)
        assert len(result) > 0
        # Asset name is in the item.asset_name field, not in description
        assert result[0].asset_name == "沪铜"
        assert "沪铜" not in result[0].description


# ── Integration: compute_all_anomalies + scan_anomalies ───────────────

class TestAnomalyIntegration:
    def test_end_to_end(self):
        """Full pipeline: asset_df → compute_all_anomalies → scan_anomalies."""
        df = _make_asset_df(n=100, seed=42)
        # Add ret_1d and rv_20d columns (normally added by registry)
        df["ret_1d"] = df["close"].pct_change()
        log_ret = np.log(df["close"] / df["close"].shift(1))
        df["rv_20d"] = log_ret.rolling(20).std() * np.sqrt(252)

        # Compute anomalies
        anom_df = compute_all_anomalies(df)

        # Scan for last date
        items = scan_anomalies(anom_df)
        # Should not crash; items is a list
        assert isinstance(items, list)
        # If there are anomalies, they should be valid
        for item in items:
            assert item.severity in ("alert", "warning")
            assert len(item.description) > 0
