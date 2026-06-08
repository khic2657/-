"""HTML report generator for daily and weekly market reports.

Uses Jinja2 templates to produce styled HTML reports with:
- Color-coded score cards
- Sortable tables with heat-mapped returns
- Responsive layout
- Dark financial theme
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
from jinja2 import Environment, FileSystemLoader

from market_monitor.analysis.market_snapshot import DailyScores, SnapshotMetrics
from market_monitor.reports.daily_report import (
    _commodity_section,
    _cross_asset_section,
    _equity_section,
    _generate_narrative,
    _volatility_section,
    _watchlist,
)
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)

# ── Template directory ────────────────────────────────────────────────
_TEMPLATE_DIR = Path(__file__).parent / "templates"

# ── Sector classification for heatmap ────────────────────────────────
_SECTOR_MAP: dict[str, str] = {
    # 贵金属
    "AU": "贵金属", "AG": "贵金属", "GOLD": "贵金属", "SILVER": "贵金属",
    # 能源
    "SC": "能源", "WTI": "能源", "BRENT": "能源",
    # 工业金属
    "CU": "工业金属", "AL": "工业金属", "ZN": "工业金属", "NI": "工业金属",
    # 黑色系
    "RB": "黑色系", "HC": "黑色系", "I": "黑色系", "J": "黑色系", "JM": "黑色系",
    # 农产品
    "M": "农产品", "Y": "农产品", "C": "农产品", "SR": "农产品", "CF": "农产品",
    # A股指数
    "CSI300": "A股指数", "CSI500": "A股指数", "CHINEXT": "A股指数",
    # 港股指数
    "HSTECH": "港股指数", "HSI": "港股指数",
    # 美股指数
    "NASDAQ": "美股指数", "SP500": "美股指数",
    # 波动率
    "VIX": "波动率", "CHINA_OPTION_IV": "波动率", "COMMODITY_OPTION_IV": "波动率",
    # 外汇
    "DXY": "外汇", "USDCNH": "外汇",
    # 利率
    "US10Y": "利率", "CN10Y": "利率", "BOND_ETF": "利率", "BOND_10Y": "利率",
}

# Sector display order
_SECTOR_ORDER: list[str] = [
    "贵金属", "能源", "工业金属", "黑色系", "农产品",
    "A股指数", "港股指数", "美股指数", "波动率", "外汇", "利率",
]


def _score_color(score: int) -> str:
    """Return CSS color class for a score value."""
    if score >= 1:
        return "positive"
    elif score <= -1:
        return "negative"
    return "neutral"


def _ret_color(val: float) -> str:
    """Return CSS color class for a return value."""
    if pd.isna(val):
        return ""
    if val > 0.02:
        return "strong-positive"
    elif val > 0:
        return "positive"
    elif val < -0.02:
        return "strong-negative"
    elif val < 0:
        return "negative"
    return "neutral"


def _pct(val: float, decimals: int = 2) -> str:
    """Format a float as percentage string."""
    if pd.isna(val):
        return "N/A"
    return f"{val:+.{decimals}%}"


def _val(val: float, decimals: int = 2) -> str:
    """Format a float with commas."""
    if pd.isna(val):
        return "N/A"
    return f"{val:,.{decimals}f}"


def generate_daily_html_report(
    df: pd.DataFrame,
    ref_date: str | pd.Timestamp | None = None,
    output_dir: str | Path = "data/reports",
    score_history: Any | None = None,
) -> Path:
    """Generate a full daily HTML market report.

    Args:
        df: Canonical daily-bars DataFrame (raw, without indicators).
        ref_date: Report date. If None, uses last date in df.
        output_dir: Directory to write the report file.
        score_history: Optional ``ScoreHistory`` instance for trend data.

    Returns:
        Path to the generated HTML report.
    """
    from market_monitor.indicators.registry import compute_universe_indicators
    from market_monitor.analysis.market_snapshot import (
        extract_snapshot,
        compute_daily_scores_from_metrics,
    )
    from market_monitor.analysis.anomaly_scanner import scan_anomalies

    logger.info("Computing indicators for HTML report...")
    ind_df = compute_universe_indicators(df)

    logger.info("Extracting snapshot and computing scores...")
    metrics, date_str = extract_snapshot(ind_df, ref_date)
    scores = compute_daily_scores_from_metrics(metrics, date_str)

    # Build asset return table data
    asset_returns = _build_asset_returns(ind_df, date_str)

    # Build heatmap data grouped by sector
    heatmap_data = _build_heatmap_data(asset_returns)

    # Build sector summary
    sector_summary = _build_sector_summary(asset_returns)

    # Scan anomalies
    logger.info("Scanning anomalies for HTML report...")
    anomalies = scan_anomalies(ind_df, ref_date=date_str)

    # Build structured watchlist
    watchlist_items = _build_watchlist_items(metrics)

    # Build trend data (if score history available)
    trend_data = _build_trend_data(scores, score_history)

    # Build trend summary (dimension-based view)
    trend_summary = _build_trend_summary(scores, score_history)

    # Prepare template context
    context = {
        "date_str": date_str,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "scores": {
            "risk_appetite": {
                "value": scores.risk_appetite,
                "label": scores.risk_appetite_label,
                "color": _score_color(scores.risk_appetite),
            },
            "commodity_cycle": {
                "value": scores.commodity_cycle,
                "label": scores.commodity_cycle_label,
                "color": _score_color(scores.commodity_cycle),
            },
            "equity_sentiment": {
                "value": scores.equity_sentiment,
                "label": scores.equity_sentiment_label,
                "color": _score_color(scores.equity_sentiment),
            },
            "volatility_stress": {
                "value": scores.volatility_stress,
                "label": scores.volatility_stress_label,
                "color": _score_color(scores.volatility_stress),
            },
        },
        "narrative": _generate_narrative(scores, metrics),
        "commodity": _commodity_data(metrics),
        "equity": _equity_data(metrics),
        "volatility": _volatility_data(metrics),
        "asset_returns": asset_returns,
        "heatmap_data": heatmap_data,
        "sector_summary": sector_summary,
        "anomalies": anomalies,
        "cross_asset": _cross_asset_section(scores),
        "watchlist_items": watchlist_items,
        "trend_data": trend_data,
        "trend_summary": trend_summary,
        "dxy_ret": metrics.dxy_ret_20d,
        "dxy_ret_str": _pct(metrics.dxy_ret_20d),
        "dxy_ret_1d": metrics.dxy_ret_1d,
        "dxy_ret_1d_str": _pct(metrics.dxy_ret_1d),
        "dxy_ret_5d": metrics.dxy_ret_5d,
        "dxy_ret_5d_str": _pct(metrics.dxy_ret_5d),
        "score_history": score_history,
    }

    # Render HTML
    import math as _math
    env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))
    env.filters["cos"] = _math.cos
    env.filters["sin"] = _math.sin
    template = env.get_template("daily.html")
    html = template.render(**context)

    # Write file
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"daily_report_{date_str.replace('-', '')}.html"
    out_path.write_text(html, encoding="utf-8")

    logger.info("HTML daily report written to %s", out_path)
    return out_path


def generate_weekly_html_report(
    df: pd.DataFrame,
    week_end: str | pd.Timestamp | None = None,
    output_dir: str | Path = "data/reports",
) -> Path:
    """Generate a weekly HTML report with aggregated weekly metrics.

    Computes:
        - Weekly returns per asset (week close vs prev week close)
        - Weekly high/low/range per asset
        - Weekly average volume and volume change
        - Weekly realized volatility per asset
        - Daily score trends across the week
        - Sector-level weekly summary
    """
    from market_monitor.indicators.registry import compute_universe_indicators
    from market_monitor.analysis.market_snapshot import (
        extract_snapshot,
        compute_daily_scores_from_metrics,
    )

    ind_df = compute_universe_indicators(df)

    if week_end is None:
        week_end = ind_df["date"].max()
    week_end = pd.Timestamp(week_end)
    week_start = week_end - timedelta(days=6)
    prev_week_start = week_start - timedelta(days=7)
    prev_week_end = week_start - timedelta(days=1)

    # ── Daily scores for the week ─────────────────────────────────
    daily_scores = []
    for d in pd.date_range(week_start, week_end):
        d_normalized = pd.Timestamp(d).normalize()
        if d_normalized not in ind_df["date"].values:
            continue
        try:
            metrics, ds = extract_snapshot(ind_df, d_normalized)
            scores = compute_daily_scores_from_metrics(metrics, ds)
            daily_scores.append({
                "date": ds,
                "risk_appetite": scores.risk_appetite,
                "commodity_cycle": scores.commodity_cycle,
                "equity_sentiment": scores.equity_sentiment,
                "volatility_stress": scores.volatility_stress,
            })
        except Exception:
            continue

    # ── Weekly asset metrics ──────────────────────────────────────
    week_df = ind_df[(ind_df["date"] >= week_start) & (ind_df["date"] <= week_end)]
    prev_week_df = ind_df[(ind_df["date"] >= prev_week_start) & (ind_df["date"] <= prev_week_end)]

    weekly_perf = []
    for asset in week_df["asset"].unique():
        asset_week = week_df[week_df["asset"] == asset].sort_values("date")
        if len(asset_week) < 2:
            continue

        # Weekly return: last close vs first close of the week
        week_open = asset_week.iloc[0]["open"]
        week_close = asset_week.iloc[-1]["close"]
        week_high = asset_week["high"].max()
        week_low = asset_week["low"].min()
        week_ret = (week_close / week_open - 1) if week_open > 0 else 0

        # Previous week close for week-over-week comparison
        prev_asset = prev_week_df[prev_week_df["asset"] == asset].sort_values("date")
        if len(prev_asset) > 0:
            prev_close = prev_asset.iloc[-1]["close"]
            wow_ret = (week_close / prev_close - 1) if prev_close > 0 else 0
        else:
            wow_ret = week_ret

        # Weekly volatility (from daily returns)
        if "ret_1d" in asset_week.columns:
            daily_rets = asset_week["ret_1d"].dropna()
            week_vol = daily_rets.std() * (252 ** 0.5) if len(daily_rets) > 1 else 0
        else:
            week_vol = 0

        # Volume
        avg_volume = asset_week["volume"].mean() if "volume" in asset_week.columns else 0
        if len(prev_asset) > 0 and "volume" in prev_asset.columns:
            prev_avg_vol = prev_asset["volume"].mean()
            vol_change = (avg_volume / prev_avg_vol - 1) if prev_avg_vol > 0 else 0
        else:
            vol_change = 0

        # Weekly range
        week_range = (week_high - week_low) / week_low if week_low > 0 else 0

        asset_name = asset_week.iloc[0].get("asset_name", asset)
        asset_class = asset_week.iloc[0].get("asset_class", "unknown")
        sector = asset_week.iloc[0].get("sector", "unknown")

        weekly_perf.append({
            "asset": asset,
            "asset_name": asset_name,
            "asset_class": asset_class,
            "sector": sector,
            "week_return": wow_ret,
            "week_range": week_range,
            "week_vol": week_vol,
            "vol_change": vol_change,
            "week_high": week_high,
            "week_low": week_low,
            "week_close": week_close,
            "ret_color": _ret_color(wow_ret),
            "vol_color": _ret_color(-vol_change) if vol_change != 0 else "neutral",  # vol up = bad
        })

    weekly_perf.sort(key=lambda x: x["week_return"], reverse=True)

    # ── Sector-level weekly summary ───────────────────────────────
    sector_summary = {}
    for item in weekly_perf:
        sec = item["sector"]
        if sec not in sector_summary:
            sector_summary[sec] = {"returns": [], "vols": [], "count": 0}
        sector_summary[sec]["returns"].append(item["week_return"])
        sector_summary[sec]["vols"].append(item["week_vol"])
        sector_summary[sec]["count"] += 1

    sector_perf = []
    for sec, data in sector_summary.items():
        avg_ret = sum(data["returns"]) / len(data["returns"]) if data["returns"] else 0
        avg_vol = sum(data["vols"]) / len(data["vols"]) if data["vols"] else 0
        breadth = sum(1 for r in data["returns"] if r > 0) / len(data["returns"]) if data["returns"] else 0
        sector_perf.append({
            "sector": sec,
            "avg_return": avg_ret,
            "avg_vol": avg_vol,
            "breadth": breadth,
            "count": data["count"],
            "ret_color": _ret_color(avg_ret),
        })
    sector_perf.sort(key=lambda x: x["avg_return"], reverse=True)

    # ── Weekly narrative ──────────────────────────────────────────
    narrative_parts = []
    if weekly_perf:
        best = weekly_perf[0]
        worst = weekly_perf[-1]
        narrative_parts.append(f"本周涨幅最大: {best['asset_name']}（{best['week_return']:+.1%}）")
        narrative_parts.append(f"本周跌幅最大: {worst['asset_name']}（{worst['week_return']:+.1%}）")

    positive_count = sum(1 for p in weekly_perf if p["week_return"] > 0)
    total_count = len(weekly_perf)
    if total_count > 0:
        breadth = positive_count / total_count
        if breadth > 0.7:
            narrative_parts.append(f"市场广度 {breadth:.0%}，多数资产上涨。")
        elif breadth < 0.3:
            narrative_parts.append(f"市场广度 {breadth:.0%}，多数资产下跌。")
        else:
            narrative_parts.append(f"市场广度 {breadth:.0%}，涨跌分化。")

    # Score trend analysis
    if len(daily_scores) >= 3:
        ra_trend = [s["risk_appetite"] for s in daily_scores]
        if ra_trend[-1] > ra_trend[0]:
            narrative_parts.append("风险偏好本周呈改善趋势。")
        elif ra_trend[-1] < ra_trend[0]:
            narrative_parts.append("风险偏好本周呈恶化趋势。")

    weekly_narrative = " ".join(narrative_parts) if narrative_parts else "本周数据不足，无法生成周度叙事。"

    # Latest scores
    if daily_scores:
        latest = daily_scores[-1]
    else:
        latest = {"risk_appetite": 0, "commodity_cycle": 0, "equity_sentiment": 0, "volatility_stress": 0}

    context = {
        "week_start": week_start.strftime("%Y-%m-%d"),
        "week_end": week_end.strftime("%Y-%m-%d"),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "daily_scores": daily_scores,
        "weekly_perf": weekly_perf,
        "sector_perf": sector_perf,
        "latest_scores": latest,
        "narrative": weekly_narrative,
        "positive_count": positive_count,
        "total_count": total_count,
    }

    env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)))
    template = env.get_template("weekly.html")
    html = template.render(**context)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"weekly_report_{week_end.strftime('%Y%m%d')}.html"
    out_path.write_text(html, encoding="utf-8")

    logger.info("HTML weekly report written to %s", out_path)
    return out_path


# ── Helper functions to prepare template data ─────────────────────────

def _build_asset_returns(ind_df: pd.DataFrame, date_str: str) -> list[dict]:
    """Build sorted asset return table for the report with 1D/5D/20D."""
    day_df = ind_df[ind_df["date"] == date_str]
    rows = []
    for _, row in day_df.iterrows():
        ret_1d = row.get("ret_1d", 0)
        ret_5d = row.get("ret_5d", 0)
        ret_20d = row.get("ret_20d", 0)
        rows.append({
            "asset": row["asset"],
            "asset_name": row.get("asset_name", row["asset"]),
            "asset_class": row.get("asset_class", ""),
            "sector": row.get("sector", ""),
            "ret_1d": ret_1d,
            "ret_1d_str": _pct(ret_1d),
            "ret_5d": ret_5d,
            "ret_5d_str": _pct(ret_5d),
            "ret_20d": ret_20d,
            "ret_20d_str": _pct(ret_20d),
            "color": _ret_color(ret_1d),
            "color_1d": _ret_color(ret_1d),
            "color_5d": _ret_color(ret_5d),
            "color_20d": _ret_color(ret_20d),
            "close": row.get("close", 0),
            "volume": row.get("volume", 0),
        })
    rows.sort(key=lambda x: x["ret_1d"] if not pd.isna(x["ret_1d"]) else 0, reverse=True)
    return rows


def _build_heatmap_data(asset_returns: list[dict]) -> list[dict]:
    """Group asset returns by sector for the heatmap display.

    Returns a list of dicts: [{"sector": str, "entries": [{"name": str, "ret": float, "ret_str": str, ...}]}]
    Ordered by _SECTOR_ORDER.
    """
    groups: dict[str, list[dict]] = {}
    for item in asset_returns:
        asset = item["asset"]
        sector = _SECTOR_MAP.get(asset, item.get("sector", "") or item.get("asset_class", "其他"))
        if sector not in groups:
            groups[sector] = []
        groups[sector].append({
            "name": item["asset_name"],
            "ret": item["ret_1d"],
            "ret_str": item["ret_1d_str"],
            "ret_5d": item["ret_5d"],
            "ret_5d_str": item["ret_5d_str"],
            "ret_20d": item["ret_20d"],
            "ret_20d_str": item["ret_20d_str"],
        })

    result = []
    for sector in _SECTOR_ORDER:
        if sector in groups:
            result.append({"sector": sector, "entries": groups[sector]})
    # Append any remaining sectors not in the predefined order
    for sector, entries in groups.items():
        if sector not in _SECTOR_ORDER:
            result.append({"sector": sector, "entries": entries})
    return result


def _build_sector_summary(asset_returns: list[dict]) -> list[dict]:
    """Build sector-level summary from asset returns.

    Returns a list of dicts with avg_return, breadth, count,
    strongest/weakest per sector.
    """
    sector_data: dict[str, dict] = {}
    for item in asset_returns:
        asset = item["asset"]
        sector = _SECTOR_MAP.get(asset, item.get("sector", "") or item.get("asset_class", "其他"))
        ret = item["ret_1d"]
        if pd.isna(ret):
            continue
        if sector not in sector_data:
            sector_data[sector] = {"items": [], "returns": [], "count": 0}
        sector_data[sector]["items"].append(item)
        sector_data[sector]["returns"].append(ret)
        sector_data[sector]["count"] += 1

    result = []
    for sector, data in sector_data.items():
        rets = data["returns"]
        if not rets:
            continue
        avg_ret = sum(rets) / len(rets)
        breadth = sum(1 for r in rets if r > 0) / len(rets)

        # Find strongest and weakest items in this sector
        best_item = max(data["items"], key=lambda x: x["ret_1d"] if not pd.isna(x["ret_1d"]) else -999)
        worst_item = min(data["items"], key=lambda x: x["ret_1d"] if not pd.isna(x["ret_1d"]) else 999)

        result.append({
            "sector": sector,
            "avg_return": avg_ret,
            "avg_return_str": _pct(avg_ret),
            "breadth_str": f"{breadth:.0%}",
            "breadth_val": breadth,
            "count": data["count"],
            "ret_color": _ret_color(avg_ret),
            "strongest_name": best_item["asset_name"],
            "strongest_ret_str": best_item["ret_1d_str"],
            "strongest_color": _ret_color(best_item["ret_1d"]),
            "weakest_name": worst_item["asset_name"],
            "weakest_ret_str": worst_item["ret_1d_str"],
            "weakest_color": _ret_color(worst_item["ret_1d"]),
        })
    result.sort(key=lambda x: x["avg_return"], reverse=True)
    return result


def _build_watchlist_items(metrics: SnapshotMetrics) -> list[dict]:
    """Build structured watchlist items with type tags and priority.

    Returns list of dicts: [{"type": "data"|"tech"|"risk", "text": str, "priority": "high"|"medium"}]
    """
    items: list[dict] = []

    if abs(metrics.vix_change_5d) > 3.0:
        items.append({"type": "risk", "text": "VIX 近期绝对波动较大，关注波动率扩散程度", "priority": "high"})
    if metrics.vix_level > 30:
        items.append({"type": "risk", "text": f"VIX 当前 {metrics.vix_level:.1f}，处于高位，市场恐慌情绪升温", "priority": "high"})
    if abs(metrics.gold_ret_20d) > 0.05:
        items.append({"type": "data", "text": "黄金近20日趋势变化显著，关注避险逻辑", "priority": "medium"})
    if abs(metrics.oil_ret_20d) > 0.08:
        items.append({"type": "data", "text": "原油近20日波动较大，关注供需面变化", "priority": "medium"})
    if abs(metrics.equity_ret_20d_avg) > 0.05:
        items.append({"type": "data", "text": "股市动量变化显著，关注趋势延续性", "priority": "medium"})
    if metrics.commodity_breadth_val < 0.3:
        items.append({"type": "tech", "text": "商品广度处于低位，板块分化程度加剧", "priority": "medium"})
    if abs(metrics.dxy_ret_20d) > 0.03:
        items.append({"type": "data", "text": "美元指数近期波动较大，关注汇率传导效应", "priority": "medium"})
    if metrics.equity_rv_pct > 0.8:
        items.append({"type": "risk", "text": "股指已实现波动率处于高分位，注意尾部风险", "priority": "high"})
    if metrics.commodity_rv_pct > 0.8:
        items.append({"type": "risk", "text": "商品已实现波动率处于高分位，注意尾部风险", "priority": "high"})

    if not items:
        items.append({"type": "general", "text": "暂无特别突出的关注变量", "priority": "medium"})

    # Sort: high priority first
    priority_order = {"high": 0, "medium": 1}
    items.sort(key=lambda x: priority_order.get(x.get("priority", "medium"), 1))

    return items


def _build_trend_data(scores: DailyScores, score_history: Any | None) -> list[dict]:
    """Build trend data for the template from score history.

    Returns list of dicts with date, score values, and trend direction arrows.
    """
    if score_history is None:
        return []

    try:
        recent = score_history.get_recent(5)
        if recent.empty:
            return []

        score_cols = ["risk_appetite", "commodity_cycle", "equity_sentiment", "volatility_stress"]
        rows = []
        for _, row in recent.iterrows():
            date_val = pd.Timestamp(row["date"]).strftime("%m-%d")
            entry = {"date": date_val}
            for col in score_cols:
                entry[col] = int(row[col])
            rows.append(entry)

        # Add trend direction to the last row (today)
        if rows:
            last_row = rows[-1]
            trend = {}
            for col in score_cols:
                direction = score_history.get_trend_direction(col)
                trend[col] = direction
            last_row["trend"] = trend

        return rows
    except Exception as e:
        logger.warning("Failed to build trend data: %s", e)
        return []


def _build_trend_summary(scores: DailyScores, score_history: Any | None) -> list[dict]:
    """Build dimension-based trend summary for the template.

    Returns list of dicts with: name, current, direction, consec_days,
    consec_label, week_avg, month_min, month_max.
    Returns empty list if score_history is None or has insufficient data.
    """
    if score_history is None:
        return []

    try:
        if score_history.length < 3:
            return []

        score_cols = ["risk_appetite", "commodity_cycle", "equity_sentiment", "volatility_stress"]
        score_names = {
            "risk_appetite": "Risk Appetite 风险偏好",
            "commodity_cycle": "Commodity 商品周期",
            "equity_sentiment": "Equity 股市情绪",
            "volatility_stress": "Volatility 波动率",
        }

        summary = []
        for col in score_cols:
            current = int(getattr(scores, col))
            direction = score_history.get_trend_direction(col)
            regime_label, consec_days = score_history.get_consecutive_regime_days(col)

            # Weekly average
            recent_7 = score_history.get_recent(7)
            week_avg = float(recent_7[col].mean()) if not recent_7.empty else 0.0

            # Monthly extremes
            df = score_history.df
            if not df.empty:
                month_cutoff = df["date"].max() - pd.Timedelta(days=30)
                month_data = df[df["date"] >= month_cutoff]
                if not month_data.empty:
                    month_min = int(month_data[col].min())
                    month_max = int(month_data[col].max())
                else:
                    month_min = current
                    month_max = current
            else:
                month_min = current
                month_max = current

            summary.append({
                "name": score_names.get(col, col),
                "current": current,
                "direction": direction,
                "consec_days": consec_days,
                "consec_label": regime_label,
                "week_avg": week_avg,
                "month_min": month_min,
                "month_max": month_max,
            })

        return summary
    except Exception as e:
        logger.warning("Failed to build trend summary: %s", e)
        return []


def _commodity_data(m: SnapshotMetrics) -> list[dict]:
    """Prepare commodity section data with 1D/5D/20D."""
    items = [
        {"name": "黄金", "ret_1d": m.gold_ret_1d, "ret_5d": m.gold_ret_5d, "ret_20d": m.gold_ret_20d},
        {"name": "原油", "ret_1d": m.oil_ret_1d, "ret_5d": m.oil_ret_5d, "ret_20d": m.oil_ret_20d},
        {"name": "铜", "ret_1d": m.copper_ret_1d, "ret_5d": m.copper_ret_5d, "ret_20d": m.copper_ret_20d},
        {"name": "黑色系均值", "ret_1d": m.black_ret_1d, "ret_5d": m.black_ret_5d, "ret_20d": m.black_ret_20d},
        {"name": "农产品均值", "ret_1d": m.agriculture_ret_1d, "ret_5d": m.agriculture_ret_5d, "ret_20d": m.agriculture_ret_20d},
    ]
    for item in items:
        item["ret_1d_str"] = _pct(item["ret_1d"])
        item["ret_5d_str"] = _pct(item["ret_5d"])
        item["ret_20d_str"] = _pct(item["ret_20d"])
        item["color_1d"] = _ret_color(item["ret_1d"])
        item["color_5d"] = _ret_color(item["ret_5d"])
        item["color_20d"] = _ret_color(item["ret_20d"])
        # Backward compat: keep ret/ret_str/color pointing to 20D
        item["ret"] = item["ret_20d"]
        item["ret_str"] = item["ret_20d_str"]
        item["color"] = item["color_20d"]
    return items


def _equity_data(m: SnapshotMetrics) -> list[dict]:
    """Prepare equity section data with 1D/5D/20D."""
    items = [
        {"name": "沪深300", "ret_1d": m.csi300_ret_1d, "ret_5d": m.csi300_ret_5d, "ret_20d": m.csi300_ret_20d},
        {"name": "中证500", "ret_1d": m.csi500_ret_1d, "ret_5d": m.csi500_ret_5d, "ret_20d": m.csi500_ret_20d},
        {"name": "创业板", "ret_1d": m.chinext_ret_1d, "ret_5d": m.chinext_ret_5d, "ret_20d": m.chinext_ret_20d},
        {"name": "恒生科技", "ret_1d": m.hstech_ret_1d, "ret_5d": m.hstech_ret_5d, "ret_20d": m.hstech_ret_20d},
        {"name": "纳斯达克", "ret_1d": m.nasdaq_ret_1d, "ret_5d": m.nasdaq_ret_5d, "ret_20d": m.nasdaq_ret_20d},
        {"name": "标普500", "ret_1d": m.sp500_ret_1d, "ret_5d": m.sp500_ret_5d, "ret_20d": m.sp500_ret_20d},
    ]
    for item in items:
        item["ret_1d_str"] = _pct(item["ret_1d"])
        item["ret_5d_str"] = _pct(item["ret_5d"])
        item["ret_20d_str"] = _pct(item["ret_20d"])
        item["color_1d"] = _ret_color(item["ret_1d"])
        item["color_5d"] = _ret_color(item["ret_5d"])
        item["color_20d"] = _ret_color(item["ret_20d"])
        # Backward compat: keep ret/ret_str/color pointing to 20D
        item["ret"] = item["ret_20d"]
        item["ret_str"] = item["ret_20d_str"]
        item["color"] = item["color_20d"]
    return items


def _volatility_data(m: SnapshotMetrics) -> dict:
    """Prepare volatility section data with float values for template comparisons."""
    return {
        "vix_level": _val(m.vix_level, 1),
        "vix_level_float": m.vix_level,
        "vix_change_5d": f"{m.vix_change_5d:+.1f}",
        "vix_change_5d_float": m.vix_change_5d,
        "china_iv": _val(m.china_iv, 1),
        "china_iv_change_5d": f"{m.china_iv_change_5d:+.1f}",
        "china_iv_change_5d_float": m.china_iv_change_5d,
        "commodity_iv": _val(m.commodity_iv, 1),
        "commodity_iv_change_5d": f"{m.commodity_iv_change_5d:+.1f}",
        "commodity_iv_change_5d_float": m.commodity_iv_change_5d,
        "equity_rv_pct": f"{m.equity_rv_pct:.0%}",
        "commodity_rv_pct": f"{m.commodity_rv_pct:.0%}",
    }
