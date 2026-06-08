"""Shared fixtures for tests."""

from __future__ import annotations

import pandas as pd
import pytest

from market_monitor.data.mock_provider import MockProvider


@pytest.fixture(scope="session")
def mock_provider() -> MockProvider:
    """Session-scoped MockProvider with fixed seed."""
    return MockProvider(start_date="2023-01-01", end_date="2024-12-31", seed=42)


@pytest.fixture(scope="session")
def mock_df(mock_provider: MockProvider) -> pd.DataFrame:
    """Full mock DataFrame for testing."""
    return mock_provider.get_daily_bars(
        mock_provider.list_assets(), "2023-01-01", "2024-12-31"
    )
