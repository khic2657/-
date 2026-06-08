#!/usr/bin/env python3
"""Check available data date ranges."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd

# Mock data
mock_path = Path("data/raw/mock_market_data.parquet")
if mock_path.exists():
    df = pd.read_parquet(mock_path)
    print("=== Mock Data ===")
    print(f"  Start:  {df['date'].min().date()}")
    print(f"  End:    {df['date'].max().date()}")
    print(f"  Assets: {df['asset'].nunique()}")
    print(f"  Rows:   {len(df):,}")
    print()

# EmQuant data
eq_path = Path("data/raw/emquant_market_data.parquet")
if eq_path.exists():
    df = pd.read_parquet(eq_path)
    print("=== EmQuant Data ===")
    print(f"  Start:  {df['date'].min().date()}")
    print(f"  End:    {df['date'].max().date()}")
    print(f"  Assets: {df['asset'].nunique()}")
    print(f"  Rows:   {len(df):,}")
    print()
    print("  Per asset:")
    for asset, grp in df.groupby("asset"):
        print(f"    {asset:<20} {len(grp):>5} rows  {grp['date'].min().date()} -> {grp['date'].max().date()}")
