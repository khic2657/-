"""JSON API endpoints for AJAX data fetching."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from market_monitor.web.helpers import build_dashboard_context, context_to_json

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/dates")
def api_dates():
    """Return all available dates."""
    return jsonify({"dates": current_app.config["AVAILABLE_DATES"]})


@api_bp.route("/dashboard/<date_str>")
def api_dashboard(date_str: str):
    """Return full dashboard data for a given date."""
    ind_df = current_app.config["IND_DF"]
    score_history = current_app.config["SCORE_HISTORY"]

    try:
        ctx = build_dashboard_context(ind_df, ref_date=date_str, score_history=score_history)
        return jsonify(context_to_json(ctx))
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@api_bp.route("/scores")
def api_scores():
    """Return score history as JSON.

    Query params:
        days: number of recent days (default 30, 0 for all)
    """
    days = request.args.get("days", default=30, type=int)
    score_history = current_app.config["SCORE_HISTORY"]

    if days > 0:
        df = score_history.get_recent(days)
    else:
        df = score_history.df

    data = {
        "dates": [str(d.date()) if hasattr(d, "date") else str(d) for d in df["date"]],
        "risk_appetite": df["risk_appetite"].tolist(),
        "commodity_cycle": df["commodity_cycle"].tolist(),
        "equity_sentiment": df["equity_sentiment"].tolist(),
        "volatility_stress": df["volatility_stress"].tolist(),
    }
    return jsonify(data)


@api_bp.route("/asset/<symbol>")
def api_asset(symbol: str):
    """Return OHLCV + indicator data for an asset.

    Query params:
        days: number of recent days (default 60)
    """
    days = request.args.get("days", default=60, type=int)
    ind_df = current_app.config["IND_DF"]

    asset_df = ind_df[ind_df["asset"] == symbol].sort_values("date").tail(days)
    if asset_df.empty:
        return jsonify({"error": f"Asset '{symbol}' not found"}), 404

    data = {
        "dates": [str(d.date()) if hasattr(d, "date") else str(d) for d in asset_df["date"]],
        "open": asset_df["open"].round(2).tolist(),
        "high": asset_df["high"].round(2).tolist(),
        "low": asset_df["low"].round(2).tolist(),
        "close": asset_df["close"].round(2).tolist(),
        "volume": asset_df["volume"].tolist(),
    }

    for col in ["ret_1d", "ret_5d", "ret_20d", "rv_20d", "rv_60d"]:
        if col in asset_df.columns:
            data[col] = asset_df[col].round(6).tolist()

    return jsonify(data)


@api_bp.route("/heatmap/<date_str>")
def api_heatmap(date_str: str):
    """Return heatmap data for a given date."""
    from market_monitor.reports import build_asset_returns, build_heatmap_data

    ind_df = current_app.config["IND_DF"]
    try:
        asset_returns = build_asset_returns(ind_df, date_str)
        heatmap = build_heatmap_data(asset_returns)
        return jsonify({"sectors": heatmap})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@api_bp.route("/assets")
def api_assets():
    """Return list of all assets."""
    ind_df = current_app.config["IND_DF"]
    cols = ["asset", "asset_name"]
    if "sector" in ind_df.columns:
        cols.append("sector")
    if "asset_class" in ind_df.columns:
        cols.append("asset_class")
    assets = ind_df[cols].drop_duplicates().to_dict("records")
    return jsonify({"assets": assets})
