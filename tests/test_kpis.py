"""Tests for KPI calculation functions."""
import pandas as pd
import pytest

from app.analytics.kpis import (
    compute_roas,
    compute_ctr,
    compute_cpc,
    compute_cpa,
    compute_conversion_rate,
    summary_kpis,
    platform_summary,
    top_campaigns,
)


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "campaign_id": ["C001", "C001", "C002", "C002"],
        "platform": ["google", "google", "facebook", "facebook"],
        "date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-01", "2024-01-02"]),
        "spend": [100.0, 200.0, 150.0, 50.0],
        "revenue": [300.0, 400.0, 100.0, 75.0],
        "clicks": [50, 80, 60, 20],
        "impressions": [1000, 2000, 1500, 500],
        "conversions": [5.0, 10.0, 3.0, 2.0],
    })


class TestComputeRoas:
    def test_basic(self, sample_df):
        roas = compute_roas(sample_df)
        assert roas.iloc[0] == pytest.approx(3.0)  # 300 / 100

    def test_zero_spend(self):
        df = pd.DataFrame({"spend": [0.0], "revenue": [100.0]})
        roas = compute_roas(df)
        assert roas.iloc[0] == 0.0


class TestComputeCtr:
    def test_basic(self, sample_df):
        ctr = compute_ctr(sample_df)
        assert ctr.iloc[0] == pytest.approx(0.05)  # 50 / 1000

    def test_zero_impressions(self):
        df = pd.DataFrame({"clicks": [10], "impressions": [0]})
        ctr = compute_ctr(df)
        assert ctr.iloc[0] == 0.0


class TestComputeCpc:
    def test_basic(self, sample_df):
        cpc = compute_cpc(sample_df)
        assert cpc.iloc[0] == pytest.approx(2.0)  # 100 / 50


class TestComputeCpa:
    def test_basic(self, sample_df):
        cpa = compute_cpa(sample_df)
        assert cpa.iloc[0] == pytest.approx(20.0)  # 100 / 5


class TestConversionRate:
    def test_basic(self, sample_df):
        cr = compute_conversion_rate(sample_df)
        assert cr.iloc[0] == pytest.approx(0.1)  # 5 / 50


class TestSummaryKpis:
    def test_totals(self, sample_df):
        kpis = summary_kpis(sample_df)
        assert kpis["total_spend"] == 500.0
        assert kpis["total_revenue"] == 875.0
        assert kpis["roas"] == pytest.approx(1.75)  # 875 / 500
        assert kpis["total_clicks"] == 210
        assert kpis["total_conversions"] == 20.0

    def test_empty_df(self):
        df = pd.DataFrame({
            "spend": [], "revenue": [], "clicks": [],
            "impressions": [], "conversions": [],
        })
        kpis = summary_kpis(df)
        assert kpis["total_spend"] == 0.0
        assert kpis["roas"] == 0.0


class TestPlatformSummary:
    def test_groups_by_platform(self, sample_df):
        result = platform_summary(sample_df)
        assert len(result) == 2
        assert set(result["platform"]) == {"google", "facebook"}

    def test_google_totals(self, sample_df):
        result = platform_summary(sample_df)
        google = result[result["platform"] == "google"].iloc[0]
        assert google["spend"] == 300.0
        assert google["revenue"] == 700.0


class TestTopCampaigns:
    def test_returns_correct_count(self, sample_df):
        result = top_campaigns(sample_df, n=1)
        assert len(result) == 1

    def test_top_by_revenue(self, sample_df):
        result = top_campaigns(sample_df, n=1, metric="revenue")
        assert result.iloc[0]["campaign_id"] == "C001"
