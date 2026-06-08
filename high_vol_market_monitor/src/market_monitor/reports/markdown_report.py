"""Markdown report helpers — formatting utilities for daily reports."""

from __future__ import annotations

import pandas as pd


def score_table(scores: dict[str, tuple[int, str]]) -> str:
    """Render a scoring table in markdown.

    Args:
        scores: ``{label: (score, interpretation)}`` mapping.

    Returns:
        Markdown table string.
    """
    lines = [
        "| 指标 | 分数 | 解读 |",
        "|---|---:|---|",
    ]
    for label, (score, interp) in scores.items():
        sign = "+" if score > 0 else ""
        lines.append(f"| {label} | {sign}{score} | {interp} |")
    return "\n".join(lines)


def asset_return_table(
    df: pd.DataFrame,
    date: str | pd.Timestamp,
    assets: list[str] | None = None,
    ret_col: str = "ret_1d",
    label_col: str = "asset_name",
) -> str:
    """Render a return table for selected assets on a given date.

    Args:
        df: Long-format DataFrame with indicator columns.
        date: Target date.
        assets: Subset of asset symbols. If *None*, use all.
        ret_col: Column to display (e.g. ``ret_1d``, ``ret_20d``).
        label_col: Column to use as display name.

    Returns:
        Markdown table string.
    """
    day = pd.to_datetime(date)
    sub = df[pd.to_datetime(df["date"]) == day].copy()
    if assets:
        sub = sub[sub["asset"].isin(assets)]

    if sub.empty:
        return "*无数据*"

    sub = sub.drop_duplicates(subset=["asset"])
    sub = sub.sort_values(ret_col, ascending=False, na_position="last")

    header_map = {"ret_1d": "日涨跌幅", "ret_5d": "5日涨跌幅", "ret_20d": "20日涨跌幅"}
    header_label = header_map.get(ret_col, ret_col)

    lines = [
        f"| 资产 | {header_label} |",
        "|---|---:|",
    ]
    for _, row in sub.iterrows():
        name = row.get(label_col, row["asset"]) or row["asset"]
        val = row.get(ret_col, 0.0)
        if pd.isna(val):
            lines.append(f"| {name} | N/A |")
        else:
            lines.append(f"| {name} | {val:+.2%} |")
    return "\n".join(lines)


def multi_timeframe_return_table(
    df: pd.DataFrame,
    date: str | pd.Timestamp,
    assets: list[str] | None = None,
    label_col: str = "asset_name",
    sort_col: str = "ret_1d",
) -> str:
    """Render a multi-timeframe return table (1D/5D/20D) for selected assets.

    Args:
        df: Long-format DataFrame with indicator columns (ret_1d, ret_5d, ret_20d).
        date: Target date.
        assets: Subset of asset symbols. If *None*, use all.
        label_col: Column to use as display name.
        sort_col: Column to sort by (default: ret_1d).

    Returns:
        Markdown table string with 1D/5D/20D columns.
    """
    day = pd.to_datetime(date)
    sub = df[pd.to_datetime(df["date"]) == day].copy()
    if assets:
        sub = sub[sub["asset"].isin(assets)]

    if sub.empty:
        return "*无数据*"

    sub = sub.drop_duplicates(subset=["asset"])
    if sort_col in sub.columns:
        sub = sub.sort_values(sort_col, ascending=False, na_position="last")

    def _fmt(val):
        if pd.isna(val):
            return "N/A"
        return f"{val:+.2%}"

    lines = [
        "| 资产 | 日涨跌 | 5日涨跌 | 20日涨跌 |",
        "|---|---:|---:|---:|",
    ]
    for _, row in sub.iterrows():
        name = row.get(label_col, row["asset"]) or row["asset"]
        v1 = _fmt(row.get("ret_1d"))
        v5 = _fmt(row.get("ret_5d"))
        v20 = _fmt(row.get("ret_20d"))
        lines.append(f"| {name} | {v1} | {v5} | {v20} |")
    return "\n".join(lines)


def section(title: str, body: str, level: int = 2) -> str:
    """Wrap body text in a markdown section."""
    prefix = "#" * level
    return f"{prefix} {title}\n\n{body}\n"
