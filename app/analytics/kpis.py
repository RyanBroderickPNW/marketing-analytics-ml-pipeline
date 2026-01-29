"""
Core KPI calculations for marketing campaign analysis.

All functions operate on pandas DataFrames with standard column names
from the ppc_campaign_facts table.
"""
from __future__ import annotations

import pandas as pd


def compute_roas(df: pd.DataFrame) -> pd.Series:
    """Return on Ad Spend = revenue / spend."""
    return (df["revenue"] / df["spend"].replace({0: pd.NA})).fillna(0.0)


def compute_ctr(df: pd.DataFrame) -> pd.Series:
    """Click-Through Rate = clicks / impressions."""
    return (df["clicks"] / df["impressions"].replace({0: pd.NA})).fillna(0.0)


def compute_cpc(df: pd.DataFrame) -> pd.Series:
    """Cost Per Click = spend / clicks."""
    return (df["spend"] / df["clicks"].replace({0: pd.NA})).fillna(0.0)


def compute_cpa(df: pd.DataFrame) -> pd.Series:
    """Cost Per Acquisition = spend / conversions."""
    return (df["spend"] / df["conversions"].replace({0: pd.NA})).fillna(0.0)


def compute_conversion_rate(df: pd.DataFrame) -> pd.Series:
    """Conversion Rate = conversions / clicks."""
    return (df["conversions"] / df["clicks"].replace({0: pd.NA})).fillna(0.0)


def compute_revenue_per_conversion(df: pd.DataFrame) -> pd.Series:
    """Average revenue per conversion."""
    return (df["revenue"] / df["conversions"].replace({0: pd.NA})).fillna(0.0)


def summary_kpis(df: pd.DataFrame) -> dict:
    """
    Compute aggregate KPIs across an entire DataFrame.
    Returns a dict of top-level metrics.
    """
    total_spend = float(df["spend"].sum())
    total_revenue = float(df["revenue"].sum())
    total_clicks = int(df["clicks"].sum())
    total_impressions = int(df["impressions"].sum())
    total_conversions = float(df["conversions"].sum())

    return {
        "total_spend": total_spend,
        "total_revenue": total_revenue,
        "total_clicks": total_clicks,
        "total_impressions": total_impressions,
        "total_conversions": total_conversions,
        "roas": total_revenue / total_spend if total_spend > 0 else 0.0,
        "ctr": total_clicks / total_impressions if total_impressions > 0 else 0.0,
        "cpc": total_spend / total_clicks if total_clicks > 0 else 0.0,
        "cpa": total_spend / total_conversions if total_conversions > 0 else 0.0,
        "conversion_rate": total_conversions / total_clicks if total_clicks > 0 else 0.0,
        "revenue_per_conversion": total_revenue / total_conversions if total_conversions > 0 else 0.0,
    }


def platform_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate KPIs by platform.
    Returns a DataFrame with one row per platform.
    """
    g = df.groupby("platform", as_index=False).agg(
        spend=("spend", "sum"),
        revenue=("revenue", "sum"),
        clicks=("clicks", "sum"),
        impressions=("impressions", "sum"),
        conversions=("conversions", "sum"),
        campaigns=("campaign_id", "nunique"),
    )
    g["roas"] = compute_roas(g)
    g["ctr"] = compute_ctr(g)
    g["cpc"] = compute_cpc(g)
    g["cpa"] = compute_cpa(g)
    g["conversion_rate"] = compute_conversion_rate(g)
    return g.sort_values("revenue", ascending=False)


def daily_trend(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate KPIs by date for trend analysis.
    Returns a DataFrame with one row per date.
    """
    g = df.groupby("date", as_index=False).agg(
        spend=("spend", "sum"),
        revenue=("revenue", "sum"),
        clicks=("clicks", "sum"),
        impressions=("impressions", "sum"),
        conversions=("conversions", "sum"),
    )
    g["roas"] = compute_roas(g)
    g["ctr"] = compute_ctr(g)
    g["cpc"] = compute_cpc(g)
    return g.sort_values("date")


def top_campaigns(df: pd.DataFrame, n: int = 10, metric: str = "revenue") -> pd.DataFrame:
    """
    Return top N campaigns by a given metric.
    """
    g = df.groupby(["campaign_id", "platform"], as_index=False).agg(
        spend=("spend", "sum"),
        revenue=("revenue", "sum"),
        clicks=("clicks", "sum"),
        impressions=("impressions", "sum"),
        conversions=("conversions", "sum"),
    )
    g["roas"] = compute_roas(g)
    g["cpa"] = compute_cpa(g)
    return g.sort_values(metric, ascending=False).head(n)
