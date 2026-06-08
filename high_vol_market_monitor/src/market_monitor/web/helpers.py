"""Helper wrappers that re-use existing report functions.

Imports from the public ``market_monitor.reports`` API rather than
reaching into private helpers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from market_monitor.analysis.anomaly_scanner import AnomalyItem, scan_anomalies
from market_monitor.analysis.market_snapshot import (
    compute_daily_scores_from_metrics,
    extract_snapshot,
)
from market_monitor.reports import (
    build_asset_returns,
    build_heatmap_data,
    build_sector_summary,
    build_trend_data,
    build_watchlist_items,
    commodity_data,
    cross_asset_section,
    equity_data,
    generate_narrative,
    score_color,
    volatility_data,
)
from market_monitor.scoring.score_history import ScoreHistory
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


def load_market_data(data_path: Path) -> pd.DataFrame:
    """Load raw market data from parquet."""
    df = pd.read_parquet(data_path)
    logger.info("Loaded %d rows, %d assets from %s", len(df), df["asset"].nunique(), data_path)
    return df


def build_dashboard_context(
    ind_df: pd.DataFrame,
    ref_date: str | pd.Timestamp | None = None,
    score_history: ScoreHistory | None = None,
) -> dict[str, Any]:
    """Build the full template context for the dashboard page.

    This is the single entry-point that calls all the existing helper
    functions and returns a dict ready for Jinja2 rendering.
    """
    metrics, date_str = extract_snapshot(ind_df, ref_date)
    scores = compute_daily_scores_from_metrics(metrics, date_str)

    asset_returns = build_asset_returns(ind_df, date_str)
    heatmap_data = build_heatmap_data(asset_returns)
    sector_summary = build_sector_summary(asset_returns)
    anomalies = scan_anomalies(ind_df, ref_date=date_str)
    watchlist_items = build_watchlist_items(metrics)
    trend_data = build_trend_data(scores, score_history)

    narrative = generate_narrative(scores, metrics)

    return {
        "date_str": date_str,
        "scores": {
            "risk_appetite": {
                "value": scores.risk_appetite,
                "label": scores.risk_appetite_label,
                "color": score_color(scores.risk_appetite),
            },
            "commodity_cycle": {
                "value": scores.commodity_cycle,
                "label": scores.commodity_cycle_label,
                "color": score_color(scores.commodity_cycle),
            },
            "equity_sentiment": {
                "value": scores.equity_sentiment,
                "label": scores.equity_sentiment_label,
                "color": score_color(scores.equity_sentiment),
            },
            "volatility_stress": {
                "value": scores.volatility_stress,
                "label": scores.volatility_stress_label,
                "color": score_color(scores.volatility_stress),
            },
        },
        "narrative": narrative,
        "commodity": commodity_data(metrics),
        "equity": equity_data(metrics),
        "volatility": volatility_data(metrics),
        "asset_returns": asset_returns,
        "heatmap_data": heatmap_data,
        "sector_summary": sector_summary,
        "anomalies": anomalies,
        "cross_asset": cross_asset_section(scores, metrics),
        "watchlist_items": watchlist_items,
        "trend_data": trend_data,
        "dxy_ret": metrics.dxy_ret_20d,
        "dxy_ret_str": f"{metrics.dxy_ret_20d:+.2%}",
        "metrics": metrics,
        "scores_obj": scores,
    }


def context_to_json(ctx: dict[str, Any]) -> dict[str, Any]:
    """Convert a dashboard context dict to a JSON-serialisable dict.

    Drops non-serialisable objects (metrics, scores_obj) and converts
    anomaly items to plain dicts.
    """
    out: dict[str, Any] = {}
    for key, val in ctx.items():
        if key in ("metrics", "scores_obj"):
            continue
        if isinstance(val, list) and val and isinstance(val[0], AnomalyItem):
            out[key] = [
                {
                    "asset": a.asset,
                    "asset_name": a.asset_name,
                    "anomaly_type": a.anomaly_type,
                    "description": a.description,
                    "zscore": a.zscore,
                    "severity": a.severity,
                }
                for a in val
            ]
        else:
            out[key] = val
    return out
