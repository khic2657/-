"""Risk officer agent."""

from __future__ import annotations

from typing import Any

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion


class RiskAgent(BaseAgent):
    """风控官。

    综合全部数据和 Agent 讨论，给出风险评估和预警。
    """

    name = "RiskAgent"
    role = "风控官"
    expertise = "风险管理"

    def analyze(self, data: dict[str, Any]) -> AgentOpinion:
        """独立风险评估。"""
        metrics = data.get("metrics")
        scores = data.get("scores")

        if metrics is None:
            return self._format_opinion(0, "数据不足，无法评估风险。", 0.0)

        risks = []
        signals = []
        viewpoint_parts = []

        # VIX 风险
        if metrics.vix_level > 25:
            risks.append(f"VIX={metrics.vix_level:.1f}，高波动环境")
            viewpoint_parts.append(f"VIX 高达 {metrics.vix_level:.1f}，建议降低仓位或增加对冲。")
        elif metrics.vix_change_5d > 3:
            risks.append(f"VIX 5日上升 {metrics.vix_change_5d:.1f}，波动率扩散")
            viewpoint_parts.append("波动率快速攀升，需密切关注。")

        # 波动率分位风险
        if metrics.equity_rv_pct > 0.85:
            risks.append(f"股指波动率分位 {metrics.equity_rv_pct:.0%}，处于极端高位")

        # 商品广度风险
        if metrics.commodity_breadth_val < 0.2:
            risks.append(f"商品广度仅 {metrics.commodity_breadth_val:.0%}，板块全面走弱")

        # 股市风险
        a_avg = (metrics.csi300_ret_20d + metrics.csi500_ret_20d + metrics.chinext_ret_20d) / 3
        if a_avg < -0.05:
            risks.append(f"A股20日均跌 {a_avg:+.1%}，持续走弱")
            viewpoint_parts.append("A股持续走弱，需关注系统性风险。")

        # 综合风险评级
        vs_score = scores.volatility_stress if scores else 0
        if len(risks) >= 3 or vs_score >= 2:
            risk_level = "高"
            confidence = 0.8
            viewpoint_parts.insert(0, f"风险评级：高。共识别 {len(risks)} 项风险。")
        elif len(risks) >= 1 or vs_score >= 1:
            risk_level = "中"
            confidence = 0.6
            viewpoint_parts.insert(0, f"风险评级：中。共识别 {len(risks)} 项风险。")
        else:
            risk_level = "低"
            confidence = 0.5
            viewpoint_parts.insert(0, "风险评级：低。当前无显著风险信号。")

        signals.append(f"风险评级: {risk_level}")

        viewpoint = " ".join(viewpoint_parts) if viewpoint_parts else "风险可控。"

        return self._format_opinion(
            round_num=0,
            viewpoint=viewpoint,
            confidence=confidence,
            key_signals=signals,
            risk_flags=risks,
        )

    def respond(
        self, own_opinion: AgentOpinion, others: list[AgentOpinion], data: dict[str, Any]
    ) -> AgentOpinion:
        """汇总所有 Agent 的风险信号。"""
        all_risks = list(own_opinion.risk_flags)

        for op in others:
            if op.agent_name == self.name:
                continue
            all_risks.extend(op.risk_flags)

        # 去重
        unique_risks = list(dict.fromkeys(all_risks))

        if len(unique_risks) > len(own_opinion.risk_flags):
            new_viewpoint = own_opinion.viewpoint
            new_viewpoint += f" 汇总所有Agent风险信号，共 {len(unique_risks)} 项。"
            return self._format_opinion(
                round_num=own_opinion.round_num + 1,
                viewpoint=new_viewpoint,
                confidence=min(own_opinion.confidence + 0.1, 1.0),
                key_signals=own_opinion.key_signals,
                risk_flags=unique_risks,
            )

        return own_opinion
