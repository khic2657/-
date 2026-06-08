#!/usr/bin/env python3
"""Generate a full daily market report (markdown) with score history tracking.

Passes a ``ScoreHistory`` to the report generator so that the report
includes a "评分趋势" section with trend analysis.

Usage:
    python examples/03_generate_daily_report.py [--date YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd

from market_monitor.data.mock_provider import MockProvider
from market_monitor.reports.daily_report import generate_daily_report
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

    # ── Load score history ────────────────────────────────────────────
    history = ScoreHistory.load(HISTORY_PATH)
    logger.info("Loaded score history: %d rows", history.length)

    # ── Generate report (with trend analysis) ─────────────────────────
    report_path = generate_daily_report(
        df,
        ref_date=ref_date,
        score_history=history,
        history_save_path=HISTORY_PATH,
    )
    print(f"\nReport generated: {report_path}")

    # Show preview
    content = report_path.read_text(encoding="utf-8")
    lines = content.split("\n")
    preview_lines = min(50, len(lines))
    print(f"\n{'─'*60}")
    print(f"Preview (first {preview_lines} lines):")
    print(f"{'─'*60}")
    print("\n".join(lines[:preview_lines]))
    print(f"{'─'*60}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate daily market report")
    parser.add_argument("--date", type=str, default=None, help="Target date (YYYY-MM-DD)")
    args = parser.parse_args()
    main(args.date)
