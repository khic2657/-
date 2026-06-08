"""Asset classification helpers for grouping and aggregation."""

from __future__ import annotations

from market_monitor.data.data_schema import AssetMeta
from market_monitor.universe.asset_universe import AssetUniverse


def group_by_sector(universe: AssetUniverse) -> dict[str, list[str]]:
    """Return ``{sector: [symbol, ...]}`` mapping."""
    groups: dict[str, list[str]] = {}
    for a in universe:
        groups.setdefault(a.sector, []).append(a.symbol)
    return groups


def group_by_class(universe: AssetUniverse) -> dict[str, list[str]]:
    """Return ``{asset_class: [symbol, ...]}`` mapping."""
    groups: dict[str, list[str]] = {}
    for a in universe:
        groups.setdefault(a.asset_class, []).append(a.symbol)
    return groups


def get_commodity_symbols(universe: AssetUniverse) -> list[str]:
    """All commodity symbols."""
    return [a.symbol for a in universe if a.asset_class == "commodity"]


def get_equity_symbols(universe: AssetUniverse) -> list[str]:
    """All equity index symbols."""
    return [a.symbol for a in universe if a.asset_class == "equity_index"]


def get_volatility_symbols(universe: AssetUniverse) -> list[str]:
    """All volatility index symbols."""
    return [a.symbol for a in universe if a.asset_class == "volatility_index"]
