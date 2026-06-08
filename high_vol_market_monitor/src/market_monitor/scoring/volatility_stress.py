"""Volatility Stress Score — measures market stress via vol indices.

Inputs:
    - VIX level and 5d change
    - CHINA_OPTION_IV level and 5d change
    - COMMODITY_OPTION_IV level and 5d change
    - Equity realized vol (20d)
    - Commodity realized vol (20d)

Output:
    Score in {-2, -1, 0, +1, +2}
    (higher = more stress, so +2 = extreme stress, -2 = very calm)
"""

from __future__ import annotations

from market_monitor.utils.logger import get_logger
from market_monitor.utils.numbers import has_nan as _has_nan

logger = get_logger(__name__)


def _vix_level_score(vix: float) -> int:
    if vix > 35:
        return 2
    if vix > 25:
        return 1
    if vix > 18:
        return 0
    if vix > 13:
        return -1
    return -2


def _vix_change_score(vix_change_5d: float) -> int:
    """Score VIX 5-day **absolute** change.

    Thresholds are calibrated for VIX levels (typical range 12–40):
    +5 points in 5 days is a significant spike (e.g. 20→25).
    """
    if vix_change_5d > 5.0:
        return 2
    if vix_change_5d > 2.0:
        return 1
    if vix_change_5d > -2.0:
        return 0
    if vix_change_5d > -5.0:
        return -1
    return -2


def _iv_level_score(iv: float) -> int:
    if iv > 35:
        return 2
    if iv > 25:
        return 1
    if iv > 18:
        return 0
    if iv > 13:
        return -1
    return -2


def _rv_percentile_score(rv_pct: float) -> int:
    """Realized vol percentile (0-1)."""
    if rv_pct > 0.90:
        return 2
    if rv_pct > 0.70:
        return 1
    if rv_pct > 0.30:
        return 0
    if rv_pct > 0.10:
        return -1
    return -2


def compute_volatility_stress_score(
    vix_level: float,
    vix_change_5d: float,
    china_iv: float = 20.0,
    china_iv_change_5d: float = 0.0,
    commodity_iv: float = 22.0,
    commodity_iv_change_5d: float = 0.0,
    equity_rv_pct: float = 0.5,
    commodity_rv_pct: float = 0.5,
) -> tuple[int, str]:
    """Compute Volatility Stress Score.

    Returns:
        ``(score, interpretation)`` where higher = more stress.
        Returns ``(0, "数据不足，无法评分")`` if any input is NaN/inf.
    """
    if _has_nan(vix_level, vix_change_5d, china_iv, commodity_iv, equity_rv_pct, commodity_rv_pct):
        logger.warning("Volatility Stress: NaN/inf in inputs, returning neutral")
        return 0, "数据不足，无法评分"

    sub_scores = [
        _vix_level_score(vix_level),
        _vix_change_score(vix_change_5d),
        _iv_level_score(china_iv),
        _iv_level_score(commodity_iv),
        _rv_percentile_score(equity_rv_pct),
        _rv_percentile_score(commodity_rv_pct),
    ]
    raw = sum(sub_scores) / len(sub_scores)
    score = max(-2, min(2, round(raw)))

    # Guard: extreme sub-scores must not be fully cancelled by averaging.
    # When any sub-score reaches the boundary (+/-2), the final score is
    # pulled at least one step in that direction.
    max_sub = max(sub_scores)
    min_sub = min(sub_scores)
    if max_sub >= 2:
        score = max(score, 1)
    if min_sub <= -2:
        score = min(score, -1)

    labels = {
        2: "极端波动压力，市场恐慌",
        1: "波动率偏高，压力上升",
        0: "波动率正常，无明显压力",
        -1: "波动率偏低，市场平静",
        -2: "极低波动，市场过度自满",
    }
    return score, labels[score]
