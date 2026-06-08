"""Cross-asset strategist agent."""

from __future__ import annotations

from typing import Any

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion


class CrossAssetAgent(BaseAgent):
    """跨资产策略师。

    综合分析各资产类别之间的一致性/矛盾。
    """

    name = "CrossAssetAgent"
    role = "跨资产策略师"
    expertise = "跨资产分析"

    def analyze(self, data: dict[str, Any]) -> AgentOpinion:
        """分析跨资产一致性。"""
        metrics = data.get("metrics")
        scores = data.get("scores")

        if metrics is None or scores is None:
            return self._format_opinion(0, "数据不足，无法做跨资产分析。", 0.0)

        signals = []
        viewpoint_parts = []

        ra = scores.risk_appetite
        cc = scores.commodity_cycle
        es = scores.equity_sentiment
        vs = scores.volatility_stress

        # 一致性判断
        if ra >= 1 and es >= 1 and vs <= 0:
            viewpoint_parts.append("当前市场呈现 Consistent Risk-on 格局：股市走强、波动率回落。")
            signals.append("Consistent Risk-on")
            confidence = 0.8
        elif ra <= -1 and es <= -1 and vs >= 1:
            viewpoint_parts.append("当前市场呈现 Consistent Risk-off 格局：股市承压、波动率上升。")
            signals.append("Consistent Risk-off")
            confidence = 0.8
        elif ra >= 1 and cc >= 1:
            viewpoint_parts.append("风险偏好与商品共振走强，可能反映流动性宽松或通胀预期升温。")
            signals.append("Risk-on + 商品共振")
            confidence = 0.7
        elif ra <= -1 and cc <= -1:
            viewpoint_parts.append("风险偏好与商品同步走弱，需关注衰退担忧。")
            signals.append("Risk-off + 商品走弱")
            confidence = 0.7
        elif abs(ra - es) >= 2:
            viewpoint_parts.append(f"股市（{es:+d}）与整体风险偏好（{ra:+d}）信号不一致，市场结构分化。")
            signals.append("股市与风险偏好分化")
            confidence = 0.5
        else:
            viewpoint_parts.append("跨资产信号混合，暂无明确一致主线。")
            signals.append("Mixed signals")
            confidence = 0.3

        # 矛盾识别
        contradictions = []
        if cc >= 1 and es <= -1:
            contradictions.append("商品强但股市弱，可能反映供给驱动的通胀")
        if cc <= -1 and es >= 1:
            contradictions.append("商品弱但股市强，可能反映需求结构分化")
        if metrics.gold_ret_20d > 0.05 and metrics.dxy_ret_20d > 0.02:
            contradictions.append("黄金与美元同涨，罕见组合，需关注驱动因素")

        if contradictions:
            viewpoint_parts.append("矛盾点：" + "；".join(contradictions) + "。")

        viewpoint = " ".join(viewpoint_parts)

        return self._format_opinion(
            round_num=0,
            viewpoint=viewpoint,
            confidence=confidence,
            key_signals=signals,
        )

    def respond(
        self, own_opinion: AgentOpinion, others: list[AgentOpinion], data: dict[str, Any]
    ) -> AgentOpinion:
        """综合其他 Agent 观点，识别共识和分歧。"""
        agrees = []
        disagrees = []

        # 收集所有 Agent 的关键信号
        all_signals = []
        for op in others:
            if op.agent_name == self.name:
                continue
            all_signals.extend(op.key_signals)

        # 检查共识
        if "A股均涨" in " ".join(all_signals) and "商品广度高" in " ".join(all_signals):
            agrees.append("股市与商品共振，共识看多")

        # 检查分歧
        equity_strong = any("偏强" in s for s in all_signals)
        commodity_weak = any("偏弱" in s or "分化" in s for s in all_signals)
        if equity_strong and commodity_weak:
            disagrees.append("股市偏强但商品分化，信号不一致")

        return self._format_opinion(
            round_num=own_opinion.round_num + 1,
            viewpoint=own_opinion.viewpoint,
            confidence=own_opinion.confidence,
            key_signals=own_opinion.key_signals,
            agrees_with=agrees,
            disagrees_with=disagrees,
        )
