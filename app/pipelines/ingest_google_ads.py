from __future__ import annotations

import pandas as pd
from google.ads.googleads.client import GoogleAdsClient

from app.connectors.google_ads import (
    fetch_campaign_daily_metrics,
    fetch_adgroup_daily_metrics,
)

def _upsert_df(conn, table: str, df: pd.DataFrame, customer_id: str, start_date: str, end_date: str) -> int:
    if df.empty:
        return 0

    conn.execute("BEGIN TRANSACTION;")
    conn.execute(
        f"DELETE FROM {table} WHERE customer_id = ? AND date BETWEEN ? AND ?;",
        [customer_id, start_date, end_date],
    )
    conn.register("df_view", df)
    conn.execute(f"INSERT INTO {table} SELECT * FROM df_view;")
    conn.execute("COMMIT;")
    return len(df)

def ingest_campaign_metrics(
    client: GoogleAdsClient, conn, customer_id: str, start_date: str, end_date: str
) -> dict:
    rows = list(fetch_campaign_daily_metrics(client, customer_id, start_date, end_date))
    df = pd.DataFrame(rows)
    if df.empty:
        return {"inserted": 0}

    df = df[[
        "date", "customer_id", "campaign_id", "campaign_name",
        "impressions", "clicks", "cost_micros", "conversions", "conversion_value"
    ]]

    inserted = _upsert_df(conn, "daily_campaign_metrics", df, customer_id, start_date, end_date)
    return {"inserted": inserted}

def ingest_adgroup_metrics(
    client: GoogleAdsClient, conn, customer_id: str, start_date: str, end_date: str
) -> dict:
    rows = list(fetch_adgroup_daily_metrics(client, customer_id, start_date, end_date))
    df = pd.DataFrame(rows)
    if df.empty:
        return {"inserted": 0}

    df = df[[
        "date", "customer_id", "campaign_id", "campaign_name",
        "ad_group_id", "ad_group_name",
        "impressions", "clicks", "cost_micros", "conversions", "conversion_value"
    ]]

    inserted = _upsert_df(conn, "daily_ad_group_metrics", df, customer_id, start_date, end_date)
    return {"inserted": inserted}
