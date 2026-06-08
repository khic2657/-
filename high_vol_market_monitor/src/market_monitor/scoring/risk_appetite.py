"""Risk Appetite Score — measures overall market risk-on / risk-off tone.

Inputs:
    - Equity performance (CSI300, SP500 20d returns)
    - VIX change (5d)
    - Gold performance (20d return) — inverse signal
    - DXY change (20d) — inverse signal
    - Commodity average performance (20d return)

Output:
    Score in {-2, -1, 0, +1, +2}
"""

from __future__ import annotations

from market_monitor.utils.logger import get_logger
from market_monitor.utils.numbers import has_nan as _has_nan

logger = get_logger(__name__)

# ── Scoring rules ────────────────────────────────────────────────────
# Each rule is a function that returns an integer in [-2, 2].
# The final score is the rounded average of sub-scores.


def _equity_score(ret_20d: float) -> int:
    """Score based on equity market performance."""
    if ret_20d > 0.05:
        return 2
    if ret_20d > 0.02:
        return 1
    if ret_20d > -0.02:
        return 0
    if ret_20d > -0.05:
        return -1
    return -2


def _vix_score(vix_change_5d: float) -> int:
    """Score based on VIX change (inverted — rising VIX = risk-off)."""
    if vix_change_5d < -0.15:
        return 2
    if vix_change_5d < -0.05:
        return 1
    if vix_change_5d < 0.05:
        return 0
    if vix_change_5d < 0.15:
        return -1
    return -2


def _gold_score(gold_ret_20d: float) -> int:
    """Score based on gold performance (inverted — rising gold = risk-off)."""
    if gold_ret_20d > 0.08:
        return -2
    if gold_ret_20d > 0.03:
        return -1
    if gold_ret_20d > -0.03:
        return 0
    if gold_ret_20d > -0.08:
        return 1
    return 2


def _dxy_score(dxy_ret_20d: float) -> int:
    """Score based on dollar strength (inverted — strong USD = risk-off)."""
    if dxy_ret_20d > 0.03:
        return -1
    if dxy_ret_20d > -0.03:
        return 0
    return 1


def _commodity_score(comm_ret_20d: float) -> int:
    """Score based on commodity performance (pro-cyclical)."""
    if comm_ret_20d > 0.05:
        return 2
    if comm_ret_20d > 0.02:
        return 1
    if comm_ret_20d > -0.02:
        return 0
    if comm_ret_20d > -0.05:
        return -1
    return -2


def compute_risk_appetite_score(
    equity_ret_20d: float,
    vix_change_5d: float,
    gold_ret_20d: float,
    dxy_ret_20d: float,
    commodity_ret_20d: float,
    equity_commodity_corr: float = 0.5,
) -> tuple[int, str]:
    """Compute Risk Appetite Score from pre-computed indicators.

    Args:
        equity_ret_20d: 20d return of equity index average.
        vix_change_5d: 5d change in VIX.
        gold_ret_20d: 20d return of gold.
        dxy_ret_20d: 20d return of DXY.
        commodity_ret_20d: 20d return of commodity average.
        equity_commodity_corr: 60d rolling correlation between equity
            and commodity averages.  When this is very low (< 0.3) it
            signals cross-asset *divergence* — markets are not moving
            in sync, which warrants a cautionary note in the label.

    Returns:
        ``(score, interpretation)`` where score is in [-2, 2].
        Returns ``(0, "数据不足，无法评分")`` if any input is NaN/inf.
    """
    if _has_nan(equity_ret_20d, vix_change_5d, gold_ret_20d, dxy_ret_20d, commodity_ret_20d):
        logger.warning("Risk Appetite: NaN/inf in inputs, returning neutral")
        return 0, "数据不足，无法评分"

    sub_scores = [
        _equity_score(equity_ret_20d),
        _vix_score(vix_change_5d),
        _gold_score(gold_ret_20d),
        _dxy_score(dxy_ret_20d),
        _commodity_score(commodity_ret_20d),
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
        2: "极度Risk-on，风险偏好全面改善",
        1: "偏Risk-on，风险偏好小幅改善",
        0: "中性，风险偏好无明确方向",
        -1: "偏Risk-off，风险偏好回落",
        -2: "极度Risk-off，避险情绪主导",
    }
    label = labels[score]

    # Cross-asset divergence warning
    if equity_commodity_corr < 0.3:
        label += "【跨资产分化警告：股商相关性偏低，市场信号不一致】"

    return score, label
