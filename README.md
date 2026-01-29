# Marketing Analytics ML Pipeline

**End-to-end marketing performance analysis and budget optimization system.**

Ingests paid media campaign data, computes performance KPIs, generates risk-adjusted budget allocation recommendations, and produces visual reports — all from a single command.

```
python demo.py
```

---

## What It Does

| Capability | Description |
|------------|-------------|
| **Data Ingestion** | Loads PPC campaign data (CSV/Excel) into DuckDB with validation and idempotent upserts |
| **Performance Metrics** | Computes ROAS, CTR, CPC, CPA, conversion rates by platform, campaign, and time period |
| **Budget Optimizer** | Allocates budget proportional to risk-adjusted ROAS with min/max guardrails |
| **Backtesting** | Validates allocation strategies against historical data with no lookahead bias |
| **Visual Reports** | Generates self-contained HTML reports with charts |
| **REST API** | Flask endpoints for ingestion, metrics queries, and budget recommendations |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Flask API                               │
│   /ingest/replay/ppc    /metrics/ppc    /recommend/budgets      │
└──────────┬──────────────────┬───────────────────┬───────────────┘
           │                  │                   │
    ┌──────▼──────┐   ┌──────▼──────┐   ┌────────▼────────┐
    │  Pipelines  │   │    KPIs     │   │ Budget Optimizer │
    │  (ingest)   │   │  (analyze)  │   │  (recommend)     │
    └──────┬──────┘   └──────┬──────┘   └────────┬────────┘
           │                  │                   │
    ┌──────▼──────────────────▼───────────────────▼───────────┐
    │                     DuckDB                               │
    │              ppc_campaign_facts                           │
    │         daily_campaign_metrics                            │
    │         daily_ad_group_metrics                            │
    └──────────────────────────────────────────────────────────┘
           │
    ┌──────▼──────────────────────────────────────────────────┐
    │                  Report Generator                        │
    │   Charts (matplotlib) → HTML Report (self-contained)     │
    └──────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites
- Python 3.10+

### Install
```bash
python -m venv .venv

# Windows
.\.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### Run the Demo
```bash
python demo.py
```

This will:
1. Initialize the DuckDB database
2. Ingest the sample PPC dataset
3. Compute KPIs and print a summary
4. Generate a visual HTML report with 6 charts
5. Open the report in your browser

---

## Report Output

The generated report includes:

- **KPI Dashboard** — Total spend, revenue, ROAS, clicks, conversions, CPA, CTR, conversion rate
- **ROAS Over Time** — Daily trend with mean line
- **Daily Spend vs Revenue** — Filled area comparison
- **Platform Comparison** — Revenue, spend, and ROAS by platform (horizontal bar charts)
- **Spend vs Revenue Scatter** — Campaign efficiency with break-even line
- **Conversion Funnel** — Impressions → Clicks → Conversions with stage rates
- **Budget Allocation** — Risk-adjusted recommendation pie chart
- **Top Campaigns Table** — Ranked by revenue with full KPIs
- **Platform Summary Table** — Aggregated performance by platform

---

## API Endpoints

Start the server:
```bash
python -m app.api
```

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/db/tables` | List database tables |
| `POST` | `/ingest/replay/ppc?file=<path>` | Ingest PPC data from CSV/Excel |
| `GET` | `/metrics/ppc?start=YYYY-MM-DD&end=YYYY-MM-DD` | Query performance metrics |
| `GET` | `/recommend/budgets?date=YYYY-MM-DD&total_budget=10000` | Get budget recommendations |

### Example: Get Budget Recommendations
```bash
curl "http://localhost:8000/recommend/budgets?date=2024-06-15&total_budget=10000&lookback_days=30"
```

---

## Budget Optimization Logic

The optimizer allocates budget proportional to **risk-adjusted ROAS**:

```
score = mean_ROAS - (0.25 × std_ROAS)
```

This penalizes volatile campaigns — a campaign averaging 3.0 ROAS but swinging between 0.5 and 5.5 gets a lower allocation than one consistently delivering 2.5.

**Guardrails:**
- Minimum click and conversion thresholds filter out low-data segments
- Max share cap (25%) prevents over-concentration
- Min share floor (2%) ensures diversification

**Backtesting:** `scripts/backtest_budget_strategies.py` compares mean ROAS vs. risk-adjusted ROAS allocation strategies using historical data with proper train/test separation (no lookahead).

---

## Project Structure

```
├── app/
│   ├── api.py                          # Flask API server
│   ├── config.py                       # Configuration
│   ├── analytics/
│   │   ├── kpis.py                     # KPI computation functions
│   │   └── budget_optimizer.py         # Risk-adjusted budget allocation
│   ├── connectors/
│   │   └── google_ads.py               # Google Ads API connector
│   ├── pipelines/
│   │   ├── ingest_ppc_replay.py        # Sample data ingestion
│   │   └── ingest_google_ads.py        # Google Ads ingestion pipeline
│   └── storage/
│       ├── db.py                       # DuckDB connection management
│       └── schema.py                   # Table definitions
├── scripts/
│   ├── generate_report.py              # HTML report with charts
│   ├── backtest_budget_strategies.py   # Offline strategy backtesting
│   └── init_db.py                      # Database initialization
├── tests/
│   └── test_kpis.py                    # KPI function tests
├── data/
│   └── archive/
│       └── ppc_campaign_performance_data.xlsx
├── demo.py                             # One-command demo
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| API | Flask | Lightweight, production-style service boundaries |
| Database | DuckDB | Embedded analytical DB, columnar storage, no server required |
| Data Processing | Pandas | DataFrame operations, type coercion, aggregation |
| Visualization | Matplotlib | Chart generation for reports |
| Google Ads | google-ads SDK | Production connector with GAQL streaming queries |
| Testing | pytest | Standard Python testing framework |

---

## Key Design Decisions

**DuckDB over PostgreSQL/SQLite:** Columnar storage optimized for analytical queries (aggregations, window functions) without requiring a separate database server.

**Risk-adjusted ROAS over raw ROAS:** Naive ROAS-based allocation chases volatile performers. Penalizing standard deviation produces more stable budget distribution.

**Idempotent ingestion:** The pipeline deletes and re-inserts by date range, making re-runs safe. No duplicate data on repeated ingestion.

**No lookahead in backtesting:** Budget decisions on day T use only data through day T-1. Standard for evaluating any decision system intended for production.
