"""Market snapshot — extract a single-day cross-section of indicators and
feed them to the scoring modules.

This module is the bridge between the indicator layer and the scoring layer:
it takes a long-format DataFrame of pre-computed indicators, slices the
latest date, and returns the scalar inputs that each score function needs.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from market_monitor.indicators.registry import (
    compute_universe_indicators,
    compute_cross_asset_indicators,
    compute_options_indicators,
)
from market_monitor.utils.config_loader import load_yaml, resolve_config_path
from market_monitor.indicators.commodity import commodity_breadth
from market_monitor.indicators.equity import equity_breadth
from market_monitor.scoring.risk_appetite import compute_risk_appetite_score
from market_monitor.scoring.commodity_cycle import compute_commodity_cycle_score
from market_monitor.scoring.equity_sentiment import compute_equity_sentiment_score
from market_monitor.scoring.volatility_stress import compute_volatility_stress_score
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DailyScores:
    """Container for all computed scores on a single date."""

    date: str
    risk_appetite: int = 0
    risk_appetite_label: str = ""
    commodity_cycle: int = 0
    commodity_cycle_label: str = ""
    equity_sentiment: int = 0
    equity_sentiment_label: str = ""
    volatility_stress: int = 0
    volatility_stress_label: str = ""


@dataclass
class SnapshotMetrics:
    """Raw metric values extracted for a single date, used as scoring inputs."""

    # Equity (20D)
    equity_ret_20d_avg: float = 0.0
    csi300_ret_20d: float = 0.0
    csi500_ret_20d: float = 0.0
    chinext_ret_20d: float = 0.0
    hstech_ret_20d: float = 0.0
    nasdaq_ret_20d: float = 0.0
    sp500_ret_20d: float = 0.0
    equity_volume_change_5d: float = 0.0

    # Equity (1D)
    csi300_ret_1d: float = 0.0
    csi500_ret_1d: float = 0.0
    chinext_ret_1d: float = 0.0
    hstech_ret_1d: float = 0.0
    nasdaq_ret_1d: float = 0.0
    sp500_ret_1d: float = 0.0

    # Equity (5D)
    csi300_ret_5d: float = 0.0
    csi500_ret_5d: float = 0.0
    chinext_ret_5d: float = 0.0
    hstech_ret_5d: float = 0.0
    nasdaq_ret_5d: float = 0.0
    sp500_ret_5d: float = 0.0

    # Commodity (20D)
    commodity_ret_20d_avg: float = 0.0
    oil_ret_20d: float = 0.0
    copper_ret_20d: float = 0.0
    iron_ore_ret_20d: float = 0.0
    black_ret_20d: float = 0.0
    agriculture_ret_20d: float = 0.0
    commodity_breadth_val: float = 0.5

    # Commodity (1D)
    gold_ret_1d: float = 0.0
    oil_ret_1d: float = 0.0
    copper_ret_1d: float = 0.0
    black_ret_1d: float = 0.0
    agriculture_ret_1d: float = 0.0

    # Commodity (5D)
    gold_ret_5d: float = 0.0
    oil_ret_5d: float = 0.0
    copper_ret_5d: float = 0.0
    black_ret_5d: float = 0.0
    agriculture_ret_5d: float = 0.0

    # Gold / DXY (20D)
    gold_ret_20d: float = 0.0
    dxy_ret_20d: float = 0.0

    # Gold / DXY (1D)
    dxy_ret_1d: float = 0.0

    # Gold / DXY (5D)
    dxy_ret_5d: float = 0.0

    # Volatility
    vix_level: float = 18.0
    vix_change_5d: float = 0.0
    china_iv: float = 20.0
    china_iv_change_5d: float = 0.0
    commodity_iv: float = 22.0
    commodity_iv_change_5d: float = 0.0
    equity_rv_pct: float = 0.5
    commodity_rv_pct: float = 0.5

    # Cross-asset correlations
    equity_commodity_corr: float = 0.0
    gold_equity_corr: float = 0.0
    wti_equity_corr: float = 0.0
    cu_black_corr: float = 0.0
    industrial_black_corr: float = 0.0
    china_us_equity_corr: float = 0.0

    # Options stress flags
    vix_stress_flag: float = 0.0
    china_iv_stress_flag: float = 0.0
    commodity_iv_stress_flag: float = 0.0


def _safe_latest(
    group: pd.DataFrame,
    col: str,
    default: float = 0.0,
    asset: str = "",
) -> float:
    """Get the latest non-NaN value of *col* from *group*, or *default*.

    Logs a warning when falling back to *default* so that missing data
    is never silently swallowed.
    """
    if col not in group.columns:
        logger.warning("Column '%s' not found (asset=%s), using default %.4f", col, asset, default)
        return default
    vals = group[col].dropna()
    if vals.empty:
        logger.warning("All NaN for '%s' (asset=%s), using default %.4f", col, asset, default)
        return default
    return float(vals.iloc[-1])


def extract_snapshot(
    df: pd.DataFrame,
    ref_date: str | pd.Timestamp | None = None,
    cross_asset_df: pd.DataFrame | None = None,
    options_df: pd.DataFrame | None = None,
) -> tuple[SnapshotMetrics, str]:
    """Extract cross-sectional metrics for *ref_date* (default: last date).

    Args:
        df: Long-format DataFrame with pre-computed indicator columns.
        ref_date: Date to snapshot. If *None*, uses the last date in *df*.
        cross_asset_df: DataFrame from
            :func:`~market_monitor.indicators.registry.compute_cross_asset_indicators`.
            If provided, cross-asset correlation metrics are extracted.
        options_df: DataFrame from
            :func:`~market_monitor.indicators.registry.compute_options_indicators`.
            If provided, options stress-flag metrics are extracted.

    Returns:
        ``(metrics, date_str)`` tuple.
    """
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])

    if ref_date is not None:
        ref = pd.Timestamp(ref_date)
    else:
        ref = df["date"].max()

    day = df[df["date"] == ref].copy()
    if day.empty:
        logger.warning("No data for ref_date=%s, using last available date", ref)
        ref = df["date"].max()
        day = df[df["date"] == ref].copy()

    date_str = str(ref.date())
    m = SnapshotMetrics()

    # Helper: get latest indicator value for a symbol
    def _get(sym: str, col: str, default: float = 0.0) -> float:
        sub = day[day["asset"] == sym]
        return _safe_latest(sub, col, default, asset=sym)

    def _ret20(sym: str) -> float:
        return _get(sym, "ret_20d")

    def _ret5(sym: str) -> float:
        return _get(sym, "ret_5d")

    def _rv_pct(sym: str) -> float:
        return _get(sym, "rv_pct", 0.5)

    def _vol_change_5d(sym: str) -> float:
        """5-day percentage change in volume (actual volume, not volatility)."""
        sub = day[day["asset"] == sym]
        return _safe_latest(sub, "volume_pct_change_5d", 0.0, asset=sym)

    # ── Equity ──
    equity_syms = ["CSI300", "CSI500", "CHINEXT", "HSTECH", "NASDAQ", "SP500"]
    equity_rets_20 = [_ret20(s) for s in equity_syms]
    m.csi300_ret_20d, m.csi500_ret_20d, m.chinext_ret_20d = equity_rets_20[:3]
    m.hstech_ret_20d, m.nasdaq_ret_20d, m.sp500_ret_20d = equity_rets_20[3:]
    m.equity_ret_20d_avg = sum(equity_rets_20) / len(equity_rets_20) if equity_rets_20 else 0.0

    def _ret1d(sym: str) -> float:
        return _get(sym, "ret_1d")

    equity_rets_1 = [_ret1d(s) for s in equity_syms]
    m.csi300_ret_1d, m.csi500_ret_1d, m.chinext_ret_1d = equity_rets_1[:3]
    m.hstech_ret_1d, m.nasdaq_ret_1d, m.sp500_ret_1d = equity_rets_1[3:]

    equity_rets_5 = [_ret5(s) for s in equity_syms]
    m.csi300_ret_5d, m.csi500_ret_5d, m.chinext_ret_5d = equity_rets_5[:3]
    m.hstech_ret_5d, m.nasdaq_ret_5d, m.sp500_ret_5d = equity_rets_5[3:]

    # Volume change: 5d percentage change in actual volume (average of equity assets)
    vol_changes = [_vol_change_5d(s) for s in equity_syms]
    m.equity_volume_change_5d = sum(vol_changes) / len(vol_changes) if vol_changes else 0.0

    # ── Commodity (20D) ──
    m.oil_ret_20d = _ret20("WTI")
    m.copper_ret_20d = _ret20("CU")
    m.iron_ore_ret_20d = _ret20("I")

    black_rets = [_ret20(s) for s in ["RB", "HC", "I", "J", "JM"]]
    m.black_ret_20d = sum(black_rets) / len(black_rets) if black_rets else 0.0

    agri_rets = [_ret20(s) for s in ["M", "Y", "C"]]
    m.agriculture_ret_20d = sum(agri_rets) / len(agri_rets) if agri_rets else 0.0

    all_comm_rets = [_ret20(s) for s in
                     ["AU", "AG", "GOLD", "SILVER", "SC", "WTI", "BRENT", "CU", "AL",
                      "RB", "HC", "I", "J", "JM", "M", "Y", "C"]]
    m.commodity_ret_20d_avg = sum(all_comm_rets) / len(all_comm_rets) if all_comm_rets else 0.0

    # Commodity breadth
    comm_day = day[day["asset_class"] == "commodity"]
    if "ret_20d" in comm_day.columns and not comm_day.empty:
        m.commodity_breadth_val = (comm_day["ret_20d"] > 0).mean()
    else:
        m.commodity_breadth_val = 0.5

    # ── Commodity (1D) ──
    m.gold_ret_1d = _ret1d("GOLD")
    m.oil_ret_1d = _ret1d("WTI")
    m.copper_ret_1d = _ret1d("CU")
    black_rets_1d = [_ret1d(s) for s in ["RB", "HC", "I", "J", "JM"]]
    m.black_ret_1d = sum(black_rets_1d) / len(black_rets_1d) if black_rets_1d else 0.0
    agri_rets_1d = [_ret1d(s) for s in ["M", "Y", "C"]]
    m.agriculture_ret_1d = sum(agri_rets_1d) / len(agri_rets_1d) if agri_rets_1d else 0.0

    # ── Commodity (5D) ──
    m.gold_ret_5d = _ret5("GOLD")
    m.oil_ret_5d = _ret5("WTI")
    m.copper_ret_5d = _ret5("CU")
    black_rets_5d = [_ret5(s) for s in ["RB", "HC", "I", "J", "JM"]]
    m.black_ret_5d = sum(black_rets_5d) / len(black_rets_5d) if black_rets_5d else 0.0
    agri_rets_5d = [_ret5(s) for s in ["M", "Y", "C"]]
    m.agriculture_ret_5d = sum(agri_rets_5d) / len(agri_rets_5d) if agri_rets_5d else 0.0

    # ── Gold / DXY ──
    m.gold_ret_20d = _ret20("GOLD")
    m.dxy_ret_20d = _ret20("DXY")
    m.dxy_ret_1d = _ret1d("DXY")
    m.dxy_ret_5d = _ret5("DXY")

    # ── Volatility ──
    # VIX/IV changes are **absolute** changes (not percentage), because
    # scoring thresholds (0.30, 0.10, etc.) are calibrated for absolute moves.
    def _abs_change_5d(sym: str) -> float:
        """5-day absolute change: close - close.shift(5)."""
        sub = day[day["asset"] == sym]
        return _safe_latest(sub, "abs_change_5d", 0.0, asset=sym)

    m.vix_level = _safe_latest(day[day["asset"] == "VIX"], "close", 18.0, asset="VIX")
    m.vix_change_5d = _abs_change_5d("VIX")
    m.china_iv = _safe_latest(day[day["asset"] == "CHINA_OPTION_IV"], "close", 20.0, asset="CHINA_OPTION_IV")
    m.china_iv_change_5d = _abs_change_5d("CHINA_OPTION_IV")
    m.commodity_iv = _safe_latest(day[day["asset"] == "COMMODITY_OPTION_IV"], "close", 22.0, asset="COMMODITY_OPTION_IV")
    m.commodity_iv_change_5d = _abs_change_5d("COMMODITY_OPTION_IV")

    # Realized vol percentile (average of equity / commodity)
    eq_rv_pcts = [_rv_pct(s) for s in equity_syms]
    m.equity_rv_pct = sum(eq_rv_pcts) / len(eq_rv_pcts) if eq_rv_pcts else 0.5

    comm_rv_pcts = [_rv_pct(s) for s in ["WTI", "CU", "RB", "I", "AU"]]
    m.commodity_rv_pct = sum(comm_rv_pcts) / len(comm_rv_pcts) if comm_rv_pcts else 0.5

    # ── Cross-asset correlations ────────────────────────────────────────
    if cross_asset_df is not None and not cross_asset_df.empty:
        ca = cross_asset_df.copy()
        ca["date"] = pd.to_datetime(ca["date"])
        ca_day = ca[ca["date"] == ref]
        if ca_day.empty:
            ca_day = ca.tail(1)

        def _ca_corr(pair_label: str) -> float:
            col = f"{pair_label}__corr_60d"
            return _safe_latest(ca_day, col, 0.0, asset=pair_label)

        m.equity_commodity_corr = _ca_corr("commodity_avg__equity_avg")
        m.gold_equity_corr = _ca_corr("GOLD__equity_avg")
        m.wti_equity_corr = _ca_corr("WTI__equity_avg")
        m.cu_black_corr = _ca_corr("CU__black_avg")
        m.industrial_black_corr = _ca_corr("industrial_metals_avg__black_avg")
        m.china_us_equity_corr = _ca_corr("china_equity_avg__us_equity_avg")

    # ── Options stress flags ────────────────────────────────────────────
    if options_df is not None and not options_df.empty:
        od = options_df.copy()
        od["date"] = pd.to_datetime(od["date"])
        od_day = od[od["date"] == ref]
        if od_day.empty:
            od_day = od.tail(1)

        def _opt_flag(sym: str) -> float:
            col = f"{sym}__stress_flag"
            return _safe_latest(od_day, col, 0.0, asset=sym)

        m.vix_stress_flag = _opt_flag("VIX")
        m.china_iv_stress_flag = _opt_flag("CHINA_OPTION_IV")
        m.commodity_iv_stress_flag = _opt_flag("COMMODITY_OPTION_IV")

    return m, date_str


def compute_daily_scores(
    df: pd.DataFrame,
    ref_date: str | pd.Timestamp | None = None,
    indicator_config: dict | None = None,
) -> DailyScores:
    """Run all scoring modules on a single date.

    Args:
        df: Long-format DataFrame with indicator columns.
        ref_date: Target date.
        indicator_config: Full indicator config dict. If *None*, the
            config is loaded automatically from ``indicator_config.yaml``.

    Returns:
        :class:`DailyScores`.
    """
    # Load config if not supplied
    if indicator_config is None:
        try:
            cfg_path = resolve_config_path("indicator_config.yaml")
            indicator_config = load_yaml(cfg_path)
        except FileNotFoundError:
            indicator_config = {}

    # Compute cross-asset and options indicators
    pairs_cfg = indicator_config.get("cross_asset", {}).get("pairs", [])
    cross_asset_df = compute_cross_asset_indicators(df, pairs_cfg) if pairs_cfg else pd.DataFrame()

    options_cfg = indicator_config.get("options", {})
    options_df = compute_options_indicators(df, options_cfg) if options_cfg else pd.DataFrame()

    m, date_str = extract_snapshot(
        df, ref_date,
        cross_asset_df=cross_asset_df,
        options_df=options_df,
    )

    return compute_daily_scores_from_metrics(m, date_str)


def compute_daily_scores_from_metrics(
    m: SnapshotMetrics,
    date_str: str,
) -> DailyScores:
    """Run all scoring modules from pre-extracted metrics.

    This avoids the redundant ``extract_snapshot`` call that
    :func:`compute_daily_scores` performs internally.

    Args:
        m: Pre-extracted snapshot metrics.
        date_str: Date string for the scores container.

    Returns:
        :class:`DailyScores`.
    """
    ra_score, ra_label = compute_risk_appetite_score(
        m.equity_ret_20d_avg, m.vix_change_5d, m.gold_ret_20d,
        m.dxy_ret_20d, m.commodity_ret_20d_avg,
        equity_commodity_corr=m.equity_commodity_corr,
    )
    cc_score, cc_label = compute_commodity_cycle_score(
        m.oil_ret_20d, m.copper_ret_20d, m.iron_ore_ret_20d,
        m.black_ret_20d, m.agriculture_ret_20d, m.commodity_breadth_val,
    )
    es_score, es_label = compute_equity_sentiment_score(
        m.csi300_ret_20d, m.csi500_ret_20d, m.chinext_ret_20d,
        m.hstech_ret_20d, m.nasdaq_ret_20d, m.sp500_ret_20d,
        m.equity_volume_change_5d,
    )
    vs_score, vs_label = compute_volatility_stress_score(
        m.vix_level, m.vix_change_5d,
        m.china_iv, m.china_iv_change_5d,
        m.commodity_iv, m.commodity_iv_change_5d,
        m.equity_rv_pct, m.commodity_rv_pct,
    )

    return DailyScores(
        date=date_str,
        risk_appetite=ra_score,
        risk_appetite_label=ra_label,
        commodity_cycle=cc_score,
        commodity_cycle_label=cc_label,
        equity_sentiment=es_score,
        equity_sentiment_label=es_label,
        volatility_stress=vs_score,
        volatility_stress_label=vs_label,
    )
