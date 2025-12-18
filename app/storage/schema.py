# --- Existing tables (keep) ---
CREATE_DAILY_CAMPAIGN_METRICS = """
CREATE TABLE IF NOT EXISTS daily_campaign_metrics (
  date DATE,
  customer_id VARCHAR,
  campaign_id VARCHAR,
  campaign_name VARCHAR,
  impressions BIGINT,
  clicks BIGINT,
  cost_micros BIGINT,
  conversions DOUBLE,
  conversion_value DOUBLE,
  PRIMARY KEY(date, customer_id, campaign_id)
);
"""

CREATE_DAILY_ADGROUP_METRICS = """
CREATE TABLE IF NOT EXISTS daily_ad_group_metrics (
  date DATE,
  customer_id VARCHAR,
  campaign_id VARCHAR,
  campaign_name VARCHAR,
  ad_group_id VARCHAR,
  ad_group_name VARCHAR,
  impressions BIGINT,
  clicks BIGINT,
  cost_micros BIGINT,
  conversions DOUBLE,
  conversion_value DOUBLE,
  PRIMARY KEY(date, customer_id, ad_group_id)
);
"""

# --- New: PPC replay dataset table ---
CREATE_PPC_FACTS = """
CREATE TABLE IF NOT EXISTS ppc_campaign_facts (
  date DATE,
  campaign_id VARCHAR,
  platform VARCHAR,
  content_type VARCHAR,
  target_age VARCHAR,
  target_gender VARCHAR,
  region VARCHAR,
  duration_days INTEGER,

  budget DOUBLE,
  spend DOUBLE,
  impressions BIGINT,
  clicks BIGINT,
  conversions DOUBLE,
  revenue DOUBLE,

  ctr DOUBLE,
  cpc DOUBLE,
  cpa DOUBLE,
  conversion_rate DOUBLE,
  roas DOUBLE,

  -- A stable composite key for idempotent reloads
  PRIMARY KEY(date, campaign_id, platform, content_type, target_age, target_gender, region)
);
"""
