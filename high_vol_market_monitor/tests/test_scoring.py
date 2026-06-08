"""Tests for scoring modules."""

from __future__ import annotations

import pytest

from market_monitor.scoring.risk_appetite import compute_risk_appetite_score
from market_monitor.scoring.commodity_cycle import compute_commodity_cycle_score
from market_monitor.scoring.equity_sentiment import compute_equity_sentiment_score
from market_monitor.scoring.volatility_stress import compute_volatility_stress_score


class TestRiskAppetite:
    def test_risk_on(self):
        score, label = compute_risk_appetite_score(
            equity_ret_20d=0.06,
            vix_change_5d=-0.20,
            gold_ret_20d=-0.05,
            dxy_ret_20d=-0.02,
            commodity_ret_20d=0.04,
        )
        assert score >= 1
        assert "Risk-on" in label

    def test_risk_off(self):
        score, label = compute_risk_appetite_score(
            equity_ret_20d=-0.08,
            vix_change_5d=0.30,
            gold_ret_20d=0.10,
            dxy_ret_20d=0.04,
            commodity_ret_20d=-0.06,
        )
        assert score <= -1
        assert "Risk-off" in label

    def test_neutral(self):
        score, label = compute_risk_appetite_score(
            equity_ret_20d=0.0,
            vix_change_5d=0.0,
            gold_ret_20d=0.0,
            dxy_ret_20d=0.0,
            commodity_ret_20d=0.0,
        )
        assert score == 0
        assert "中性" in label

    def test_score_range(self):
        # Extreme positive
        score, _ = compute_risk_appetite_score(0.10, -0.50, -0.10, -0.05, 0.10)
        assert -2 <= score <= 2
        # Extreme negative
        score, _ = compute_risk_appetite_score(-0.10, 0.50, 0.10, 0.05, -0.10)
        assert -2 <= score <= 2


class TestCommodityCycle:
    def test_strong_cycle(self):
        score, label = compute_commodity_cycle_score(
            oil_ret_20d=0.10,
            copper_ret_20d=0.08,
            iron_ore_ret_20d=0.12,
            black_ret_20d=0.06,
            agriculture_ret_20d=0.05,
            commodity_breadth=0.80,
        )
        assert score >= 1

    def test_weak_cycle(self):
        score, label = compute_commodity_cycle_score(
            oil_ret_20d=-0.10,
            copper_ret_20d=-0.08,
            iron_ore_ret_20d=-0.12,
            black_ret_20d=-0.06,
            agriculture_ret_20d=-0.05,
            commodity_breadth=0.20,
        )
        assert score <= -1


class TestEquitySentiment:
    def test_bullish(self):
        score, label = compute_equity_sentiment_score(
            csi300_ret=0.06,
            csi500_ret=0.07,
            chinext_ret=0.08,
            hstech_ret=0.05,
            nasdaq_ret=0.04,
            sp500_ret=0.03,
        )
        assert score >= 1

    def test_bearish(self):
        score, label = compute_equity_sentiment_score(
            csi300_ret=-0.06,
            csi500_ret=-0.07,
            chinext_ret=-0.08,
            hstech_ret=-0.05,
            nasdaq_ret=-0.04,
            sp500_ret=-0.03,
        )
        assert score <= -1


class TestVolatilityStress:
    def test_high_stress(self):
        score, label = compute_volatility_stress_score(
            vix_level=40.0,
            vix_change_5d=0.50,
            china_iv=35.0,
            commodity_iv=30.0,
            equity_rv_pct=0.95,
            commodity_rv_pct=0.90,
        )
        assert score >= 1
        assert "压力" in label or "恐慌" in label

    def test_low_stress(self):
        score, label = compute_volatility_stress_score(
            vix_level=12.0,
            vix_change_5d=-0.20,
            china_iv=12.0,
            commodity_iv=13.0,
            equity_rv_pct=0.10,
            commodity_rv_pct=0.15,
        )
        assert score <= -1
