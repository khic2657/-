"""Commodity Cycle Score — measures the strength of the commodity complex.

Inputs:
    - Oil 20d return
    - Copper 20d return
    - Iron ore 20d return
    - Black commodities average 20d return
    - Agriculture average 20d return
    - Commodity breadth (fraction of commodities with positive 20d return)

Output:
    Score in {-2, -1, 0, +1, +2}
"""

from __future__ import annotations

from market_monitor.utils.logger import get_logger
from market_monitor.utils.numbers import has_nan as _has_nan

logger = get_logger(__name__)


def _single_commodity_score(ret: float) -> int:
    if ret > 0.08:
        return 2
    if ret > 0.03:
        return 1
    if ret > -0.03:
        return 0
    if ret > -0.08:
        return -1
    return -2


def _breadth_score(breadth: float) -> int:
    """breadth ∈ [0, 1]: fraction of commodities with positive return."""
    if breadth > 0.7:
        return 2
    if breadth > 0.55:
        return 1
    if breadth > 0.45:
        return 0
    if breadth > 0.3:
        return -1
    return -2


def compute_commodity_cycle_score(
    oil_ret_20d: float,
    copper_ret_20d: float,
    iron_ore_ret_20d: float,
    black_ret_20d: float,
    agriculture_ret_20d: float,
    commodity_breadth: float,
) -> tuple[int, str]:
    """Compute Commodity Cycle Score.

    Returns:
        ``(score, interpretation)``.
        Returns ``(0, "数据不足，无法评分")`` if any input is NaN/inf.
    """
    if _has_nan(oil_ret_20d, copper_ret_20d, iron_ore_ret_20d, black_ret_20d,
                agriculture_ret_20d, commodity_breadth):
        logger.warning("Commodity Cycle: NaN/inf in inputs, returning neutral")
        return 0, "数据不足，无法评分"

    sub_scores = [
        _single_commodity_score(oil_ret_20d),
        _single_commodity_score(copper_ret_20d),
        _single_commodity_score(iron_ore_ret_20d),
        _single_commodity_score(black_ret_20d),
        _single_commodity_score(agriculture_ret_20d),
        _breadth_score(commodity_breadth),
    ]
    raw = sum(sub_scores) / len(sub_scores)
    score = max(-2, min(2, round(raw)))

    # Guard: extreme sub-scores must not be fully cancelled by averaging.
    max_sub = max(sub_scores)
    min_sub = min(sub_scores)
    if max_sub >= 2:
        score = max(score, 1)
    if min_sub <= -2:
        score = min(score, -1)

    labels = {
        2: "商品全面走强，周期共振上行",
        1: "商品偏强，多数板块上涨",
        0: "商品内部结构分化，无明确方向",
        -1: "商品偏弱，多数板块承压",
        -2: "商品全面走弱，周期下行",
    }
    return score, labels[score]
