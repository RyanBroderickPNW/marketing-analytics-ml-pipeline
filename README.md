# Marketing Analytics ML Pipeline (Flask + DuckDB + Budget Decisioning)

This repository demonstrates an end-to-end Machine Learning Engineering workflow for paid media optimization:
- API-driven ingestion of marketing performance data (replay dataset for reproducibility)
- Local analytics storage in DuckDB
- Monitoring endpoints for ROAS/spend efficiency visibility
- Automated budget allocation recommendations by campaign and platform

## Why this project (job alignment)
This system is designed to mirror real responsibilities in performance marketing ML:
- **Automated data collection & normalization** (ingestion pipeline)
- **Monitoring + decisioning** for ad performance (metrics + budget recommender)
- **Business metrics** incorporated directly into logic (ROAS, spend, revenue, conversions)
- **Production-style service boundaries** (Flask API + modular pipelines)

## Architecture
**Core components**
- `app/api.py`: Flask service exposing ingestion, metrics, and recommendation endpoints
- `app/storage/`: DuckDB connection + schema creation
- `app/pipelines/`: ingestion pipelines (replay PPC dataset, Google Ads connector scaffold)
- `app/analytics/`: KPI functions + budget optimization logic

**Data flow**
1. Ingest data into DuckDB (`ppc_campaign_facts`)
2. Query monitoring rollups (`/metrics/ppc`)
3. Generate budget recommendations (`/recommend/budgets`)

## Quickstart

### Prerequisites
- Python installed
- Windows PowerShell (commands below assume PowerShell)

### Install
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install openpyxl
