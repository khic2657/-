#!/usr/bin/env python3
"""Run daily analysis pipeline: load data -> compute indicators -> score.

Demonstrates the score history tracking system: scores are appended to
a persistent ScoreHistory, and trend analysis is printed alongside the
daily snapshot.

Usage:
    python examples/02_run_daily_analysis.py [--date YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd

from market_monitor.data.mock_provider import MockProvider
from market_monitor.indicators.registry import compute_universe_indicators
from market_monitor.analysis.market_snapshot import (
    compute_daily_scores,
    extract_snapshot,
)
from market_monitor.scoring.score_history import ScoreHistory
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)

HISTORY_PATH = Path("data/indicators/score_history.parquet")


def main(ref_date: str | None = None) -> None:
    # ── Load data ─────────────────────────────────────────────────────
    parquet_path = Path("data/raw/mock_market_data.parquet")
    if parquet_path.exists():
        logger.info("Loading data from %s", parquet_path)
        df = pd.read_parquet(parquet_path)
    else:
        logger.info("No saved data found — generating fresh mock data")
        provider = MockProvider()
        df = provider.get_daily_bars(provider.list_assets(), "2019-01-01", "2025-12-31")

    # ── Compute indicators ────────────────────────────────────────────
    logger.info("Computing universe indicators...")
    ind_df = compute_universe_indicators(df)

    # ── Score ─────────────────────────────────────────────────────────
    logger.info("Computing daily scores for %s...", ref_date or "latest date")
    scores = compute_daily_scores(ind_df, ref_date)
    metrics, date_str = extract_snapshot(ind_df, ref_date)

    # ── Score history tracking ────────────────────────────────────────
    history = ScoreHistory.load(HISTORY_PATH)
    history.append(scores)
    history.save(HISTORY_PATH)

    # ── Print results ─────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"Daily Analysis — {date_str}")
    print(f"{'='*60}")

    print(f"\n{'指标':<25} {'分数':>5}  解读")
    print(f"{'─'*25} {'─'*5}  {'─'*30}")
    for name, score, label in [
        ("Risk Appetite", scores.risk_appetite, scores.risk_appetite_label),
        ("Commodity Cycle", scores.commodity_cycle, scores.commodity_cycle_label),
        ("Equity Sentiment", scores.equity_sentiment, scores.equity_sentiment_label),
        ("Volatility Stress", scores.volatility_stress, scores.volatility_stress_label),
    ]:
        sign = "+" if score > 0 else ""
        print(f"{name:<25} {sign}{score:>4}  {label}")

    print(f"\nKey metrics:")
    print(f"  Equity 20d avg:      {metrics.equity_ret_20d_avg:+.2%}")
    print(f"  Commodity 20d avg:   {metrics.commodity_ret_20d_avg:+.2%}")
    print(f"  Gold 20d:            {metrics.gold_ret_20d:+.2%}")
    print(f"  VIX:                 {metrics.vix_level:.1f}")
    print(f"  Commodity breadth:   {metrics.commodity_breadth_val:.0%}")

    # ── Trend analysis ────────────────────────────────────────────────
    print(f"\n{'─'*60}")
    print(f"Score History: {history.length} days on file")
    print(f"{'─'*60}")

    # Recent 5 days table
    print(f"\n近5天评分:")
    print(history.format_score_trend_table(n=5))

    # Trend summary
    trend = history.get_trend_summary(scores)
    print(f"\n趋势分析:")
    print(trend)

    # Trend direction & regime
    print(f"\n趋势判断:")
    for col in ["risk_appetite", "commodity_cycle", "equity_sentiment", "volatility_stress"]:
        direction = history.get_trend_direction(col)
        regime, days = history.get_consecutive_regime_days(col)
        print(f"  {col:<25} 趋势: {direction}  状态: {regime} ({days}天)")

    print(f"{'='*60}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run daily market analysis")
    parser.add_argument("--date", type=str, default=None, help="Target date (YYYY-MM-DD)")
    args = parser.parse_args()
    main(args.date)
