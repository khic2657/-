"""Multi-agent discussion system for market analysis."""

from market_monitor.agents.base_agent import BaseAgent, AgentOpinion
from market_monitor.agents.commodity_agent import CommodityAgent
from market_monitor.agents.equity_agent import EquityAgent
from market_monitor.agents.macro_agent import MacroAgent
from market_monitor.agents.cross_asset_agent import CrossAssetAgent
from market_monitor.agents.risk_agent import RiskAgent
from market_monitor.agents.critic_agent import CriticAgent
from market_monitor.agents.discussion_group import DiscussionGroup

__all__ = [
    "BaseAgent",
    "AgentOpinion",
    "CommodityAgent",
    "EquityAgent",
    "MacroAgent",
    "CrossAssetAgent",
    "RiskAgent",
    "CriticAgent",
    "DiscussionGroup",
]
