#!/usr/bin/env python3
"""Generate mock multi-asset market data and save to parquet.

Usage:
    python examples/01_generate_mock_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add project src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from market_monitor.data.mock_provider import MockProvider
from market_monitor.data.data_validator import validate_daily_bars
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


def main() -> None:
    # ── Generate ──────────────────────────────────────────────────────
    logger.info("Generating mock data...")
    provider = MockProvider(
        start_date="2019-01-01",
        end_date="2025-12-31",
        seed=42,
    )

    # Get all data
    all_assets = provider.list_assets()
    df = provider.get_daily_bars(all_assets, "2019-01-01", "2025-12-31")

    # ── Validate ──────────────────────────────────────────────────────
    logger.info("Validating data...")
    result = validate_daily_bars(df)
    print(result.summary())

    # ── Save ──────────────────────────────────────────────────────────
    output_path = Path("data/raw/mock_market_data.parquet")
    provider.save_to_parquet(output_path)

    # ── Summary ───────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"Mock data generation complete")
    print(f"{'='*60}")
    print(f"  Date range:  {df['date'].min().date()} → {df['date'].max().date()}")
    print(f"  Assets:      {df['asset'].nunique()}")
    print(f"  Total rows:  {len(df):,}")
    print(f"  Output:      {output_path}")
    print(f"{'='*60}")

    # Show asset breakdown
    print(f"\nAsset breakdown:")
    for cls, grp in df.groupby("asset_class"):
        print(f"  {cls:20s}: {grp['asset'].nunique()} assets")


if __name__ == "__main__":
    main()
