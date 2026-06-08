"""Tests for report generation."""

from __future__ import annotations

from pathlib import Path

import pytest

from market_monitor.reports.daily_report import generate_daily_report
from market_monitor.reports.markdown_report import (
    asset_return_table,
    score_table,
    section,
)


class TestMarkdownReport:
    def test_score_table(self):
        scores = {
            "Risk Appetite": (1, "偏正面"),
            "Volatility": (-1, "偏负面"),
        }
        result = score_table(scores)
        assert "Risk Appetite" in result
        assert "+1" in result
        assert "-1" in result

    def test_section(self):
        result = section("Test Title", "Body text", level=2)
        assert "## Test Title" in result
        assert "Body text" in result


class TestDailyReport:
    def test_generate_report(self, mock_df, tmp_path):
        report_path = generate_daily_report(
            mock_df,
            ref_date="2024-06-15",
            output_dir=tmp_path,
        )
        assert report_path.exists()
        content = report_path.read_text(encoding="utf-8")
        assert "Daily High-Vol Asset Market Monitor" in content
        assert "Risk Appetite" in content
        assert "商品市场" in content
        assert "不构成投资建议" in content

    def test_report_has_all_sections(self, mock_df, tmp_path):
        report_path = generate_daily_report(mock_df, output_dir=tmp_path)
        content = report_path.read_text(encoding="utf-8")
        for section_title in [
            "今日市场主线",
            "核心评分表",
            "商品市场",
            "股市风险偏好",
            "波动率与期权状态",
            "跨资产一致性判断",
            "明日关注变量",
        ]:
            assert section_title in content, f"Missing section: {section_title}"
