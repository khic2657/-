"""Equity Sentiment Score — measures equity market risk appetite.

Inputs:
    - CSI300 20d return
    - CSI500 20d return
    - CHINEXT 20d return
    - HSTECH 20d return
    - NASDAQ 20d return
    - SP500 20d return
    - A-share turnover change (5d) — placeholder, uses volume proxy

Output:
    Score in {-2, -1, 0, +1, +2}
"""

from __future__ import annotations

from market_monitor.utils.logger import get_logger
from market_monitor.utils.numbers import has_nan as _has_nan

logger = get_logger(__name__)


def _index_score(ret: float) -> int:
    if ret > 0.05:
        return 2
    if ret > 0.02:
        return 1
    if ret > -0.02:
        return 0
    if ret > -0.05:
        return -1
    return -2


def _turnover_score(vol_change_5d: float) -> int:
    """Rising turnover with rising prices = bullish; rising turnover
    with falling prices = bearish.  Here we just score the volume change
    direction (positive = constructive)."""
    if vol_change_5d > 0.20:
        return 1
    if vol_change_5d > -0.20:
        return 0
    return -1


def compute_equity_sentiment_score(
    csi300_ret: float,
    csi500_ret: float,
    chinext_ret: float,
    hstech_ret: float,
    nasdaq_ret: float,
    sp500_ret: float,
    volume_change_5d: float = 0.0,
) -> tuple[int, str]:
    """Compute Equity Sentiment Score.

    Returns:
        ``(score, interpretation)``.
        Returns ``(0, "数据不足，无法评分")`` if any input is NaN/inf.
    """
    if _has_nan(csi300_ret, csi500_ret, chinext_ret, hstech_ret, nasdaq_ret, sp500_ret):
        logger.warning("Equity Sentiment: NaN/inf in inputs, returning neutral")
        return 0, "数据不足，无法评分"

    sub_scores = [
        _index_score(csi300_ret),
        _index_score(csi500_ret),
        _index_score(chinext_ret),
        _index_score(hstech_ret),
        _index_score(nasdaq_ret),
        _index_score(sp500_ret),
        _turnover_score(volume_change_5d),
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
        2: "全球股市全面走强，风险偏好高涨",
        1: "股市偏强，多数指数上涨",
        0: "股市信号混合，无明确方向",
        -1: "股市偏弱，多数指数承压",
        -2: "全球股市全面走弱，避险情绪蔓延",
    }
    return score, labels[score]
