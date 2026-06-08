"""Flask application factory for the High-Vol Market Monitor dashboard."""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask

# ── Bypass system proxy for localhost ────────────────────────────────
# Dev machines often run Clash / v2ray / etc. which intercept localhost.
# Setting NO_PROXY ensures Flask's internal requests aren't proxied.
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
os.environ.setdefault("no_proxy", "127.0.0.1,localhost")

from market_monitor.indicators.registry import compute_universe_indicators
from market_monitor.scoring.score_history import ScoreHistory
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)

# Default paths relative to the project root
_DEFAULT_DATA = Path("data/raw/emquant_market_data.parquet")
_FALLBACK_DATA = Path("data/raw/mock_market_data.parquet")
_DEFAULT_SCORE_HISTORY = Path("data/indicators/score_history.parquet")


def create_app(
    data_path: Path | None = None,
    score_history_path: Path | None = None,
) -> Flask:
    """Create and configure the Flask application.

    On startup the market data is loaded *once* and indicators are
    pre-computed.  The resulting ``ind_df`` DataFrame is stored in
    ``app.config["IND_DF"]`` so every request can slice from it in
    under 100 ms.

    Args:
        data_path: Path to the raw market data parquet file.
                   Defaults to ``data/raw/emquant_market_data.parquet``,
                   falling back to ``data/raw/mock_market_data.parquet``.
        score_history_path: Path to the score history parquet file.
                           Defaults to ``data/indicators/score_history.parquet``.
    """
    # Resolve paths
    if data_path is None:
        if _DEFAULT_DATA.exists():
            data_path = _DEFAULT_DATA
        else:
            data_path = _FALLBACK_DATA
    if score_history_path is None:
        score_history_path = _DEFAULT_SCORE_HISTORY

    app = Flask(
        __name__,
        template_folder=str(Path(__file__).resolve().parent.parent / "reports" / "templates"),
        static_folder=str(Path(__file__).resolve().parent.parent / "reports" / "static"),
    )
    # Secret key: load from env or generate a random one (with warning)
    secret = os.environ.get("FLASK_SECRET_KEY")
    if not secret:
        import secrets
        secret = secrets.token_hex(32)
        logger.warning(
            "No FLASK_SECRET_KEY set — using random key (sessions won't persist across restarts)"
        )
    app.config["SECRET_KEY"] = secret

    # ── Pre-compute indicators once at startup ─────────────────────
    from market_monitor.web.helpers import load_market_data

    logger.info("Loading market data from %s ...", data_path)
    df = load_market_data(data_path)
    logger.info("Computing universe indicators (this may take a few seconds) ...")
    ind_df = compute_universe_indicators(df)
    app.config["IND_DF"] = ind_df
    app.config["RAW_DF"] = df
    logger.info("Indicators ready: %d rows", len(ind_df))

    # ── Load score history ─────────────────────────────────────────
    score_history = ScoreHistory.load(score_history_path)
    app.config["SCORE_HISTORY"] = score_history
    logger.info("Score history loaded: %d rows", score_history.length)

    # ── Available dates ────────────────────────────────────────────
    dates = sorted(ind_df["date"].unique(), reverse=True)
    app.config["AVAILABLE_DATES"] = [str(d.date()) if hasattr(d, "date") else str(d) for d in dates]

    # ── Register blueprints ────────────────────────────────────────
    from market_monitor.web.routes import pages_bp
    from market_monitor.web.api import api_bp

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    return app
