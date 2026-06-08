"""Score history tracking system.

Stores daily scores over time and provides trend analysis capabilities
such as consecutive-day counts, rolling averages, and regime detection.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from market_monitor.utils.logger import get_logger

if TYPE_CHECKING:
    from market_monitor.analysis.market_snapshot import DailyScores

logger = get_logger(__name__)

# Column names used internally and in the parquet file
_DATE_COL = "date"
_SCORE_COLS = ["risk_appetite", "commodity_cycle", "equity_sentiment", "volatility_stress"]
_SCORE_CN = {
    "risk_appetite": "Risk Appetite",
    "commodity_cycle": "Commodity Cycle",
    "equity_sentiment": "Equity Sentiment",
    "volatility_stress": "Volatility Stress",
}
_REGIME_LABELS = {
    "risk_appetite": ("Risk-on", "Risk-off"),
    "equity_sentiment": ("Bullish", "Bearish"),
    "commodity_cycle": ("强周期", "弱周期"),
    "volatility_stress": ("高压", "低压"),
}


class ScoreHistory:
    """In-memory store for historical daily scores backed by a DataFrame.

    The DataFrame always has columns: ``date``, ``risk_appetite``,
    ``commodity_cycle``, ``equity_sentiment``, ``volatility_stress``.
    """

    def __init__(self, df: pd.DataFrame | None = None) -> None:
        if df is not None and not df.empty:
            self._df = df.copy()
            self._df[_DATE_COL] = pd.to_datetime(self._df[_DATE_COL])
            self._df = self._df.sort_values(_DATE_COL).reset_index(drop=True)
        else:
            self._df = pd.DataFrame(columns=[_DATE_COL, *_SCORE_COLS])

    # ── Properties ────────────────────────────────────────────────────

    @property
    def df(self) -> pd.DataFrame:
        """Return a copy of the internal DataFrame."""
        return self._df.copy()

    @property
    def dates(self) -> pd.DatetimeIndex:
        return pd.DatetimeIndex(self._df[_DATE_COL])

    @property
    def length(self) -> int:
        return len(self._df)

    # ── Mutation ──────────────────────────────────────────────────────

    def append(self, scores: DailyScores) -> None:
        """Append a single day's scores to the history.

        If the date already exists, the row is replaced (idempotent).
        """
        new_row = pd.DataFrame([{
            _DATE_COL: pd.Timestamp(scores.date),
            "risk_appetite": scores.risk_appetite,
            "commodity_cycle": scores.commodity_cycle,
            "equity_sentiment": scores.equity_sentiment,
            "volatility_stress": scores.volatility_stress,
        }])

        # Drop existing row for the same date (idempotent upsert)
        self._df = self._df[self._df[_DATE_COL] != pd.Timestamp(scores.date)]
        if self._df.empty:
            self._df = new_row
        else:
            self._df = pd.concat([self._df, new_row], ignore_index=True)
        self._df = self._df.sort_values(_DATE_COL).reset_index(drop=True)

    # ── Persistence ───────────────────────────────────────────────────

    def save(self, path: str | Path) -> None:
        """Save history to a parquet file."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        self._df.to_parquet(p, index=False)
        logger.info("Score history saved to %s (%d rows)", p, len(self._df))

    @classmethod
    def load(cls, path: str | Path) -> ScoreHistory:
        """Load history from a parquet file.

        Returns an empty ``ScoreHistory`` if the file does not exist.
        """
        p = Path(path)
        if not p.exists():
            logger.info("No score history file at %s, returning empty history", p)
            return cls()
        df = pd.read_parquet(p)
        logger.info("Score history loaded from %s (%d rows)", p, len(df))
        return cls(df)

    # ── Queries ───────────────────────────────────────────────────────

    def get_recent(self, n: int = 5) -> pd.DataFrame:
        """Return the most recent *n* rows as a DataFrame."""
        return self._df.tail(n).copy()

    def _col_series(self, col: str) -> pd.Series:
        """Return a typed Series for a score column."""
        return self._df[col].astype(int)

    # ── Trend analysis ────────────────────────────────────────────────

    def get_trend_summary(self, scores: DailyScores) -> str:
        """Generate a Chinese-language trend analysis for the given scores.

        The analysis covers:
        1. Consecutive days above / below threshold
        2. Trend change (decay / acceleration)
        3. Weekly average
        4. Monthly extreme values
        5. Regime switch detection

        Args:
            scores: The latest day's scores (must already be appended or
                    present in history for accurate analysis).

        Returns:
            Multi-line Chinese text with bullet points.
        """
        # Ensure the latest scores are in the history for analysis
        # Make a temporary copy if scores not yet appended
        df = self._df.copy()
        score_date = pd.Timestamp(scores.date)
        if score_date not in df[_DATE_COL].values:
            # Temporarily include the current scores
            new_row = pd.DataFrame([{
                _DATE_COL: score_date,
                "risk_appetite": scores.risk_appetite,
                "commodity_cycle": scores.commodity_cycle,
                "equity_sentiment": scores.equity_sentiment,
                "volatility_stress": scores.volatility_stress,
            }])
            if df.empty:
                df = new_row
            else:
                df = pd.concat([df, new_row], ignore_index=True)
            df = df.sort_values(_DATE_COL).reset_index(drop=True)

        lines: list[str] = []

        for col in _SCORE_COLS:
            series = df[col].astype(int)
            cn = _SCORE_CN[col]
            pos_label, neg_label = _REGIME_LABELS[col]
            current_val = int(series.iloc[-1])

            # 1. Consecutive days >= 1 or <= -1
            consec_pos = self._count_consecutive_from_end(series, threshold=1, direction="ge")
            consec_neg = self._count_consecutive_from_end(series, threshold=-1, direction="le")

            if consec_pos >= 2:
                lines.append(f"- {cn} 连续 {consec_pos} 天 >= +1")
            elif consec_neg >= 2:
                lines.append(f"- {cn} 连续 {consec_neg} 天 <= -1")

            # 2. Trend change (compare last 5 days start vs end)
            recent = df.tail(5)
            if len(recent) >= 3:
                first_val = int(recent[col].iloc[0])
                last_val = int(recent[col].iloc[-1])
                delta = last_val - first_val
                if delta >= 2:
                    lines.append(f"- {cn} 近期从 {first_val:+d} 升至 {last_val:+d}，趋势上行")
                elif delta <= -2:
                    lines.append(f"- {cn} 近期从 {first_val:+d} 衰减到 {last_val:+d}，趋势下行")

            # 3. Weekly average (last 7 days)
            week_data = df.tail(7)
            if len(week_data) >= 3:
                week_mean = week_data[col].astype(float).mean()
                lines.append(f"- {cn} 近一周均值 {week_mean:+.1f}")

            # 4. Monthly extremes
            month_data = df[df[_DATE_COL] >= df[_DATE_COL].max() - pd.Timedelta(days=30)]
            if len(month_data) >= 3:
                month_min = int(month_data[col].min())
                month_max = int(month_data[col].max())
                lines.append(f"- {cn} 近30天极值: 最低 {month_min:+d}，最高 {month_max:+d}")

            # 5. Regime switch detection
            if consec_neg >= 3:
                # Check if previous stretch was positive
                start_idx = len(series) - consec_neg
                if start_idx > 0 and int(series.iloc[start_idx - 1]) >= 1:
                    lines.append(
                        f"- {cn} 从 {pos_label} 切换到 {neg_label}（连续 {consec_neg} 天 <= -1）"
                    )
            elif consec_pos >= 3:
                start_idx = len(series) - consec_pos
                if start_idx > 0 and int(series.iloc[start_idx - 1]) <= -1:
                    lines.append(
                        f"- {cn} 从 {neg_label} 切换到 {pos_label}（连续 {consec_pos} 天 >= +1）"
                    )

        if not lines:
            lines.append("- 数据不足，暂无趋势分析")

        return "\n".join(lines)

    # ── Helpers for report section ────────────────────────────────────

    def get_trend_direction(self, col: str, window: int = 5) -> str:
        """Determine the trend direction for a score column.

        Returns:
            "上升" / "下降" / "稳定"
        """
        recent = self._df.tail(window)
        if len(recent) < 2:
            return "稳定"
        first_val = float(recent[col].iloc[0])
        last_val = float(recent[col].iloc[-1])
        delta = last_val - first_val
        if delta >= 1.5:
            return "上升"
        elif delta <= -1.5:
            return "下降"
        return "稳定"

    def get_consecutive_regime_days(self, col: str) -> tuple[str, int]:
        """Return (regime_label, consecutive_days) for a score column.

        regime_label is one of: the positive label, the negative label,
        or "中性" if the current streak is 0.
        """
        series = self._df[col].astype(int)
        if series.empty:
            return ("中性", 0)

        current = int(series.iloc[-1])
        pos_label, neg_label = _REGIME_LABELS[col]

        if current >= 1:
            days = self._count_consecutive_from_end(series, threshold=1, direction="ge")
            return (pos_label, days)
        elif current <= -1:
            days = self._count_consecutive_from_end(series, threshold=-1, direction="le")
            return (neg_label, days)
        else:
            days = self._count_consecutive_from_end(series, threshold=0, direction="eq")
            return ("中性", days)

    def format_score_trend_table(self, n: int = 5) -> str:
        """Format recent *n* days of scores as a markdown table.

        Columns: date, risk_appetite, commodity_cycle, equity_sentiment,
        volatility_stress.
        """
        recent = self.get_recent(n)
        if recent.empty:
            return "*无历史评分数据*"

        lines = [
            "| 日期 | Risk Appetite | Commodity Cycle | Equity Sentiment | Volatility Stress |",
            "|---|---:|---:|---:|---:|",
        ]
        for _, row in recent.iterrows():
            date_str = pd.Timestamp(row[_DATE_COL]).strftime("%Y-%m-%d")
            vals = " | ".join(f"{int(row[c]):+d}" for c in _SCORE_COLS)
            lines.append(f"| {date_str} | {vals} |")
        return "\n".join(lines)

    def format_trend_section(self, n: int = 5) -> str:
        """Build the complete '评分趋势' section for the daily report.

        Includes:
        - Score trend table (recent n days)
        - Trend direction per dimension
        - Consecutive regime days
        """
        parts: list[str] = []

        # Table of recent scores
        parts.append("### 近期评分变化\n")
        parts.append(self.format_score_trend_table(n))
        parts.append("")

        # Trend direction and regime info
        parts.append("### 趋势判断\n")
        parts.append("| 维度 | 趋势 | 当前状态 | 连续天数 |")
        parts.append("|---|---|---|---:|")
        for col in _SCORE_COLS:
            cn = _SCORE_CN[col]
            direction = self.get_trend_direction(col)
            regime, days = self.get_consecutive_regime_days(col)
            parts.append(f"| {cn} | {direction} | {regime} | {days} |")
        parts.append("")

        return "\n".join(parts)

    # ── Internal helpers ──────────────────────────────────────────────

    @staticmethod
    def _count_consecutive_from_end(
        series: pd.Series,
        threshold: int,
        direction: str = "ge",
    ) -> int:
        """Count consecutive days from the end of *series* that satisfy a condition.

        Args:
            series: Numeric score series.
            threshold: The comparison value.
            direction: ``"ge"`` for >=, ``"le"`` for <=, ``"eq"`` for ==.

        Returns:
            Number of consecutive matching days from the tail.
        """
        count = 0
        for val in reversed(series.values):
            v = int(val)
            if direction == "ge" and v >= threshold:
                count += 1
            elif direction == "le" and v <= threshold:
                count += 1
            elif direction == "eq" and v == threshold:
                count += 1
            else:
                break
        return count
