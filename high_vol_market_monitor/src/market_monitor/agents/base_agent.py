"""Base agent class for the multi-agent discussion system."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class AgentOpinion:
    """A single agent's opinion in a discussion round."""

    agent_name: str
    agent_role: str
    round_num: int
    viewpoint: str = ""           # 主要观点 (200-500字)
    confidence: float = 0.5       # 置信度 0-1
    key_signals: list[str] = field(default_factory=list)   # 关键信号
    risk_flags: list[str] = field(default_factory=list)    # 风险信号
    agrees_with: list[str] = field(default_factory=list)   # 同意谁的观点
    disagrees_with: list[str] = field(default_factory=list)  # 不同意谁的什么观点
    suggested_actions: list[str] = field(default_factory=list)  # 建议动作

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "agent_role": self.agent_role,
            "round_num": self.round_num,
            "viewpoint": self.viewpoint,
            "confidence": self.confidence,
            "key_signals": self.key_signals,
            "risk_flags": self.risk_flags,
            "agrees_with": self.agrees_with,
            "disagrees_with": self.disagrees_with,
            "suggested_actions": self.suggested_actions,
        }


class BaseAgent(ABC):
    """Base class for all market analysis agents.

    Each agent specializes in analyzing a specific domain of the market.
    They produce independent analysis and can respond to other agents' opinions.
    """

    name: str = "BaseAgent"
    role: str = "市场分析师"
    expertise: str = "通用"

    def __init__(self) -> None:
        self.history: list[AgentOpinion] = []
        self.weights: dict[str, float] = {}  # 可调整的权重参数

    @abstractmethod
    def analyze(self, data: dict[str, Any]) -> AgentOpinion:
        """独立分析，输出观点。

        Args:
            data: 包含市场数据的字典，至少包含:
                - metrics: SnapshotMetrics
                - scores: DailyScores
                - ind_df: indicator DataFrame

        Returns:
            AgentOpinion: 该 Agent 的分析观点
        """

    def respond(
        self, own_opinion: AgentOpinion, others: list[AgentOpinion], data: dict[str, Any]
    ) -> AgentOpinion:
        """看到他人观点后，补充/反驳/修正。

        默认实现：如果没有需要回应的，返回原观点。

        Args:
            own_opinion: 自己上一轮的观点
            others: 其他 Agent 的观点
            data: 市场数据

        Returns:
            更新后的观点
        """
        # 默认不需要回应
        return own_opinion

    def reflect(self, feedback: dict[str, Any]) -> None:
        """反思：根据反馈调整策略。

        Args:
            feedback: 包含准确率、偏差等信息
        """
        pass  # 基类不做调整，子类覆盖

    def _format_opinion(
        self,
        round_num: int,
        viewpoint: str,
        confidence: float = 0.5,
        key_signals: list[str] | None = None,
        risk_flags: list[str] | None = None,
        agrees_with: list[str] | None = None,
        disagrees_with: list[str] | None = None,
        suggested_actions: list[str] | None = None,
    ) -> AgentOpinion:
        """Helper to create an AgentOpinion."""
        opinion = AgentOpinion(
            agent_name=self.name,
            agent_role=self.role,
            round_num=round_num,
            viewpoint=viewpoint,
            confidence=confidence,
            key_signals=key_signals or [],
            risk_flags=risk_flags or [],
            agrees_with=agrees_with or [],
            disagrees_with=disagrees_with or [],
            suggested_actions=suggested_actions or [],
        )
        self.history.append(opinion)
        return opinion
