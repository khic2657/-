"""Tests for the score history tracking system."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from market_monitor.analysis.market_snapshot import DailyScores
from market_monitor.scoring.score_history import ScoreHistory


# ── Helpers ───────────────────────────────────────────────────────────

def _make_scores(date: str, ra: int = 0, cc: int = 0, es: int = 0, vs: int = 0) -> DailyScores:
    """Create a DailyScores with given values."""
    return DailyScores(
        date=date,
        risk_appetite=ra,
        risk_appetite_label=f"test_ra_{ra}",
        commodity_cycle=cc,
        commodity_cycle_label=f"test_cc_{cc}",
        equity_sentiment=es,
        equity_sentiment_label=f"test_es_{es}",
        volatility_stress=vs,
        volatility_stress_label=f"test_vs_{vs}",
    )


# ── Basic operations ──────────────────────────────────────────────────

class TestScoreHistoryBasic:
    def test_empty_init(self):
        h = ScoreHistory()
        assert h.length == 0
        assert h.df.empty

    def test_append_single(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15", ra=1, cc=-1, es=0, vs=2))
        assert h.length == 1
        row = h.df.iloc[0]
        assert row["risk_appetite"] == 1
        assert row["commodity_cycle"] == -1
        assert row["equity_sentiment"] == 0
        assert row["volatility_stress"] == 2

    def test_append_multiple(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15", ra=1))
        h.append(_make_scores("2024-01-16", ra=2))
        h.append(_make_scores("2024-01-14", ra=-1))
        assert h.length == 3
        # Should be sorted by date
        dates = list(h.df["date"].dt.strftime("%Y-%m-%d"))
        assert dates == ["2024-01-14", "2024-01-15", "2024-01-16"]

    def test_append_idempotent(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15", ra=1))
        h.append(_make_scores("2024-01-15", ra=2))  # same date, should replace
        assert h.length == 1
        assert h.df.iloc[0]["risk_appetite"] == 2

    def test_get_recent(self):
        h = ScoreHistory()
        for i in range(10):
            h.append(_make_scores(f"2024-01-{10+i:02d}", ra=i - 5))
        recent = h.get_recent(3)
        assert len(recent) == 3
        assert recent.iloc[-1]["risk_appetite"] == 4  # last one: i=9, ra=9-5=4

    def test_get_recent_more_than_available(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15"))
        recent = h.get_recent(10)
        assert len(recent) == 1


# ── Persistence ───────────────────────────────────────────────────────

class TestScoreHistoryPersistence:
    def test_save_and_load(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15", ra=1, cc=-1))
        h.append(_make_scores("2024-01-16", ra=2, cc=0))

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test_history.parquet"
            h.save(path)
            assert path.exists()

            h2 = ScoreHistory.load(path)
            assert h2.length == 2
            assert h2.df.iloc[0]["risk_appetite"] == 1
            assert h2.df.iloc[1]["commodity_cycle"] == 0

    def test_load_nonexistent(self):
        h = ScoreHistory.load("/nonexistent/path/scores.parquet")
        assert h.length == 0
        assert h.df.empty

    def test_roundtrip_preserves_types(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15", ra=2, cc=-2, es=1, vs=-1))

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "scores.parquet"
            h.save(path)
            h2 = ScoreHistory.load(path)
            row = h2.df.iloc[0]
            assert row["risk_appetite"] == 2
            assert row["commodity_cycle"] == -2
            assert row["equity_sentiment"] == 1
            assert row["volatility_stress"] == -1


# ── Trend summary ─────────────────────────────────────────────────────

class TestTrendSummary:
    def test_consecutive_high(self):
        """Consecutive days >= 1 should be reported."""
        h = ScoreHistory()
        for i in range(5):
            h.append(_make_scores(f"2024-01-{11+i:02d}", ra=1))
        scores = _make_scores("2024-01-16", ra=2)
        summary = h.get_trend_summary(scores)
        assert "连续" in summary
        assert "Risk Appetite" in summary

    def test_consecutive_low(self):
        """Consecutive days <= -1 should be reported."""
        h = ScoreHistory()
        for i in range(4):
            h.append(_make_scores(f"2024-01-{12+i:02d}", vs=-1))
        scores = _make_scores("2024-01-16", vs=-2)
        summary = h.get_trend_summary(scores)
        assert "连续" in summary
        assert "Volatility Stress" in summary

    def test_trend_change_upward(self):
        """Detect upward trend when score goes from low to high over 5 days."""
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", ra=-2))
        h.append(_make_scores("2024-01-12", ra=-1))
        h.append(_make_scores("2024-01-13", ra=0))
        h.append(_make_scores("2024-01-14", ra=1))
        scores = _make_scores("2024-01-15", ra=2)
        summary = h.get_trend_summary(scores)
        assert "趋势上行" in summary

    def test_trend_change_downward(self):
        """Detect downward trend when score goes from high to low."""
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", cc=2))
        h.append(_make_scores("2024-01-12", cc=1))
        h.append(_make_scores("2024-01-13", cc=0))
        h.append(_make_scores("2024-01-14", cc=-1))
        scores = _make_scores("2024-01-15", cc=-2)
        summary = h.get_trend_summary(scores)
        assert "趋势下行" in summary
        assert "Commodity Cycle" in summary

    def test_weekly_average(self):
        """Weekly average should be computed."""
        h = ScoreHistory()
        for i in range(5):
            h.append(_make_scores(f"2024-01-{11+i:02d}", es=1))
        scores = _make_scores("2024-01-16", es=2)
        summary = h.get_trend_summary(scores)
        assert "近一周均值" in summary

    def test_monthly_extremes(self):
        """Monthly extremes should be computed with enough data."""
        h = ScoreHistory()
        for i in range(20):
            h.append(_make_scores(f"2024-01-{1:02d}T00:00:00" if i < 1 else f"2024-01-{i+1:02d}", vs=i - 10))
        # Just ensure the last one has a valid date
        h.append(_make_scores("2024-01-25", vs=2))
        scores = _make_scores("2024-01-26", vs=1)
        summary = h.get_trend_summary(scores)
        assert "近30天极值" in summary

    def test_regime_switch_from_positive_to_negative(self):
        """Detect regime switch from Risk-on to Risk-off."""
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", ra=2))
        h.append(_make_scores("2024-01-12", ra=-1))
        h.append(_make_scores("2024-01-13", ra=-1))
        h.append(_make_scores("2024-01-14", ra=-1))
        scores = _make_scores("2024-01-15", ra=-2)
        summary = h.get_trend_summary(scores)
        assert "切换" in summary
        assert "Risk-on" in summary
        assert "Risk-off" in summary

    def test_regime_switch_from_negative_to_positive(self):
        """Detect regime switch from Bearish to Bullish."""
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", es=-2))
        h.append(_make_scores("2024-01-12", es=1))
        h.append(_make_scores("2024-01-13", es=1))
        h.append(_make_scores("2024-01-14", es=1))
        scores = _make_scores("2024-01-15", es=2)
        summary = h.get_trend_summary(scores)
        assert "切换" in summary
        assert "Bearish" in summary
        assert "Bullish" in summary

    def test_insufficient_data(self):
        """With very little data, should not crash."""
        h = ScoreHistory()
        scores = _make_scores("2024-01-15", ra=0, cc=0, es=0, vs=0)
        summary = h.get_trend_summary(scores)
        assert "数据不足" in summary or "近一周均值" in summary

    def test_scores_not_yet_appended(self):
        """get_trend_summary should work even if scores not yet appended."""
        h = ScoreHistory()
        h.append(_make_scores("2024-01-13", ra=1))
        h.append(_make_scores("2024-01-14", ra=1))
        # scores for 2024-01-15 not appended yet
        scores = _make_scores("2024-01-15", ra=2)
        summary = h.get_trend_summary(scores)
        assert "Risk Appetite" in summary


# ── Direction & regime helpers ─────────────────────────────────────────

class TestTrendDirection:
    def test_upward(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", ra=-2))
        h.append(_make_scores("2024-01-12", ra=-1))
        h.append(_make_scores("2024-01-13", ra=0))
        h.append(_make_scores("2024-01-14", ra=1))
        h.append(_make_scores("2024-01-15", ra=2))
        assert h.get_trend_direction("risk_appetite") == "上升"

    def test_downward(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", cc=2))
        h.append(_make_scores("2024-01-12", cc=1))
        h.append(_make_scores("2024-01-13", cc=0))
        h.append(_make_scores("2024-01-14", cc=-1))
        h.append(_make_scores("2024-01-15", cc=-2))
        assert h.get_trend_direction("commodity_cycle") == "下降"

    def test_stable(self):
        h = ScoreHistory()
        for i in range(5):
            h.append(_make_scores(f"2024-01-{11+i:02d}", es=0))
        assert h.get_trend_direction("equity_sentiment") == "稳定"


class TestConsecutiveRegimeDays:
    def test_positive_regime(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", ra=0))
        h.append(_make_scores("2024-01-12", ra=1))
        h.append(_make_scores("2024-01-13", ra=1))
        h.append(_make_scores("2024-01-14", ra=2))
        regime, days = h.get_consecutive_regime_days("risk_appetite")
        assert regime == "Risk-on"
        assert days == 3

    def test_negative_regime(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-12", vs=0))
        h.append(_make_scores("2024-01-13", vs=-1))
        h.append(_make_scores("2024-01-14", vs=-1))
        regime, days = h.get_consecutive_regime_days("volatility_stress")
        assert regime == "低压"
        assert days == 2

    def test_neutral_regime(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-13", cc=1))
        h.append(_make_scores("2024-01-14", cc=0))
        regime, days = h.get_consecutive_regime_days("commodity_cycle")
        assert regime == "中性"
        assert days == 1

    def test_empty_history(self):
        h = ScoreHistory()
        regime, days = h.get_consecutive_regime_days("risk_appetite")
        assert regime == "中性"
        assert days == 0


# ── Formatting ────────────────────────────────────────────────────────

class TestFormatting:
    def test_format_score_trend_table(self):
        h = ScoreHistory()
        for i in range(5):
            h.append(_make_scores(f"2024-01-{11+i:02d}", ra=i - 2, cc=0, es=1, vs=-1))
        table = h.format_score_trend_table(5)
        assert "| 日期 |" in table
        assert "2024-01-11" in table
        assert "2024-01-15" in table
        # Check that scores are formatted with +/- signs
        assert "-2" in table or "+0" in table

    def test_format_score_trend_table_empty(self):
        h = ScoreHistory()
        table = h.format_score_trend_table(5)
        assert "无历史评分数据" in table

    def test_format_trend_section(self):
        h = ScoreHistory()
        for i in range(5):
            h.append(_make_scores(f"2024-01-{11+i:02d}", ra=1, cc=0, es=-1, vs=0))
        section = h.format_trend_section(5)
        assert "近期评分变化" in section
        assert "趋势判断" in section
        assert "| 维度 |" in section
        assert "Risk Appetite" in section
        assert "Commodity Cycle" in section

    def test_format_trend_section_contains_direction(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-11", ra=-2))
        h.append(_make_scores("2024-01-12", ra=-1))
        h.append(_make_scores("2024-01-13", ra=0))
        h.append(_make_scores("2024-01-14", ra=1))
        h.append(_make_scores("2024-01-15", ra=2))
        section = h.format_trend_section(5)
        assert "上升" in section


# ── Edge cases ────────────────────────────────────────────────────────

class TestEdgeCases:
    def test_single_day_history(self):
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15", ra=1))
        assert h.length == 1
        assert h.get_trend_direction("risk_appetite") == "稳定"
        regime, days = h.get_consecutive_regime_days("risk_appetite")
        assert regime == "Risk-on"
        assert days == 1

    def test_dates_as_strings(self):
        """Dates passed as strings should be parsed correctly."""
        h = ScoreHistory()
        h.append(_make_scores("2024-01-15", ra=1))
        h.append(_make_scores("2024/01/16", ra=2))
        assert h.length == 2

    def test_constructor_with_existing_df(self):
        df = pd.DataFrame({
            "date": ["2024-01-15", "2024-01-16"],
            "risk_appetite": [1, 2],
            "commodity_cycle": [0, -1],
            "equity_sentiment": [-1, 0],
            "volatility_stress": [0, 1],
        })
        h = ScoreHistory(df)
        assert h.length == 2
        assert h.df.iloc[0]["risk_appetite"] == 1
