"""Feedback loop for agent learning and improvement."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from market_monitor.agents.base_agent import AgentOpinion
from market_monitor.agents.discussion_group import DiscussionResult
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class Feedback:
    """Feedback for a single agent on a single period."""

    agent_name: str
    period: str                          # e.g. "2025-01-06 ~ 2025-01-10"
    predicted_direction: str             # Agent 的判断
    actual_direction: str                # 实际走势
    accuracy: float                      # 准确率 0-1
    bias: str = ""                       # 偏差方向
    notes: str = ""


@dataclass
class AgentPerformance:
    """Cumulative performance tracking for an agent."""

    agent_name: str
    total_periods: int = 0
    correct_predictions: int = 0
    accuracy: float = 0.0
    bias_direction: str = ""             # "bullish" / "bearish" / "neutral"
    recent_accuracy: float = 0.0         # 最近5期准确率

    def update(self, feedback: Feedback) -> None:
        self.total_periods += 1
        if feedback.accuracy > 0.5:
            self.correct_predictions += 1
        self.accuracy = self.correct_predictions / self.total_periods if self.total_periods > 0 else 0


class FeedbackLoop:
    """反馈循环系统。

    功能：
    1. 回顾 Agent 上期判断 vs 实际走势
    2. 计算准确率和偏差
    3. 根据反馈调整 Agent 权重和评分阈值
    4. 保存历史记录
    """

    def __init__(self, memory_dir: str | Path = "data/agent_memory") -> None:
        self.memory_dir = Path(memory_dir)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.performances: dict[str, AgentPerformance] = {}
        self.feedback_history: list[Feedback] = []
        self._load_history()

    def evaluate_accuracy(
        self,
        opinions: list[AgentOpinion],
        actual_data: dict[str, Any],
    ) -> list[Feedback]:
        """评估 Agent 判断的准确率。

        Args:
            opinions: Agent 的观点列表
            actual_data: 实际市场数据，包含:
                - equity_return: 实际股市收益
                - commodity_return: 实际商品收益
                - vix_change: 实际 VIX 变化

        Returns:
            反馈列表
        """
        feedbacks = []

        for op in opinions:
            if op.round_num > 0:  # 只评估独立分析（Round 0）
                continue

            # 简单的方向判断准确率
            predicted = self._extract_direction(op)
            actual_equity = actual_data.get("equity_return", 0)
            actual_commodity = actual_data.get("commodity_return", 0)
            actual_vix = actual_data.get("vix_change", 0)

            # 根据 Agent 类型判断准确率
            if op.agent_name in ("EquityAgent", "CrossAssetAgent"):
                if predicted == "bullish" and actual_equity > 0:
                    accuracy = 1.0
                elif predicted == "bearish" and actual_equity < 0:
                    accuracy = 1.0
                elif predicted == "neutral":
                    accuracy = 0.5
                else:
                    accuracy = 0.0
            elif op.agent_name == "CommodityAgent":
                if predicted == "bullish" and actual_commodity > 0:
                    accuracy = 1.0
                elif predicted == "bearish" and actual_commodity < 0:
                    accuracy = 1.0
                elif predicted == "neutral":
                    accuracy = 0.5
                else:
                    accuracy = 0.0
            elif op.agent_name == "MacroAgent":
                if predicted == "bearish" and actual_vix > 0:
                    accuracy = 1.0
                elif predicted == "bullish" and actual_vix < 0:
                    accuracy = 1.0
                elif predicted == "neutral":
                    accuracy = 0.5
                else:
                    accuracy = 0.0
            else:
                accuracy = 0.5  # 其他 Agent 默认中性

            feedback = Feedback(
                agent_name=op.agent_name,
                period=actual_data.get("period", ""),
                predicted_direction=predicted,
                actual_direction="bullish" if actual_equity > 0 else "bearish",
                accuracy=accuracy,
            )
            feedbacks.append(feedback)

            # 更新性能追踪
            if op.agent_name not in self.performances:
                self.performances[op.agent_name] = AgentPerformance(agent_name=op.agent_name)
            self.performances[op.agent_name].update(feedback)

        self.feedback_history.extend(feedbacks)
        self._save_history()

        return feedbacks

    def _extract_direction(self, opinion: AgentOpinion) -> str:
        """从观点文本中提取方向判断。"""
        text = opinion.viewpoint
        if any(w in text for w in ["偏强", "走强", "上涨", "看多", "Risk-on"]):
            return "bullish"
        elif any(w in text for w in ["偏弱", "走弱", "下跌", "看空", "Risk-off"]):
            return "bearish"
        return "neutral"

    def get_performance_report(self) -> dict[str, Any]:
        """获取所有 Agent 的性能报告。"""
        report = {}
        for name, perf in self.performances.items():
            report[name] = {
                "total_periods": perf.total_periods,
                "accuracy": f"{perf.accuracy:.1%}",
                "bias": perf.bias_direction,
            }
        return report

    def adjust_weights(self) -> dict[str, float]:
        """根据历史表现调整 Agent 权重。

        Returns:
            {agent_name: weight} 权重字典
        """
        weights = {}
        for name, perf in self.performances.items():
            # 准确率高的 Agent 权重更高
            if perf.total_periods >= 3:
                weights[name] = 0.5 + perf.accuracy  # 0.5 ~ 1.5
            else:
                weights[name] = 1.0  # 数据不足，保持默认

        return weights

    def _save_history(self) -> None:
        """保存反馈历史到文件。"""
        path = self.memory_dir / "feedback_history.json"
        data = []
        for f in self.feedback_history:
            data.append({
                "agent_name": f.agent_name,
                "period": f.period,
                "predicted": f.predicted_direction,
                "actual": f.actual_direction,
                "accuracy": f.accuracy,
                "bias": f.bias,
                "timestamp": datetime.now().isoformat(),
            })
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_history(self) -> None:
        """加载历史反馈。"""
        path = self.memory_dir / "feedback_history.json"
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                for item in data:
                    fb = Feedback(
                        agent_name=item["agent_name"],
                        period=item.get("period", ""),
                        predicted_direction=item.get("predicted", ""),
                        actual_direction=item.get("actual", ""),
                        accuracy=item.get("accuracy", 0.5),
                        bias=item.get("bias", ""),
                    )
                    self.feedback_history.append(fb)
                    if fb.agent_name not in self.performances:
                        self.performances[fb.agent_name] = AgentPerformance(agent_name=fb.agent_name)
                    self.performances[fb.agent_name].update(fb)
            except Exception as e:
                logger.warning("加载反馈历史失败: %s", e)
