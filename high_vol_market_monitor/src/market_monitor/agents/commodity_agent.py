"""Commodity market analyst agent."""

from __future__ import annotations

from typing import Any

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion


class CommodityAgent(BaseAgent):
    """商品市场分析师。

    专注于分析商品板块的强弱、周期位置、板块轮动。
    """

    name = "CommodityAgent"
    role = "商品分析师"
    expertise = "大宗商品"

    def analyze(self, data: dict[str, Any]) -> AgentOpinion:
        """分析商品市场状态。"""
        metrics = data.get("metrics")
        scores = data.get("scores")

        if metrics is None:
            return self._format_opinion(0, "数据不足，无法分析商品市场。", 0.0)

        # 收集关键信号
        signals = []
        risks = []
        viewpoint_parts = []

        # 黄金分析
        if abs(metrics.gold_ret_20d) > 0.03:
            direction = "走强" if metrics.gold_ret_20d > 0 else "走弱"
            signals.append(f"黄金20日{direction} {metrics.gold_ret_20d:+.1%}")
            if metrics.gold_ret_20d > 0.05:
                viewpoint_parts.append(f"黄金显著走强（{metrics.gold_ret_20d:+.1%}），可能反映避险需求或通胀预期。")
            elif metrics.gold_ret_20d < -0.05:
                viewpoint_parts.append(f"黄金明显走弱（{metrics.gold_ret_20d:+.1%}），风险偏好可能改善。")

        # 原油分析
        if abs(metrics.oil_ret_20d) > 0.05:
            direction = "上涨" if metrics.oil_ret_20d > 0 else "下跌"
            signals.append(f"原油20日{direction} {metrics.oil_ret_20d:+.1%}")
            if metrics.oil_ret_20d > 0.08:
                viewpoint_parts.append(f"原油大幅上涨（{metrics.oil_ret_20d:+.1%}），关注供给扰动或通胀压力。")
                risks.append("原油上涨可能推升通胀预期")
            elif metrics.oil_ret_20d < -0.08:
                viewpoint_parts.append(f"原油大幅下跌（{metrics.oil_ret_20d:+.1%}），可能反映需求担忧。")
                risks.append("原油下跌可能预示经济放缓")

        # 铜分析
        if abs(metrics.copper_ret_20d) > 0.05:
            direction = "走强" if metrics.copper_ret_20d > 0 else "走弱"
            signals.append(f"铜20日{direction} {metrics.copper_ret_20d:+.1%}")
            viewpoint_parts.append(f"铜{direction}（{metrics.copper_ret_20d:+.1%}），铜博士信号{'积极' if metrics.copper_ret_20d > 0 else '消极'}。")

        # 黑色系分析
        if abs(metrics.black_ret_20d) > 0.05:
            direction = "走强" if metrics.black_ret_20d > 0 else "走弱"
            signals.append(f"黑色系{direction} {metrics.black_ret_20d:+.1%}")

        # 商品广度
        if metrics.commodity_breadth_val > 0.7:
            viewpoint_parts.append(f"商品广度高达{metrics.commodity_breadth_val:.0%}，板块共振上行。")
            signals.append("商品广度高，多板块共振")
        elif metrics.commodity_breadth_val < 0.3:
            viewpoint_parts.append(f"商品广度仅{metrics.commodity_breadth_val:.0%}，板块分化严重。")
            signals.append("商品广度低，板块分化")

        # 综合判断
        cc_score = scores.commodity_cycle if scores else 0
        if cc_score >= 1:
            confidence = 0.7
            viewpoint_parts.insert(0, f"商品周期评分 {cc_score:+d}，整体偏强。")
        elif cc_score <= -1:
            confidence = 0.7
            viewpoint_parts.insert(0, f"商品周期评分 {cc_score:+d}，整体偏弱。")
        else:
            confidence = 0.4
            viewpoint_parts.insert(0, f"商品周期评分 {cc_score:+d}，内部结构分化。")

        viewpoint = " ".join(viewpoint_parts) if viewpoint_parts else "商品市场无显著信号。"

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
        agrees = []
        supplement = []

        for op in others:
            if op.agent_name == self.name:
                continue

            # 如果宏观 Agent 看空但商品走强，提出异议
            if op.agent_name == "MacroAgent":
                if "风险偏好下降" in op.viewpoint or "避险" in op.viewpoint:
                    if metrics.gold_ret_20d > 0.03:
                        agrees.append(f"同意{op.agent_name}的避险判断，黄金走强印证了这一点")
                    if metrics.commodity_breadth_val > 0.5:
                        disagrees.append(f"但商品广度仍有{metrics.commodity_breadth_val:.0%}，并非全面风险偏好下降")

            # 如果股市 Agent 看好但商品弱，提出分歧
            if op.agent_name == "EquityAgent":
                if "偏强" in op.viewpoint and metrics.commodity_breadth_val < 0.4:
                    supplement.append(f"股市{op.viewpoint[:20]}，但商品广度仅{metrics.commodity_breadth_val:.0%}，信号不一致")

        new_viewpoint = own_opinion.viewpoint
        if supplement:
            new_viewpoint += " " + "；".join(supplement) + "。"

        return self._format_opinion(
            round_num=own_opinion.round_num + 1,
            viewpoint=new_viewpoint,
            confidence=own_opinion.confidence,
            key_signals=own_opinion.key_signals,
            risk_flags=own_opinion.risk_flags,
            agrees_with=agrees,
            disagrees_with=disagrees,
        )
