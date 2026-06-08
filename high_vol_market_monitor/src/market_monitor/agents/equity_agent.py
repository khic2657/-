"""Equity market analyst agent."""

from __future__ import annotations

from typing import Any

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion


class EquityAgent(BaseAgent):
    """股市分析师。

    专注于分析 A股/港股/美股 的情绪、风格、成交量。
    """

    name = "EquityAgent"
    role = "股市分析师"
    expertise = "股票市场"

    def analyze(self, data: dict[str, Any]) -> AgentOpinion:
        """分析股市状态。"""
        metrics = data.get("metrics")
        scores = data.get("scores")

        if metrics is None:
            return self._format_opinion(0, "数据不足，无法分析股市。", 0.0)

        signals = []
        risks = []
        viewpoint_parts = []

        # A股分析
        a_share_rets = {
            "沪深300": metrics.csi300_ret_20d,
            "中证500": metrics.csi500_ret_20d,
            "创业板": metrics.chinext_ret_20d,
        }
        a_positive = sum(1 for r in a_share_rets.values() if r > 0)
        a_avg = sum(a_share_rets.values()) / len(a_share_rets)

        if a_avg > 0.03:
            viewpoint_parts.append(f"A股整体偏强，三大指数20日均涨{a_avg:+.1%}。")
            signals.append(f"A股均涨{a_avg:+.1%}")
        elif a_avg < -0.03:
            viewpoint_parts.append(f"A股整体偏弱，三大指数20日均跌{a_avg:+.1%}。")
            signals.append(f"A股均跌{a_avg:+.1%}")
            risks.append("A股持续走弱需关注")

        # 风格判断
        if metrics.chinext_ret_20d > metrics.csi300_ret_20d + 0.03:
            viewpoint_parts.append("创业板跑赢沪深300，成长风格占优。")
            signals.append("成长风格占优")
        elif metrics.csi300_ret_20d > metrics.chinext_ret_20d + 0.03:
            viewpoint_parts.append("沪深300跑赢创业板，价值风格占优。")
            signals.append("价值风格占优")

        # 美股分析
        us_avg = (metrics.nasdaq_ret_20d + metrics.sp500_ret_20d) / 2
        if abs(us_avg) > 0.03:
            direction = "偏强" if us_avg > 0 else "偏弱"
            viewpoint_parts.append(f"美股{direction}（纳指{metrics.nasdaq_ret_20d:+.1%}，标普{metrics.sp500_ret_20d:+.1%}）。")
            signals.append(f"美股{direction}")

        # 港股分析
        if abs(metrics.hstech_ret_20d) > 0.05:
            direction = "走强" if metrics.hstech_ret_20d > 0 else "走弱"
            viewpoint_parts.append(f"恒生科技{direction}（{metrics.hstech_ret_20d:+.1%}）。")
            signals.append(f"恒生科技{direction}")

        # 综合判断
        es_score = scores.equity_sentiment if scores else 0
        if es_score >= 1:
            confidence = 0.7
            viewpoint_parts.insert(0, f"股市情绪评分 {es_score:+d}，整体偏强。")
        elif es_score <= -1:
            confidence = 0.7
            viewpoint_parts.insert(0, f"股市情绪评分 {es_score:+d}，整体偏弱。")
        else:
            confidence = 0.4
            viewpoint_parts.insert(0, f"股市情绪评分 {es_score:+d}，信号混合。")

        viewpoint = " ".join(viewpoint_parts) if viewpoint_parts else "股市无显著信号。"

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

            # 如果商品 Agent 看好通胀但股市强，提出分歧
            if op.agent_name == "CommodityAgent":
                if "通胀" in op.viewpoint:
                    a_avg = (metrics.csi300_ret_20d + metrics.csi500_ret_20d + metrics.chinext_ret_20d) / 3
                    if a_avg > 0.02:
                        supplement.append("商品Agent提到通胀，但A股仍偏强，市场可能尚未定价通胀风险")

            # 如果宏观 Agent 看空但股市强
            if op.agent_name == "MacroAgent":
                if "偏空" in op.viewpoint or "风险" in op.viewpoint:
                    a_avg = (metrics.csi300_ret_20d + metrics.csi500_ret_20d + metrics.chinext_ret_20d) / 3
                    if a_avg > 0.02:
                        disagrees.append(f"宏观Agent偏空，但A股实际走强，需关注宏观与微观的分歧")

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
