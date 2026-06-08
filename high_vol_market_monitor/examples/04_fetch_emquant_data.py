#!/usr/bin/env python3
"""通过 EmQuant (东方财富 Choice) 拉取项目所需的全部市场数据。

数据覆盖:
    1. 国内期货日线 (13个品种: 贵金属/能源/工业金属/黑色系/农产品)
    2. A股指数日线 (沪深300/中证500/创业板指)
    3. 港股指数日线 (恒生科技 HSTECH / 恒生指数 HSI)
    4. 美股指数日线 (纳斯达克/标普500)
    5. 外汇日线 (美元指数/美元兑离岸人民币)
    6. 利率数据 (美国10年期/中国10年期国债收益率, 通过 edb 宏观指标)
    7. VIX 恐慌指数 (通过 edb 宏观指标)

前置条件:
    1. EmQuant 终端已运行 或 license 已激活
    2. EmQuantAPI Python SDK 已安装
    3. 在下方填写账号密码

Usage:
    # 使用默认账号密码 (脚本内配置)
    python examples/04_fetch_emquant_data.py

    # 指定账号密码
    python examples/04_fetch_emquant_data.py --username YOUR_USER --password YOUR_PASS

    # 指定日期范围
    python examples/04_fetch_emquant_data.py --start 2020-01-01 --end 2025-12-31

    # 仅验证符号映射 (不拉数据)
    python examples/04_fetch_emquant_data.py --verify-only
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# 添加项目 src 目录到路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from market_monitor.data.emquant_provider import EmQuantProvider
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

# ============================================================
#  账号密码配置 — 从环境变量读取
# ============================================================
import os
USERNAME = os.environ.get("EMQUANT_USERNAME", "")
PASSWORD = os.environ.get("EMQUANT_PASSWORD", "")
# ============================================================


# ── 资产分组 (全部已验证可用) ───────────────────────────────────────

# 国内期货主力连续 [OK]
FUTURES_DOMESTIC = [
    "AU",       # 沪金  AU0.SHF
    "AG",       # 沪银  AG0.SHF
    "SC",       # 原油主力  SC0.INE
    "CU",       # 沪铜  CU0.SHF
    "AL",       # 沪铝  AL0.SHF
    "RB",       # 螺纹钢 RB0.SHF
    "HC",       # 热卷  HC0.SHF
    "I",        # 铁矿石 I0.DCE
    "J",        # 焦炭  J0.DCE
    "JM",       # 焦煤  JM0.DCE
    "M",        # 豆粕  M0.DCE
    "Y",        # 豆油  Y0.DCE
    "C",        # 玉米  C0.DCE
    "SR",       # 白糖  SR0.CZC
    "CF",       # 棉花  CF0.CZC
]

# A股指数 [OK]
EQUITY_CHINA = [
    "CSI300",   # 000300.SH
    "CSI500",   # 000905.SH
    "CHINEXT",  # 399006.SZ
]

# 港股指数 (账号无权限，暂不可用)
EQUITY_HK = [
    # "HSTECH",   # 需开通港股权限
    # "HSI",      # 需开通港股权限
]

# 美股指数 [OK]
EQUITY_US = [
    "NASDAQ",   # IXIC.GI
    "SP500",    # SPX.GI
]

# 外汇 [OK]
FX = [
    "DXY",      # USDX.FX
    "USDCNH",   # USDCNH.FX
]

# 波动率 [OK]
VOLATILITY = [
    "VIX",      # VIX.GI
]

# 债券ETF (利率代理) [OK]
BONDS = [
    "BOND_ETF", # 511010.SH 国债ETF
    "BOND_10Y", # 511260.SH 10年国债ETF
]


def main(
    username: str | None = None,
    password: str | None = None,
    start_date: str = "2020-01-01",
    end_date: str = "2025-12-31",
    verify_only: bool = False,
) -> None:
    """主函数: 拉取全部数据并保存。"""

    # ── 初始化 Provider ────────────────────────────────────────────
    user = username or USERNAME
    pwd = password or PASSWORD

    provider = EmQuantProvider(username=user or None, password=pwd or None)

    try:
        provider.login()
        print("\n✓ EmQuant 登录成功!\n")

        # ── 快速诊断: 测试一个最简单的 csd 调用 ─────────────────────
        print("  [诊断] 测试 csd 单品种: AU0.SHF, 2025-05-01 → 2025-05-15")
        from EmQuantAPI import c as _c
        _test = _c.csd("AU0.SHF", "OPEN,HIGH,LOW,CLOSE,VOLUME,AMOUNT,OI",
                       "2025-05-01", "2025-05-15",
                       "RowIndex=1,period=1,adjustflag=1,Ispandas=0")
        if isinstance(_test, _c.EmQuantData):
            print(f"  [诊断] ErrorCode: {_test.ErrorCode}")
            print(f"  [诊断] ErrorMsg:  {_test.ErrorMsg}")
            print(f"  [诊断] Codes:     {list(_test.Codes)}")
            print(f"  [诊断] Indicators:{list(_test.Indicators)}")
            print(f"  [诊断] Dates数量: {len(_test.Dates)}")
            _data_dict = dict(_test.Data) if _test.Data else {}
            print(f"  [诊断] Data keys: {list(_data_dict.keys()) if _data_dict else 'EMPTY'}")
            if _test.Codes and _data_dict:
                for _code in _test.Codes:
                    if _code in _data_dict:
                        _d = _data_dict[_code]
                        print(f"  [诊断] '{_code}': {_d[0][:3] if _d and _d[0] else 'NO DATA'} (CLOSE前3)")
        else:
            print(f"  [诊断] 返回异常类型: {type(_test)}")
        print()

        # ── 验证符号映射 ───────────────────────────────────────────
        if verify_only:
            print("\n" + "=" * 60)
            print("  符号映射验证")
            print("=" * 60)
            all_symbols = FUTURES_DOMESTIC + EQUITY_CHINA + EQUITY_HK + EQUITY_US + FX + VOLATILITY + BONDS
            results = provider.verify_symbols(all_symbols)

            print(f"\n{'符号':<14} {'EmQuant代码':<22} {'状态':<6} {'错误'}")
            print("-" * 70)
            for sym, info in results.items():
                status = "✓" if info["valid"] else "✗"
                err = info["error"] or ""
                print(f"{sym:<14} {info['emquant_code'] or 'N/A':<22} {status:<6} {err}")

            valid = sum(1 for v in results.values() if v["valid"])
            print(f"\n总计: {valid}/{len(results)} 个符号可用")
            return

        # ── 组装资产列表 (全部已验证) ──────────────────────────────
        assets = FUTURES_DOMESTIC + EQUITY_CHINA + EQUITY_HK + EQUITY_US + FX + VOLATILITY + BONDS

        # ── 拉取数据 ──────────────────────────────────────────────
        print(f"\n{'=' * 60}")
        print(f"  开始拉取 EmQuant 数据")
        print(f"{'=' * 60}")
        print(f"  日期范围:  {start_date} → {end_date}")
        print(f"  资产数量:  {len(assets)}")
        print(f"  资产列表:  {', '.join(assets)}")
        print(f"{'=' * 60}\n")

        t0 = time.time()
        df = provider.get_daily_bars(assets, start_date, end_date)
        elapsed = time.time() - t0

        if df.empty:
            logger.error("未返回任何数据。请检查:")
            logger.error("  1. EmQuant 终端是否运行中")
            logger.error("  2. 账号密码是否正确")
            logger.error("  3. 符号映射是否正确 (运行 --verify-only 检查)")
            return

        # ── 数据统计 ──────────────────────────────────────────────
        print(f"\n{'=' * 60}")
        print(f"  数据拉取完成")
        print(f"{'=' * 60}")
        print(f"  耗时:        {elapsed:.1f} 秒")
        print(f"  总行数:      {len(df):,}")
        print(f"  资产数量:    {df['asset'].nunique()}")
        print(f"  日期范围:    {df['date'].min().date()} → {df['date'].max().date()}")

        # 按资产类别统计
        print(f"\n  按资产类别:")
        for ac, group in df.groupby("asset_class"):
            print(f"    {ac:<20} {group['asset'].nunique()} 资产, {len(group):,} 行")

        # 按具体资产统计
        print(f"\n  按资产明细:")
        for asset, group in df.groupby("asset"):
            date_range = f"{group['date'].min().date()} → {group['date'].max().date()}"
            print(f"    {asset:<14} {len(group):>6,} 行  {date_range}")

        # ── 保存到 Parquet ─────────────────────────────────────────
        output_path = Path("data/raw/emquant_market_data.parquet")
        provider.save_to_parquet(df, output_path)
        print(f"\n  输出文件:    {output_path}")

        # ── 检查缺失资产 ──────────────────────────────────────────
        fetched_assets = set(df["asset"].unique())
        missing = [a for a in assets if a not in fetched_assets]
        if missing:
            print(f"\n  ⚠ 以下资产未获取到数据:")
            for m in missing:
                print(f"    - {m}")

        # ── 生成 Markdown 报告 ─────────────────────────────────────
        print(f"\n{'=' * 60}")
        print(f"  生成每日报告 (Markdown + HTML)")
        print(f"{'=' * 60}")
        try:
            md_path = generate_daily_report(df)
            print(f"  Markdown:    {md_path}")
        except Exception as e:
            logger.warning("Markdown 报告生成失败: %s", e)

        # ── 生成 HTML 日报 ─────────────────────────────────────────
        try:
            html_path = generate_daily_html_report(df)
            print(f"  HTML 日报:   {html_path}")
        except Exception as e:
            logger.warning("HTML 日报生成失败: %s", e)

        # ── 生成 HTML 周报 ─────────────────────────────────────────
        try:
            week_html_path = generate_weekly_html_report(df)
            print(f"  HTML 周报:   {week_html_path}")
        except Exception as e:
            logger.warning("HTML 周报生成失败: %s", e)

        # ── Agent 讨论 ─────────────────────────────────────────────
        print(f"\n{'=' * 60}")
        print(f"  Agent 多轮讨论")
        print(f"{'=' * 60}")
        try:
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

            print(f"\n  --- 共识摘要 ---")
            for line in result.consensus.split("\n")[:6]:
                print(f"  {line}")

        except Exception as e:
            logger.warning("Agent 讨论失败: %s", e)
            import traceback
            traceback.print_exc()

        print(f"\n{'=' * 60}")
        print(f"  全部完成!")
        print(f"{'=' * 60}")

    finally:
        provider.logout()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="通过 EmQuant 拉取项目所需的全部市场数据",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 拉取全部数据
  python examples/04_fetch_emquant_data.py

  # 验证符号映射
  python examples/04_fetch_emquant_data.py --verify-only

  # 自定义日期范围
  python examples/04_fetch_emquant_data.py --start 2023-01-01 --end 2024-12-31
        """,
    )
    parser.add_argument("--username", type=str, default=None, help="EmQuant 用户名")
    parser.add_argument("--password", type=str, default=None, help="EmQuant 密码")
    parser.add_argument("--start", type=str, default="2020-01-01", help="开始日期 (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, default="2025-12-31", help="结束日期 (YYYY-MM-DD)")
    parser.add_argument("--verify-only", action="store_true", help="仅验证符号映射，不拉数据")
    args = parser.parse_args()

    main(args.username, args.password, args.start, args.end, args.verify_only)
