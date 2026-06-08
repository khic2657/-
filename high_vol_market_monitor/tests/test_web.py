"""Tests for the web dashboard module.

Uses Flask's test client to verify all routes and API endpoints
return correct status codes and expected content.
"""

from __future__ import annotations

import pytest

from market_monitor.web.app import create_app


@pytest.fixture(scope="module")
def app():
    """Create a Flask test app using mock data."""
    app = create_app()
    app.config["TESTING"] = True
    return app


@pytest.fixture(scope="module")
def client(app):
    """Flask test client."""
    return app.test_client()


# ── Page routes ────────────────────────────────────────────────────

class TestPageRoutes:
    """Test that all page routes return 200 with HTML content."""

    def test_dashboard(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert b"HV" in resp.data  # nav logo
        assert b"gauge-risk" in resp.data  # ECharts gauge div

    def test_daily_default(self, client):
        resp = client.get("/daily")
        assert resp.status_code == 200
        assert b"Daily High-Vol Asset Monitor" in resp.data

    def test_daily_specific_date(self, client):
        dates = client.get("/api/dates").get_json()["dates"]
        if dates:
            resp = client.get(f"/daily/{dates[0]}")
            assert resp.status_code == 200

    def test_scores(self, client):
        resp = client.get("/scores")
        assert resp.status_code == 200
        assert b"score-trend-chart" in resp.data

    def test_asset_detail(self, client):
        resp = client.get("/asset/AU")
        assert resp.status_code == 200
        assert b"candlestick-chart" in resp.data

    def test_asset_not_found_still_returns_200(self, client):
        """Asset detail renders a placeholder for unknown symbols."""
        resp = client.get("/asset/NONEXISTENT")
        assert resp.status_code == 200


# ── API endpoints ──────────────────────────────────────────────────

class TestAPIEndpoints:
    """Test JSON API endpoints."""

    def test_api_dates(self, client):
        resp = client.get("/api/dates")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "dates" in data
        assert len(data["dates"]) > 0

    def test_api_dashboard(self, client):
        dates = client.get("/api/dates").get_json()["dates"]
        if dates:
            resp = client.get(f"/api/dashboard/{dates[0]}")
            assert resp.status_code == 200
            data = resp.get_json()
            assert "scores" in data
            assert "narrative" in data

    def test_api_dashboard_invalid_date(self, client):
        resp = client.get("/api/dashboard/invalid-date")
        assert resp.status_code == 400

    def test_api_scores(self, client):
        resp = client.get("/api/scores?days=30")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "dates" in data
        assert "risk_appetite" in data

    def test_api_scores_all(self, client):
        resp = client.get("/api/scores?days=0")
        assert resp.status_code == 200

    def test_api_asset(self, client):
        resp = client.get("/api/asset/AU?days=30")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "dates" in data
        assert "close" in data
        assert len(data["dates"]) > 0

    def test_api_asset_not_found(self, client):
        resp = client.get("/api/asset/NONEXISTENT")
        assert resp.status_code == 404

    def test_api_heatmap(self, client):
        dates = client.get("/api/dates").get_json()["dates"]
        if dates:
            resp = client.get(f"/api/heatmap/{dates[0]}")
            assert resp.status_code == 200
            data = resp.get_json()
            assert "sectors" in data

    def test_api_assets(self, client):
        resp = client.get("/api/assets")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "assets" in data
        assert len(data["assets"]) > 0
        # Each asset should have at least 'asset' key
        assert "asset" in data["assets"][0]


# ── Static files ───────────────────────────────────────────────────

class TestStaticFiles:
    """Test that static assets are served correctly."""

    def test_css(self, client):
        resp = client.get("/static/css/dashboard.css")
        assert resp.status_code == 200
        assert b"top-nav" in resp.data

    def test_js_dashboard(self, client):
        resp = client.get("/static/js/dashboard.js")
        assert resp.status_code == 200
        assert b"fetchJSON" in resp.data

    def test_js_charts(self, client):
        resp = client.get("/static/js/charts.js")
        assert resp.status_code == 200
        assert b"createGaugeChart" in resp.data


# ── Helpers ────────────────────────────────────────────────────────

class TestHelpers:
    """Test the helper functions."""

    def test_build_dashboard_context(self, app):
        from market_monitor.web.helpers import build_dashboard_context

        ind_df = app.config["IND_DF"]
        ctx = build_dashboard_context(ind_df)
        assert "date_str" in ctx
        assert "scores" in ctx
        assert "narrative" in ctx
        assert "heatmap_data" in ctx

    def test_context_to_json(self, app):
        from market_monitor.web.helpers import build_dashboard_context, context_to_json

        ind_df = app.config["IND_DF"]
        ctx = build_dashboard_context(ind_df)
        json_ctx = context_to_json(ctx)
        assert "metrics" not in json_ctx
        assert "scores_obj" not in json_ctx
        assert "date_str" in json_ctx
