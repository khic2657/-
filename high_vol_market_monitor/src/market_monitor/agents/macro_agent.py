"""Macro strategist agent."""

from __future__ import annotations

from typing import Any

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion


class MacroAgent(BaseAgent):
    """宏观策略师。

    专注于分析 VIX、利率、外汇、宏观环境。
    """

    name = "MacroAgent"
    role = "宏观策略师"
    expertise = "宏观经济"

    def analyze(self, data: dict[str, Any]) -> AgentOpinion:
        """分析宏观环境。"""
        metrics = data.get("metrics")
        scores = data.get("scores")

        if metrics is None:
            return self._format_opinion(0, "数据不足，无法分析宏观环境。", 0.0)

        signals = []
        risks = []
        viewpoint_parts = []

        # VIX 分析
        if metrics.vix_level > 25:
            viewpoint_parts.append(f"VIX 高达 {metrics.vix_level:.1f}，市场恐慌情绪浓厚。")
            signals.append(f"VIX={metrics.vix_level:.1f} 高恐慌")
            risks.append("高波动率环境，风险控制优先")
        elif metrics.vix_level > 20:
            viewpoint_parts.append(f"VIX 为 {metrics.vix_level:.1f}，略高于正常水平，市场不确定性增加。")
            signals.append(f"VIX={metrics.vix_level:.1f} 偏高")
        elif metrics.vix_level < 15:
            viewpoint_parts.append(f"VIX 低至 {metrics.vix_level:.1f}，市场平静，但需警惕低波动后的突变。")
            signals.append(f"VIX={metrics.vix_level:.1f} 低波动")

        # VIX 变化
        if metrics.vix_change_5d > 3:
            viewpoint_parts.append(f"VIX 5日上升 {metrics.vix_change_5d:.1f}，波动率快速攀升。")
            signals.append("VIX 5日大幅上升")
            risks.append("波动率扩散风险")
        elif metrics.vix_change_5d < -3:
            viewpoint_parts.append(f"VIX 5日下降 {metrics.vix_change_5d:.1f}，恐慌情绪缓解。")
            signals.append("VIX 5日大幅下降")

        # 美元分析
        if abs(metrics.dxy_ret_20d) > 0.02:
            direction = "走强" if metrics.dxy_ret_20d > 0 else "走弱"
            viewpoint_parts.append(f"美元20日{direction}（{metrics.dxy_ret_20d:+.1%}）。")
            signals.append(f"美元{direction}")
            if metrics.dxy_ret_20d > 0.03:
                risks.append("美元走强可能压制新兴市场和商品")

        # 波动率分位
        if metrics.equity_rv_pct > 0.8:
            viewpoint_parts.append(f"股指已实现波动率处于{metrics.equity_rv_pct:.0%}分位，偏高。")
            signals.append("股指波动率分位偏高")
        elif metrics.equity_rv_pct < 0.2:
            viewpoint_parts.append(f"股指已实现波动率处于{metrics.equity_rv_pct:.0%}分位，偏低。")

        # 综合判断
        ra_score = scores.risk_appetite if scores else 0
        vs_score = scores.volatility_stress if scores else 0

        if vs_score >= 1:
            confidence = 0.7
            viewpoint_parts.insert(0, f"波动率压力评分 {vs_score:+d}，宏观环境偏紧。")
        elif vs_score <= -1:
            confidence = 0.6
            viewpoint_parts.insert(0, f"波动率压力评分 {vs_score:+d}，宏观环境宽松。")
        else:
            confidence = 0.4
            viewpoint_parts.insert(0, f"波动率压力评分 {vs_score:+d}，宏观环境平稳。")

        viewpoint = " ".join(viewpoint_parts) if viewpoint_parts else "宏观环境无显著变化。"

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
        """回应其他 Agent 的观点。"""
        metrics = data.get("metrics")
        if metrics is None:
            return own_opinion

        disagrees = []
        supplement = []

        for op in others:
            if op.agent_name == self.name:
                continue

            # 如果商品 Agent 看好但 VIX 高，提出警告
            if op.agent_name == "CommodityAgent":
                if "偏强" in op.viewpoint and metrics.vix_level > 20:
                    supplement.append(f"商品Agent看好商品，但VIX={metrics.vix_level:.1f}偏高，高波动环境下商品上涨可能不持续")

            # 如果股市 Agent 看好但 VIX 上升
            if op.agent_name == "EquityAgent":
                if "偏强" in op.viewpoint and metrics.vix_change_5d > 2:
                    disagrees.append(f"股市Agent看好，但VIX 5日上升{metrics.vix_change_5d:.1f}，需警惕情绪反转")

        new_viewpoint = own_opinion.viewpoint
        if supplement:
            new_viewpoint += " " + "；".join(supplement) + "。"

        return self._format_opinion(
            round_num=own_opinion.round_num + 1,
            viewpoint=new_viewpoint,
            confidence=own_opinion.confidence,
            key_signals=own_opinion.key_signals,
            risk_flags=own_opinion.risk_flags,
            disagrees_with=disagrees,
        )
