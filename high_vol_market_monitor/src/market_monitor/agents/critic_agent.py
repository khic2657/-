"""Critic agent - finds holes in other agents' reasoning."""

from __future__ import annotations

from typing import Any

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion


class CriticAgent(BaseAgent):
    """评论家。

    专门找其他 Agent 的逻辑漏洞、遗漏和反面论证。
    """

    name = "CriticAgent"
    role = "评论家"
    expertise = "逻辑审查"

    def analyze(self, data: dict[str, Any]) -> AgentOpinion:
        """独立分析（评论家主要在 respond 阶段发挥作用）。"""
        return self._format_opinion(
            round_num=0,
            viewpoint="评论家待命，等待各分析师提交观点后进行审查。",
            confidence=0.3,
        )

    def respond(
        self, own_opinion: AgentOpinion, others: list[AgentOpinion], data: dict[str, Any]
    ) -> AgentOpinion:
        """审查所有 Agent 的观点，找出逻辑漏洞。"""
        metrics = data.get("metrics")
        critiques = []
        suggestions = []

        for op in others:
            if op.agent_name == self.name:
                continue

            # 检查置信度过高但信号不足
            if op.confidence > 0.7 and len(op.key_signals) < 2:
                critiques.append(f"{op.agent_name} 置信度 {op.confidence:.0%} 但仅有 {len(op.key_signals)} 个信号支撑，可能过度自信。")

            # 检查是否忽略了重要数据
            if metrics:
                if op.agent_name == "CommodityAgent":
                    if abs(metrics.dxy_ret_20d) > 0.03 and "美元" not in op.viewpoint:
                        critiques.append(f"商品Agent未考虑美元变化（{metrics.dxy_ret_20d:+.1%}），美元对商品有重要影响。")

                if op.agent_name == "EquityAgent":
                    if metrics.vix_level > 20 and "VIX" not in op.viewpoint:
                        critiques.append(f"股市Agent未考虑VIX={metrics.vix_level:.1f}偏高，高波动可能影响股市持续性。")

                if op.agent_name == "MacroAgent":
                    if metrics.gold_ret_20d > 0.05 and "黄金" not in op.viewpoint:
                        critiques.append(f"宏观Agent未分析黄金走势（{metrics.gold_ret_20d:+.1%}），黄金是重要避险指标。")

            # 检查是否遗漏反面论证
            if "偏强" in op.viewpoint and len(op.risk_flags) == 0:
                critiques.append(f"{op.agent_name} 看多但未提出任何风险，应补充反面论证。")

            if "偏弱" in op.viewpoint and len(op.key_signals) < 2:
                critiques.append(f"{op.agent_name} 看空但信号不足，应加强论据。")

        # 建议
        if not critiques:
            critiques.append("各Agent观点逻辑自洽，无明显漏洞。")
            confidence = 0.3
        else:
            confidence = 0.7

        viewpoint = "逻辑审查结果：\n" + "\n".join(f"- {c}" for c in critiques)

        return self._format_opinion(
            round_num=own_opinion.round_num + 1,
            viewpoint=viewpoint,
            confidence=confidence,
            suggested_actions=suggestions,
        )
