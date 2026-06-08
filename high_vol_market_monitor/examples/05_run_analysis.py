"""加载已有数据，生成 HTML 报告 + Agent 讨论。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
from market_monitor.reports.daily_report import generate_daily_report
from market_monitor.reports.html_report import generate_daily_html_report, generate_weekly_html_report
from market_monitor.indicators.registry import compute_universe_indicators
from market_monitor.analysis.market_snapshot import extract_snapshot, compute_daily_scores_from_metrics
from market_monitor.agents import (
    CommodityAgent, EquityAgent, MacroAgent,
    CrossAssetAgent, RiskAgent, CriticAgent, DiscussionGroup,
)
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    # ── 加载数据 ─────────────────────────────────────────────────
    data_path = Path("data/raw/emquant_market_data.parquet")
    if not data_path.exists():
        print(f"数据文件不存在: {data_path}")
        print("请先运行: python examples/04_fetch_emquant_data.py")
        return

    df = pd.read_parquet(data_path)
    print(f"加载数据: {len(df):,} 行, {df['asset'].nunique()} 资产")
    print(f"日期范围: {df['date'].min().date()} → {df['date'].max().date()}\n")

    # ── 生成 Markdown 报告 ───────────────────────────────────────
    print("=" * 60)
    print("  生成报告")
    print("=" * 60)
    md_path = generate_daily_report(df)
    print(f"  Markdown:  {md_path}")

    # ── 生成 HTML 日报 ───────────────────────────────────────────
    html_path = generate_daily_html_report(df)
    print(f"  HTML 日报: {html_path}")

    # ── 生成 HTML 周报 ───────────────────────────────────────────
    week_path = generate_weekly_html_report(df)
    print(f"  HTML 周报: {week_path}")

    # ── Agent 讨论 ───────────────────────────────────────────────
    print(f"\n{'=' * 60}")
    print("  Agent 多轮讨论")
    print("=" * 60)

    ind_df = compute_universe_indicators(df)
    metrics, date_str = extract_snapshot(ind_df)
    scores = compute_daily_scores_from_metrics(metrics, date_str)

    discussion_data = {
        "metrics": metrics,
        "scores": scores,
        "ind_df": ind_df,
    }

    agents = [
        CommodityAgent(),
        EquityAgent(),
        MacroAgent(),
        CrossAssetAgent(),
        RiskAgent(),
        CriticAgent(),
    ]
    group = DiscussionGroup(agents, max_rounds=2)
    result = group.discuss(discussion_data)

    print(f"\n  共 {len(result.all_opinions)} 条观点")
    print(f"  关键信号: {', '.join(result.key_signals[:8])}")
    if result.risk_flags:
        print(f"  风险预警: {', '.join(result.risk_flags[:5])}")
    if result.disagreements:
        print(f"  分歧点:   {', '.join(result.disagreements[:3])}")

    print(f"\n  --- 各 Agent 观点 ---")
    seen = set()
    for op in result.all_opinions:
        if op.round_num == 0 and op.agent_name not in seen:
            seen.add(op.agent_name)
            print(f"\n  [{op.agent_role}] 置信度 {op.confidence:.0%}")
            print(f"  {op.viewpoint[:200]}")

    print(f"\n{'=' * 60}")
    print("  完成! 用浏览器打开 HTML 文件查看报告")
    print("=" * 60)


if __name__ == "__main__":
    main()
