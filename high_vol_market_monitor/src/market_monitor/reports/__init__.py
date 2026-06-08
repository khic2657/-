"""Reports package — public API for report helpers.

The web module and other consumers should import from here rather
than reaching into private functions in ``html_report`` or
``daily_report``.
"""

from market_monitor.reports.daily_report import (
    _cross_asset_section as cross_asset_section,
    _generate_narrative as generate_narrative,
)
from market_monitor.reports.html_report import (
    _SECTOR_MAP as SECTOR_MAP,
    _SECTOR_ORDER as SECTOR_ORDER,
    _build_asset_returns as build_asset_returns,
    _build_heatmap_data as build_heatmap_data,
    _build_sector_summary as build_sector_summary,
    _build_trend_data as build_trend_data,
    _build_watchlist_items as build_watchlist_items,
    _commodity_data as commodity_data,
    _equity_data as equity_data,
    _ret_color as ret_color,
    _score_color as score_color,
    _volatility_data as volatility_data,
)

__all__ = [
    "SECTOR_MAP",
    "SECTOR_ORDER",
    "build_asset_returns",
    "build_heatmap_data",
    "build_sector_summary",
    "build_trend_data",
    "build_watchlist_items",
    "commodity_data",
    "cross_asset_section",
    "equity_data",
    "generate_narrative",
    "ret_color",
    "score_color",
    "volatility_data",
]
