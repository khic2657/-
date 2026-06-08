"""Asset universe loader — reads config/asset_universe.yaml and provides
a flat list of :class:`AssetMeta` objects used throughout the framework.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from market_monitor.data.data_schema import AssetMeta
from market_monitor.utils.config_loader import load_yaml, resolve_config_path
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


# Map YAML sector names → canonical asset_class + sector
_SECTOR_CLASS_MAP: dict[str, tuple[str, str]] = {
    "precious_metals":   ("commodity", "precious_metals"),
    "energy":            ("commodity", "energy"),
    "industrial_metals": ("commodity", "industrial_metals"),
    "black_commodities": ("commodity", "black_commodities"),
    "agriculture":       ("commodity", "agriculture"),
    "china":             ("equity_index", "china_equity"),
    "hongkong":          ("equity_index", "hongkong_equity"),
    "us":                ("equity_index", "us_equity"),
}

_ASSET_CLASS_MAP: dict[str, str] = {
    "volatility": "volatility_index",
    "fx": "fx",
    "rates": "rates",
}


@dataclass
class AssetUniverse:
    """In-memory representation of the full asset universe.

    Populated from ``config/asset_universe.yaml``.
    """

    assets: list[AssetMeta] = field(default_factory=list)
    _by_symbol: dict[str, AssetMeta] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        self._by_symbol = {a.symbol: a for a in self.assets}

    # ── Lookups ───────────────────────────────────────────────────────
    def get(self, symbol: str) -> AssetMeta | None:
        return self._by_symbol.get(symbol)

    def symbols(self) -> list[str]:
        return [a.symbol for a in self.assets]

    def filter_by_class(self, asset_class: str) -> list[AssetMeta]:
        return [a for a in self.assets if a.asset_class == asset_class]

    def filter_by_sector(self, sector: str) -> list[AssetMeta]:
        return [a for a in self.assets if a.sector == sector]

    def sector_symbols(self, sector: str) -> list[str]:
        return [a.symbol for a in self.filter_by_sector(sector)]

    # ── Class-level factory ───────────────────────────────────────────
    @classmethod
    def from_yaml(cls, path: str | Path | None = None) -> "AssetUniverse":
        """Load universe from YAML config.

        Args:
            path: Explicit path to ``asset_universe.yaml``.
                  If *None*, auto-resolve from project config dir.

        Returns:
            Populated :class:`AssetUniverse`.
        """
        if path is None:
            path = resolve_config_path("asset_universe.yaml")
        cfg = load_yaml(path)
        assets: list[AssetMeta] = []

        # Commodities
        for sector, entries in cfg.get("commodities", {}).items():
            ac, sec = _SECTOR_CLASS_MAP.get(sector, ("commodity", sector))
            for entry in entries:
                if isinstance(entry, dict):
                    sym = entry["symbol"]
                    name = entry.get("name", sym)
                else:
                    sym, name = entry, entry
                assets.append(AssetMeta(symbol=sym, name=name, asset_class=ac, sector=sec))

        # Equity
        for sector, entries in cfg.get("equity", {}).items():
            ac, sec = _SECTOR_CLASS_MAP.get(sector, ("equity_index", sector))
            for entry in entries:
                if isinstance(entry, dict):
                    sym = entry["symbol"]
                    name = entry.get("name", sym)
                else:
                    sym, name = entry, entry
                assets.append(AssetMeta(symbol=sym, name=name, asset_class=ac, sector=sec))

        # Volatility, FX, Rates
        for group_name in ("volatility", "fx", "rates"):
            ac = _ASSET_CLASS_MAP.get(group_name, group_name)
            for entry in cfg.get(group_name, []):
                if isinstance(entry, dict):
                    sym = entry["symbol"]
                    name = entry.get("name", sym)
                else:
                    sym, name = entry, entry
                assets.append(AssetMeta(symbol=sym, name=name, asset_class=ac, sector=group_name))

        universe = cls(assets=assets)
        logger.info("Loaded asset universe: %d assets", len(assets))
        return universe

    def __len__(self) -> int:
        return len(self.assets)

    def __iter__(self):
        return iter(self.assets)
