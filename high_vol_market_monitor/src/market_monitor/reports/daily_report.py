"""Daily market report generator.

Orchestrates the full pipeline:
    data → indicators → scores → markdown report
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from market_monitor.analysis.market_snapshot import (
    DailyScores,
    SnapshotMetrics,
    compute_daily_scores_from_metrics,
    extract_snapshot,
)
from market_monitor.analysis.anomaly_scanner import AnomalyItem, scan_anomalies
from market_monitor.indicators.registry import compute_universe_indicators
from market_monitor.reports.markdown_report import (
    asset_return_table,
    multi_timeframe_return_table,
    score_table,
    section,
)
from market_monitor.scoring.score_history import ScoreHistory
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


# ── Narrative generation (rule-based) ────────────────────────────────

def _generate_narrative(
    scores: DailyScores,
    metrics: SnapshotMetrics,
    trend_summary: str | None = None,
) -> str:
    """Generate a 3-5 sentence market narrative from scores and metrics.

    Multi-layer structure:
        Layer 1 — raw metric qualitative assessment (score-independent)
        Layer 2 — largest single moves / anomalies
        Layer 3 — cross-asset contradictions
        Layer 4 — score-based summary
        Layer 5 — trend context
    """
    parts: list[str] = []

    # === Layer 1: Raw metric qualitative assessment (score-independent) ===
    if metrics.vix_level > 80:
        parts.append(f"VIX报{metrics.vix_level:.0f}，处于历史极端恐慌区域。")
    elif metrics.vix_level > 50:
        parts.append(f"VIX报{metrics.vix_level:.0f}，恐慌情绪显著升温。")
    elif metrics.vix_level > 30:
        parts.append(f"VIX报{metrics.vix_level:.1f}，市场不确定性上升。")

    # === Layer 2: Largest single moves ===
    # A-share size spread
    size_spread = abs(metrics.csi300_ret_20d - metrics.csi500_ret_20d)
    if size_spread > 0.05:
        parts.append(
            f"A股大小盘显著分化：沪深300({metrics.csi300_ret_20d:+.1%}) vs "
            f"中证500({metrics.csi500_ret_20d:+.1%})，资金在风格间剧烈轮动。"
        )

    # Gold
    if abs(metrics.gold_ret_20d) > 0.02:
        gold_dir = "上涨" if metrics.gold_ret_20d > 0 else "下跌"
        parts.append(f"黄金近20日{gold_dir}{abs(metrics.gold_ret_20d):.1%}。")

    # Commodity breadth extremes
    if metrics.commodity_breadth_val < 0.3:
        parts.append(f"商品广度仅{metrics.commodity_breadth_val:.0%}，板块极度分化。")
    elif metrics.commodity_breadth_val > 0.7:
        parts.append(f"商品广度{metrics.commodity_breadth_val:.0%}，呈普涨格局。")

    # === Layer 3: Cross-asset contradictions ===
    # China-US equity divergence
    if metrics.csi300_ret_20d < -0.05 and metrics.sp500_ret_20d > 0.03:
        parts.append("中美股市显著背离：A股承压而美股走强，反映不同的宏观预期。")
    elif metrics.csi300_ret_20d > 0.05 and metrics.sp500_ret_20d < -0.03:
        parts.append("中美股市显著背离：A股走强而美股承压，反映不同的宏观预期。")

    # VIX high but equity still up
    if metrics.vix_level > 30 and metrics.equity_ret_20d_avg > 0:
        parts.append("VIX高企但股市仍涨，市场定价不确定性与乐观情绪并存。")

    # === Layer 4: Score-based summary ===
    ra = scores.risk_appetite
    cc = scores.commodity_cycle
    es = scores.equity_sentiment
    vs = scores.volatility_stress

    if all(s == 0 for s in [ra, cc, es, vs]):
        # All scores neutral — raw metric signals already captured above
        if not parts:
            parts.append("今日市场信号混合，无明显单一主线。")
        else:
            parts.insert(0, "综合评分虽呈中性，但市场并非平静：")
    else:
        # At least one score is non-zero — use score-based logic
        # Overall tone
        avg_score = (ra + es) / 2
        if avg_score > 0.5:
            parts.append("今日市场整体偏暖，风险偏好有所改善。")
        elif avg_score < -0.5:
            parts.append("今日市场情绪偏冷，避险情绪升温。")

        # Commodity
        if cc >= 1:
            parts.append(f"商品板块走强（评分{cc:+d}），多板块共振上行。")
        elif cc <= -1:
            parts.append(f"商品板块承压（评分{cc:+d}），多数品种回落。")

        # Volatility
        if vs >= 1:
            parts.append(f"波动率压力上升（评分{vs:+d}），市场不确定性增加。")
        elif vs <= -1:
            parts.append("波动率维持低位，市场运行平稳。")

    # === Layer 5: Trend context ===
    if trend_summary:
        regime_switches = [
            line for line in trend_summary.split("\n")
            if "切换" in line
        ]
        trend_changes = [
            line for line in trend_summary.split("\n")
            if "趋势上行" in line or "趋势下行" in line
        ]
        for line in regime_switches[:1]:
            parts.append(line.lstrip("- ") + "。")
        for line in trend_changes[:1]:
            parts.append(line.lstrip("- ") + "。")

    return "".join(parts)


def _commodity_section(metrics: SnapshotMetrics) -> str:
    """Generate commodity market analysis section with 1D/5D/20D table."""
    def _fmt(v: float) -> str:
        return f"{v:+.2%}" if not pd.isna(v) else "N/A"

    rows = [
        ("黄金", metrics.gold_ret_1d, metrics.gold_ret_5d, metrics.gold_ret_20d),
        ("原油", metrics.oil_ret_1d, metrics.oil_ret_5d, metrics.oil_ret_20d),
        ("铜", metrics.copper_ret_1d, metrics.copper_ret_5d, metrics.copper_ret_20d),
        ("黑色系均值", metrics.black_ret_1d, metrics.black_ret_5d, metrics.black_ret_20d),
        ("农产品均值", metrics.agriculture_ret_1d, metrics.agriculture_ret_5d, metrics.agriculture_ret_20d),
    ]

    lines = [
        "| 品种 | 日涨跌 | 5日涨跌 | 20日涨跌 |",
        "|---|---:|---:|---:|",
    ]
    for name, v1, v5, v20 in rows:
        lines.append(f"| {name} | {_fmt(v1)} | {_fmt(v5)} | {_fmt(v20)} |")

    lines.append(f"\n商品广度: {metrics.commodity_breadth_val:.0%} 品种20日收益为正")

    return "\n".join(lines)


def _equity_section(metrics: SnapshotMetrics) -> str:
    """Generate equity sentiment analysis section with 1D/5D/20D table."""
    def _fmt(v: float) -> str:
        return f"{v:+.2%}" if not pd.isna(v) else "N/A"

    rows = [
        ("沪深300", metrics.csi300_ret_1d, metrics.csi300_ret_5d, metrics.csi300_ret_20d),
        ("中证500", metrics.csi500_ret_1d, metrics.csi500_ret_5d, metrics.csi500_ret_20d),
        ("创业板", metrics.chinext_ret_1d, metrics.chinext_ret_5d, metrics.chinext_ret_20d),
        ("恒生科技", metrics.hstech_ret_1d, metrics.hstech_ret_5d, metrics.hstech_ret_20d),
        ("纳斯达克", metrics.nasdaq_ret_1d, metrics.nasdaq_ret_5d, metrics.nasdaq_ret_20d),
        ("标普500", metrics.sp500_ret_1d, metrics.sp500_ret_5d, metrics.sp500_ret_20d),
    ]

    lines = [
        "| 指数 | 日涨跌 | 5日涨跌 | 20日涨跌 |",
        "|---|---:|---:|---:|",
    ]
    for name, v1, v5, v20 in rows:
        lines.append(f"| {name} | {_fmt(v1)} | {_fmt(v5)} | {_fmt(v20)} |")

    return "\n".join(lines)


def _volatility_section(metrics: SnapshotMetrics) -> str:
    """Generate volatility analysis section."""
    lines: list[str] = [
        f"- **VIX**: 当前 {metrics.vix_level:.1f}，5日绝对变化 {metrics.vix_change_5d:+.1f}",
        f"- **中国期权IV**: 当前 {metrics.china_iv:.1f}，5日变化 {metrics.china_iv_change_5d:+.1f}",
        f"- **商品期权IV**: 当前 {metrics.commodity_iv:.1f}，5日变化 {metrics.commodity_iv_change_5d:+.1f}",
        f"- **股指已实现波动率分位**: {metrics.equity_rv_pct:.0%}",
        f"- **商品已实现波动率分位**: {metrics.commodity_rv_pct:.0%}",
    ]
    return "\n".join(lines)


def _cross_asset_section(scores: DailyScores, metrics: SnapshotMetrics | None = None) -> str:
    """Generate cross-asset consistency assessment.

    Checks both score-based signals and raw metric divergence to avoid
    producing "mixed signals" when raw data clearly shows tension.
    """
    ra = scores.risk_appetite
    cc = scores.commodity_cycle
    es = scores.equity_sentiment
    vs = scores.volatility_stress

    # ── Score-based consistency check ──
    signals = [ra, es]
    if all(s >= 1 for s in signals) and vs <= 0:
        base = "当前市场呈现 **Consistent Risk-on** 格局：股市走强、波动率回落。"
    elif all(s <= -1 for s in signals) and vs >= 1:
        base = "当前市场呈现 **Consistent Risk-off** 格局：股市承压、波动率上升、避险情绪主导。"
    elif ra >= 1 and cc >= 1:
        base = "风险偏好与商品共振走强，可能反映流动性宽松或通胀预期升温。"
    elif ra <= -1 and cc <= -1:
        base = "风险偏好与商品同步走弱，需关注衰退担忧。"
    elif abs(ra - es) >= 2:
        base = "股市与整体风险偏好信号不一致，市场结构分化。"
    else:
        base = ""  # Will be filled by raw-metric checks below

    # ── Raw metric divergence checks (always run when metrics available) ──
    extras: list[str] = []
    if metrics is not None:
        # A-share size spread
        size_spread = abs(metrics.csi300_ret_20d - metrics.csi500_ret_20d)
        if size_spread > 0.05:
            extras.append(
                f"A股大小盘分化显著（{size_spread:.1%}），"
                f"沪深300({metrics.csi300_ret_20d:+.1%}) vs "
                f"中证500({metrics.csi500_ret_20d:+.1%})，资金在风格间轮动。"
            )

        # China-US equity divergence
        if (metrics.csi300_ret_20d < -0.03 and metrics.sp500_ret_20d > 0.02) or \
           (metrics.csi300_ret_20d > 0.03 and metrics.sp500_ret_20d < -0.02):
            extras.append("中美股市走势背离，反映不同的宏观预期。")

        # Equity-commodity correlation
        if hasattr(metrics, 'equity_commodity_corr') and abs(metrics.equity_commodity_corr) < 0.2:
            extras.append(f"股商相关性偏低（{metrics.equity_commodity_corr:.2f}），资产间定价逻辑分歧。")

        # VIX vs equity direction contradiction
        if metrics.vix_level > 30 and metrics.equity_ret_20d_avg > 0:
            extras.append("VIX高企但股市仍涨，市场定价不确定性与乐观情绪并存。")

    # ── Assemble output ──
    if not base and not extras:
        base = "跨资产信号混合，暂无明确一致主线。"
    elif not base and extras:
        base = "跨资产结构存在分化："

    if extras:
        return base + "\n" + "\n".join(f"- {e}" for e in extras)
    return base


def _watchlist(metrics: SnapshotMetrics) -> str:
    """Generate next-day watchlist — pure objective variable monitoring.

    Thresholds are deliberately low to capture more signals and avoid
    producing a bland "no notable variables" output.
    """
    items: list[str] = []

    # ── Change-based triggers (lowered thresholds) ──
    if abs(metrics.vix_change_5d) > 3.0:
        items.append("VIX近期绝对波动较大，关注波动率扩散程度")
    if abs(metrics.gold_ret_20d) > 0.03:
        items.append(f"黄金近20日趋势变化({metrics.gold_ret_20d:+.1%})")
    if abs(metrics.oil_ret_20d) > 0.05:
        items.append(f"原油供需面变化({metrics.oil_ret_20d:+.1%})")
    if abs(metrics.equity_ret_20d_avg) > 0.03:
        d = "上涨" if metrics.equity_ret_20d_avg > 0 else "下跌"
        items.append(f"股市动量{d}({abs(metrics.equity_ret_20d_avg):.1%})，关注趋势延续性")
    if metrics.commodity_breadth_val < 0.3:
        items.append("商品广度处于低位，板块分化程度")

    # A-share size spread
    size_spread = abs(metrics.csi300_ret_20d - metrics.csi500_ret_20d)
    if size_spread > 0.05:
        items.append(f"A股大小盘分化({size_spread:.1%})，关注风格轮动持续性")

    # ── Level-based triggers ──
    if metrics.vix_level > 20.0:
        items.append(f"VIX绝对水平({metrics.vix_level:.1f})，关注回落或进一步飙升")
    if metrics.equity_rv_pct > 0.8 or metrics.equity_rv_pct < 0.2:
        items.append(f"股指已实现波动率处于{metrics.equity_rv_pct:.0%}分位，关注均值回归")
    if metrics.commodity_rv_pct > 0.8 or metrics.commodity_rv_pct < 0.2:
        items.append(f"商品已实现波动率处于{metrics.commodity_rv_pct:.0%}分位")
    if abs(metrics.equity_ret_20d_avg) > 0.08:
        d = "上涨" if metrics.equity_ret_20d_avg > 0 else "下跌"
        items.append(f"全球股市近20日{d}{abs(metrics.equity_ret_20d_avg):.1%}，动量信号强烈")

    if not items:
        items.append("暂无特别突出的关注变量")

    return "\n".join(f"- {it}" for it in items)


def _anomaly_section(items: list[AnomalyItem]) -> str:
    """Format anomaly items for the report.

    Uses emoji markers:
        - alert severity: warning emoji
        - new_high: chart up emoji
        - new_low: chart down emoji
        - others: warning emoji
    """
    if not items:
        return "今日无显著异动。"

    lines: list[str] = []
    for item in items:
        if item.anomaly_type == "new_high":
            icon = "📈"
        elif item.anomaly_type == "new_low":
            icon = "📉"
        elif item.severity == "alert":
            icon = "🚨"
        else:
            icon = "⚠️"
        lines.append(f"{icon} **{item.asset_name}** {item.description}")

    return "\n".join(lines)


# ── Main report generator ────────────────────────────────────────────

def generate_daily_report(
    df: pd.DataFrame,
    ref_date: str | pd.Timestamp | None = None,
    output_dir: str | Path = "data/reports",
    score_history: ScoreHistory | None = None,
    history_save_path: str | Path = "data/indicators/score_history.parquet",
) -> Path:
    """Generate a full daily market report.

    Pipeline:
        1. Compute all indicators on *df*.
        2. Extract snapshot for *ref_date*.
        3. Run all scoring modules.
        4. If *score_history* is provided, append today's scores,
           generate trend analysis, and include the trend section.
        5. Assemble markdown report.
        6. Write to disk.

    Args:
        df: Canonical daily-bars DataFrame (raw, without indicators).
        ref_date: Report date. If *None*, uses last date in *df*.
        output_dir: Directory to write the report file.
        score_history: Optional ``ScoreHistory`` instance. When provided,
            today's scores are appended, trend analysis is generated,
            and a "评分趋势" section is added to the report.
        history_save_path: Path to persist the score history parquet file.
            Only used when *score_history* is provided.

    Returns:
        Path to the generated report.
    """
    logger.info("Computing indicators for daily report...")
    ind_df = compute_universe_indicators(df)

    logger.info("Extracting snapshot and computing scores...")
    metrics, date_str = extract_snapshot(ind_df, ref_date)
    scores = compute_daily_scores_from_metrics(metrics, date_str)

    # ── Score history integration ────────────────────────────────────
    trend_summary: str | None = None
    trend_section: str = ""

    if score_history is not None:
        # Append today's scores (idempotent)
        score_history.append(scores)
        logger.info("Scores appended to history (%d total rows)", score_history.length)

        # Generate trend analysis
        trend_summary = score_history.get_trend_summary(scores)
        trend_section = score_history.format_trend_section(n=5)

        # Persist to disk
        score_history.save(history_save_path)
        logger.info("Score history saved to %s", history_save_path)

    # Build scoring table
    scoring_dict = {
        "Risk Appetite": (scores.risk_appetite, scores.risk_appetite_label),
        "Commodity Cycle": (scores.commodity_cycle, scores.commodity_cycle_label),
        "Equity Sentiment": (scores.equity_sentiment, scores.equity_sentiment_label),
        "Volatility Stress": (scores.volatility_stress, scores.volatility_stress_label),
    }

    # ── Anomaly scan ──────────────────────────────────────────────────
    logger.info("Scanning anomalies...")
    anomaly_items = scan_anomalies(ind_df, ref_date=date_str)
    anomaly_sec = _anomaly_section(anomaly_items)

    # ── Assemble report ──────────────────────────────────────────────
    report_parts = [
        f"# Daily High-Vol Asset Market Monitor\n\n**日期:** {date_str}\n",
        section("1. 今日市场主线", _generate_narrative(scores, metrics, trend_summary)),
        section("2. 核心评分表", score_table(scoring_dict)),
        section("3. 异动预警", anomaly_sec),
        section("4. 商品市场", _commodity_section(metrics)),
        section("5. 股市风险偏好", _equity_section(metrics)),
        section("6. 波动率与期权状态", _volatility_section(metrics)),
        section("7. 高波动资产异动榜", multi_timeframe_return_table(ind_df, date_str)),
        section("8. 跨资产一致性判断", _cross_asset_section(scores, metrics)),
        section("9. 明日关注变量", _watchlist(metrics)),
    ]

    # Conditionally add the trend section
    if trend_section:
        report_parts.append(section("10. 评分趋势", trend_section))

    report_parts.append(
        "\n---\n\n*本报告由 High-Vol Asset Market Monitor 自动生成，仅供参考，不构成投资建议。*\n"
    )

    report_text = "\n".join(report_parts)

    # Write to file
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"daily_market_report_{date_str.replace('-', '')}.md"
    out_path.write_text(report_text, encoding="utf-8")

    logger.info("Daily report written to %s", out_path)
    return out_path
