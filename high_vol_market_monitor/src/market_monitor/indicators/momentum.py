"""Momentum indicators — re-exports from trend module for backward compatibility.

All momentum calculations live in :mod:`trend`; this module provides
a flat import surface.
"""

from market_monitor.indicators.trend import momentum as simple_momentum
from market_monitor.indicators.trend import compute_all_trends as compute_all_momentum

__all__ = ["simple_momentum", "compute_all_momentum"]
