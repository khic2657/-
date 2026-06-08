"""Page routes for the dashboard."""

from __future__ import annotations

import json
from datetime import datetime

from flask import Blueprint, current_app, render_template, request

from market_monitor.web.helpers import build_dashboard_context

pages_bp = Blueprint("pages", __name__)


# ── Dashboard Home ────────────────────────────────────────────────────

@pages_bp.route("/")
def dashboard():
    """Main dashboard overview."""
    ind_df = current_app.config["IND_DF"]
    score_history = current_app.config["SCORE_HISTORY"]
    available_dates = current_app.config["AVAILABLE_DATES"]

    ctx = build_dashboard_context(ind_df, score_history=score_history)
    ctx["available_dates"] = available_dates
    ctx["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    return render_template("dashboard.html", **ctx)


# ── Interactive Daily Report ──────────────────────────────────────────

@pages_bp.route("/daily")
@pages_bp.route("/daily/<date_str>")
def daily_report(date_str: str | None = None):
    """Interactive daily report with date picker."""
    ind_df = current_app.config["IND_DF"]
    score_history = current_app.config["SCORE_HISTORY"]
    available_dates = current_app.config["AVAILABLE_DATES"]

    if date_str is None:
        date_str = available_dates[0] if available_dates else None

    ctx = build_dashboard_context(ind_df, ref_date=date_str, score_history=score_history)
    ctx["available_dates"] = available_dates
    ctx["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    return render_template("daily_interactive.html", **ctx)


# ── Score History ─────────────────────────────────────────────────────

@pages_bp.route("/scores")
def score_history_view():
    """Score trend charts page."""
    score_history = current_app.config["SCORE_HISTORY"]
    available_dates = current_app.config["AVAILABLE_DATES"]

    df = score_history.df
    score_data = {
        "dates": [str(d.date()) if hasattr(d, "date") else str(d) for d in df["date"]],
        "risk_appetite": df["risk_appetite"].tolist(),
        "commodity_cycle": df["commodity_cycle"].tolist(),
        "equity_sentiment": df["equity_sentiment"].tolist(),
        "volatility_stress": df["volatility_stress"].tolist(),
    }

    return render_template(
        "score_history.html",
        score_json=json.dumps(score_data),
        available_dates=available_dates,
        score_data=score_data,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )


# ── Asset Detail ──────────────────────────────────────────────────────

@pages_bp.route("/asset/<symbol>")
def asset_detail(symbol: str):
    """Individual asset detail page with candlestick chart."""
    ind_df = current_app.config["IND_DF"]
    available_dates = current_app.config["AVAILABLE_DATES"]

    asset_df = ind_df[ind_df["asset"] == symbol].sort_values("date").tail(120)

    if asset_df.empty:
        return render_template(
            "asset_detail.html",
            symbol=symbol,
            asset_name=symbol,
            asset_json="{}",
            asset_meta={
                "symbol": symbol,
                "name": symbol,
                "sector": "",
                "asset_class": "",
                "close": 0,
                "ret_1d": None,
                "ret_20d": None,
            },
            available_dates=available_dates,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )

    latest = asset_df.iloc[-1]
    asset_name = latest.get("asset_name", symbol)
    sector = latest.get("sector", "")

    # Build JSON data for ECharts
    ohlc_data = {
        "dates": [str(d.date()) if hasattr(d, "date") else str(d) for d in asset_df["date"]],
        "open": asset_df["open"].round(2).tolist(),
        "high": asset_df["high"].round(2).tolist(),
        "low": asset_df["low"].round(2).tolist(),
        "close": asset_df["close"].round(2).tolist(),
        "volume": asset_df["volume"].tolist(),
    }

    # Add indicator columns if present
    for col in ["ret_1d", "ret_5d", "ret_20d", "rv_20d", "rv_60d"]:
        if col in asset_df.columns:
            ohlc_data[col] = asset_df[col].round(6).tolist()

    asset_meta = {
        "symbol": symbol,
        "name": asset_name,
        "sector": sector,
        "asset_class": latest.get("asset_class", ""),
        "close": float(latest["close"]),
        "ret_1d": float(latest.get("ret_1d", 0)) if "ret_1d" in latest.index else None,
        "ret_20d": float(latest.get("ret_20d", 0)) if "ret_20d" in latest.index else None,
    }

    return render_template(
        "asset_detail.html",
        symbol=symbol,
        asset_name=asset_name,
        asset_json=json.dumps(ohlc_data),
        asset_meta=asset_meta,
        available_dates=available_dates,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )
