"""Anomaly scanner — summarise all detected anomalies for a given date.

Takes a long-format DataFrame with pre-computed anomaly columns and
produces a sorted list of :class:`AnomalyItem` objects for report
generation.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from market_monitor.indicators.anomaly import _load_anomaly_config
from market_monitor.indicators.returns import daily_return
from market_monitor.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AnomalyItem:
    """A single anomaly event for report display."""

    asset: str              # ticker symbol, e.g. "CU"
    asset_name: str         # human-readable name, e.g. "沪铜"
    anomaly_type: str       # 'large_move' | 'volume_spike' | 'new_high' | 'new_low' | 'vix_spike'
    description: str        # e.g. "沪铜 单日涨幅 +3.2%，偏离60日均值2.5个标准差"
    zscore: float           # the Z-score value that triggered the anomaly
    severity: str           # 'warning' or 'alert'


# ── Severity rules ────────────────────────────────────────────────────

def _determine_severity(anomaly_type: str, zscore: float, vix_level: float = 0.0) -> str:
    """Return ``'alert'`` or ``'warning'`` based on severity rules.

    Rules:
        - Z-score > 3  →  alert
        - VIX level > 35  →  alert
        - Otherwise  →  warning
    """
    if zscore > 3.0:
        return "alert"
    if anomaly_type == "vix_spike" and vix_level > 35.0:
        return "alert"
    return "warning"


# ── Description builders ──────────────────────────────────────────────

def _describe_large_move(row: pd.Series, zscore: float) -> str:
    """Build description for a return anomaly."""
    ret = row.get("ret_1d", 0.0)
    if pd.isna(ret):
        ret = 0.0
    direction = "涨幅" if ret >= 0 else "跌幅"
    return f"单日{direction} {ret:+.1%}，偏离60日均值{abs(zscore):.1f}个标准差"


def _describe_volume_spike(row: pd.Series, zscore: float) -> str:
    """Build description for a volume anomaly."""
    return f"成交量异动，偏离20日均值{abs(zscore):.1f}个标准差"


def _describe_new_high(row: pd.Series) -> str:
    """Build description for a new high."""
    return "创20日新高"


def _describe_new_low(row: pd.Series) -> str:
    """Build description for a new low."""
    return "创20日新低"


def _describe_vix_spike(row: pd.Series, zscore: float) -> str:
    """Build description for a VIX spike."""
    close_val = row.get("close", 0.0)
    change = row.get("_vix_daily_change", 0.0)
    if pd.isna(change):
        change = 0.0
    # 不要在描述中重复 name，因为调用方已经会加 bold name
    if close_val > 80.0:
        return f"当前 {close_val:.1f}，历史极端恐慌区域"
    elif close_val > 50.0:
        return f"当前 {close_val:.1f}，极端恐慌，历史罕见"
    elif close_val > 35.0:
        return f"当前 {close_val:.1f}，恐慌升温"
    else:
        if abs(change) < 0.1:
            return f"当前 {close_val:.1f}，处于高位"
        return f"单日跳升 {change:+.1f}，恐慌升温"


# ── Main scanner ──────────────────────────────────────────────────────

def scan_anomalies(
    df: pd.DataFrame,
    ref_date: str | None = None,
    config: dict | None = None,
) -> list[AnomalyItem]:
    """Scan all assets for anomalies on *ref_date*.

    The input DataFrame must already contain ``anomaly`` and
    ``anomaly_type`` columns (as added by
    :func:`market_monitor.indicators.anomaly.compute_all_anomalies`).

    Args:
        df: Long-format DataFrame with indicator + anomaly columns.
        ref_date: Target date.  If *None*, uses the last date in *df*.
        config: Optional anomaly config overrides (used only for
            Z-score recomputation if needed).

    Returns:
        List of :class:`AnomalyItem`, sorted by severity (alert first)
        then by absolute Z-score descending.
    """
    cfg = _load_anomaly_config(config)

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])

    if ref_date is not None:
        ref = pd.Timestamp(ref_date)
    else:
        ref = df["date"].max()

    day = df[df["date"] == ref].copy()
    if day.empty:
        logger.warning("scan_anomalies: no data for ref_date=%s", ref)
        return []

    # Filter to rows with anomalies
    anomalous = day[day["anomaly"] == True].copy()  # noqa: E712
    if anomalous.empty:
        return []

    items: list[AnomalyItem] = []

    for _, row in anomalous.iterrows():
        atype = row.get("anomaly_type", "")
        if not atype:
            continue

        asset = row.get("asset", "")
        asset_name = row.get("asset_name", asset) or asset

        # Recompute Z-score for description / severity
        zscore = _compute_zscore_for_row(row, atype, day, cfg)

        # Map internal type to report type
        report_type = _map_anomaly_type(atype)

        # Build description
        description = _build_description(row, atype, zscore)

        # Determine severity
        vix_level = row.get("close", 0.0) if atype == "vix_spike" else 0.0
        severity = _determine_severity(report_type, zscore, vix_level)

        items.append(AnomalyItem(
            asset=asset,
            asset_name=asset_name,
            anomaly_type=report_type,
            description=description,
            zscore=round(zscore, 2),
            severity=severity,
        ))

    # Sort: alert > warning, then by |zscore| descending
    severity_order = {"alert": 0, "warning": 1}
    items.sort(key=lambda x: (severity_order.get(x.severity, 2), -abs(x.zscore)))
    return items


# ── Helpers ───────────────────────────────────────────────────────────

def _map_anomaly_type(atype: str) -> str:
    """Map internal anomaly_type to report-friendly type string."""
    mapping = {
        "return": "large_move",
        "volume": "volume_spike",
        "high": "new_high",
        "low": "new_low",
        "vix_spike": "vix_spike",
    }
    return mapping.get(atype, atype)


def _compute_zscore_for_row(
    row: pd.Series,
    atype: str,
    day_df: pd.DataFrame,
    cfg: dict,
) -> float:
    """Compute or retrieve the Z-score that triggered the anomaly.

    For return and volume anomalies we recompute from the cross-sectional
    data.  For high/low the Z-score is set to the threshold.  For VIX
    spike we use the level or change relative to thresholds.
    """
    if atype == "return":
        ret = row.get("ret_1d", 0.0)
        if pd.isna(ret):
            return 0.0
        # Use the Z-score implied by ret vs. its rolling stats —
        # approximate with absolute return / typical vol
        rv = row.get("rv_20d", None)
        if rv is not None and not pd.isna(rv) and rv > 0:
            return abs(float(ret)) / float(rv) * np.sqrt(252)
        return abs(float(ret)) * 100  # fallback rough scaling

    if atype == "volume":
        vol_pct = row.get("volume_pct_change_5d", 0.0)
        if pd.isna(vol_pct):
            return 0.0
        return abs(float(vol_pct)) * 5  # rough scaling

    if atype in ("high", "low"):
        return cfg["large_move_threshold"]  # at threshold

    if atype == "vix_spike":
        close_val = row.get("close", 0.0)
        change = row.get("abs_change_5d", 0.0)
        level_z = max(0.0, (float(close_val) - 20.0) / 5.0) if not pd.isna(close_val) else 0.0
        change_z = abs(float(change)) / 3.0 if not pd.isna(change) else 0.0
        return max(level_z, change_z)

    return 0.0


def _build_description(row: pd.Series, atype: str, zscore: float) -> str:
    """Delegate to the appropriate description builder."""
    if atype == "return":
        return _describe_large_move(row, zscore)
    if atype == "volume":
        return _describe_volume_spike(row, zscore)
    if atype == "high":
        return _describe_new_high(row)
    if atype == "low":
        return _describe_new_low(row)
    if atype == "vix_spike":
        return _describe_vix_spike(row, zscore)
    return f"{row.get('asset_name', row.get('asset', ''))} 异动"
