"""Discussion group manager - orchestrates multi-agent discussions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DiscussionResult:
    """Result of a multi-agent discussion."""

    round_num: int
    all_opinions: list[AgentOpinion] = field(default_factory=list)
    consensus: str = ""
    key_signals: list[str] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)
    disagreements: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "round_num": self.round_num,
            "all_opinions": [op.to_dict() for op in self.all_opinions],
            "consensus": self.consensus,
            "key_signals": self.key_signals,
            "risk_flags": self.risk_flags,
            "disagreements": self.disagreements,
        }


class DiscussionGroup:
    """讨论群组管理器。

    管理多个 Agent 的讨论流程：
    1. 各 Agent 独立分析（Round 0）
    2. 互相回应（Round 1-N）
    3. 汇总共识和分歧
    """

    def __init__(self, agents: list[BaseAgent], max_rounds: int = 3) -> None:
        self.agents = agents
        self.max_rounds = max_rounds
        self.discussion_history: list[DiscussionResult] = []

    def discuss(self, data: dict[str, Any]) -> DiscussionResult:
        """运行一轮完整的讨论。

        Args:
            data: 市场数据字典

        Returns:
            DiscussionResult 包含所有观点和最终共识
        """
        logger.info("开始讨论，%d 个 Agent，最多 %d 轮", len(self.agents), self.max_rounds)

        # Round 0: 各 Agent 独立分析
        # Use dict keyed by agent name to avoid index misalignment on failure
        current_opinions: dict[str, AgentOpinion] = {}
        for agent in self.agents:
            try:
                opinion = agent.analyze(data)
                current_opinions[agent.name] = opinion
                logger.info("[%s] Round 0 完成, 置信度 %.1f", agent.name, opinion.confidence)
            except Exception as e:
                logger.error("[%s] Round 0 分析失败: %s", agent.name, e)

        all_opinions = list(current_opinions.values())

        # Round 1-N: 互相回应
        for round_num in range(1, self.max_rounds + 1):
            logger.info("Round %d 开始", round_num)
            new_opinions: dict[str, AgentOpinion] = {}

            for agent in self.agents:
                own = current_opinions.get(agent.name)
                if own is None:
                    continue

                others = [op for op in current_opinions.values() if op.agent_name != agent.name]
                try:
                    updated = agent.respond(own, others, data)
                    updated.round_num = round_num
                    new_opinions[agent.name] = updated
                    all_opinions.append(updated)
                    logger.info("[%s] Round %d 完成", agent.name, round_num)
                except Exception as e:
                    logger.error("[%s] Round %d 失败: %s", agent.name, round_num, e)
                    new_opinions[agent.name] = own

            current_opinions = new_opinions

        # 汇总结果
        result = self._summarize(all_opinions)
        self.discussion_history.append(result)

        return result

    def _summarize(self, all_opinions: list[AgentOpinion]) -> DiscussionResult:
        """汇总讨论结果。"""
        # 收集所有关键信号和风险
        all_signals = []
        all_risks = []
        all_disagreements = []

        for op in all_opinions:
            all_signals.extend(op.key_signals)
            all_risks.extend(op.risk_flags)
            all_disagreements.extend(op.disagrees_with)

        # 去重
        unique_signals = list(dict.fromkeys(all_signals))
        unique_risks = list(dict.fromkeys(all_risks))
        unique_disagreements = list(dict.fromkeys(all_disagreements))

        # 生成共识
        consensus_parts = []
        for op in all_opinions:
            if op.round_num == 0 and op.confidence > 0.5:
                # 取各 Agent 的核心观点
                first_sentence = op.viewpoint.split("。")[0] + "。" if "。" in op.viewpoint else op.viewpoint
                consensus_parts.append(f"[{op.agent_role}] {first_sentence}")

        consensus = "\n".join(consensus_parts) if consensus_parts else "无明确共识。"

        return DiscussionResult(
            round_num=self.max_rounds,
            all_opinions=all_opinions,
            consensus=consensus,
            key_signals=unique_signals[:20],  # 最多20个
            risk_flags=unique_risks[:10],
            disagreements=unique_disagreements[:10],
        )
