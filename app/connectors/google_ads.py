from __future__ import annotations

from typing import Dict, Iterator
from google.ads.googleads.client import GoogleAdsClient

GAQL_CAMPAIGN_DAILY = """
SELECT
  segments.date,
  customer.id,
  campaign.id,
  campaign.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.conversions,
  metrics.conversions_value
FROM campaign
WHERE segments.date BETWEEN '{start_date}' AND '{end_date}'
"""

GAQL_ADGROUP_DAILY = """
SELECT
  segments.date,
  customer.id,
  campaign.id,
  campaign.name,
  ad_group.id,
  ad_group.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros,
  metrics.conversions,
  metrics.conversions_value
FROM ad_group
WHERE segments.date BETWEEN '{start_date}' AND '{end_date}'
"""

def _stream_query(client: GoogleAdsClient, customer_id: str, query: str):
    ga_service = client.get_service("GoogleAdsService")
    return ga_service.search_stream(customer_id=customer_id, query=query)

def fetch_campaign_daily_metrics(
    client: GoogleAdsClient, customer_id: str, start_date: str, end_date: str
) -> Iterator[Dict]:
    query = GAQL_CAMPAIGN_DAILY.format(start_date=start_date, end_date=end_date)
    for batch in _stream_query(client, customer_id, query):
        for row in batch.results:
            yield {
                "date": str(row.segments.date),
                "customer_id": str(row.customer.id),
                "campaign_id": str(row.campaign.id),
                "campaign_name": row.campaign.name,
                "impressions": int(row.metrics.impressions or 0),
                "clicks": int(row.metrics.clicks or 0),
                "cost_micros": int(row.metrics.cost_micros or 0),
                "conversions": float(row.metrics.conversions or 0.0),
                "conversion_value": float(row.metrics.conversions_value or 0.0),
            }

def fetch_adgroup_daily_metrics(
    client: GoogleAdsClient, customer_id: str, start_date: str, end_date: str
) -> Iterator[Dict]:
    query = GAQL_ADGROUP_DAILY.format(start_date=start_date, end_date=end_date)
    for batch in _stream_query(client, customer_id, query):
        for row in batch.results:
            yield {
                "date": str(row.segments.date),
                "customer_id": str(row.customer.id),
                "campaign_id": str(row.campaign.id),
                "campaign_name": row.campaign.name,
                "ad_group_id": str(row.ad_group.id),
                "ad_group_name": row.ad_group.name,
                "impressions": int(row.metrics.impressions or 0),
                "clicks": int(row.metrics.clicks or 0),
                "cost_micros": int(row.metrics.cost_micros or 0),
                "conversions": float(row.metrics.conversions or 0.0),
                "conversion_value": float(row.metrics.conversions_value or 0.0),
            }
