"""
One-command demo: ingest sample data, run analysis, generate visual report.

Usage:
    python demo.py

This will:
    1. Initialize DuckDB and create tables
    2. Ingest the sample PPC dataset
    3. Run budget optimization
    4. Generate an HTML report with charts
    5. Open the report in your browser
"""
import os
import sys
import webbrowser

import duckdb

from app.storage.db import get_conn, init_db
from app.pipelines.ingest_ppc_replay import ingest_ppc_file
from app.analytics.kpis import summary_kpis


def main():
    db_path = os.getenv("DB_PATH", "data.duckdb")
    data_file = os.path.join("data", "archive", "ppc_campaign_performance_data.xlsx")

    print("=" * 60)
    print("  Marketing Analytics ML Pipeline - Demo")
    print("=" * 60)

    # Step 1: Initialize database
    print("\n[1/4] Initializing database...")
    conn = get_conn(db_path)
    init_db(conn)
    print(f"  Database: {db_path}")

    # Step 2: Ingest sample data
    print("\n[2/4] Ingesting sample PPC data...")
    if not os.path.exists(data_file):
        print(f"  ERROR: Sample data not found at {data_file}")
        sys.exit(1)

    result = ingest_ppc_file(conn, data_file)
    if "error" in result:
        print(f"  ERROR: {result['error']}")
        sys.exit(1)
    print(f"  Ingested {result['inserted']:,} records ({result['min_date']} to {result['max_date']})")

    # Step 3: Show KPI summary
    print("\n[3/4] Computing KPIs...")
    df = conn.execute("SELECT * FROM ppc_campaign_facts").fetchdf()
    kpis = summary_kpis(df)
    print(f"  Total Spend:    ${kpis['total_spend']:>12,.2f}")
    print(f"  Total Revenue:  ${kpis['total_revenue']:>12,.2f}")
    print(f"  ROAS:            {kpis['roas']:>12.2f}x")
    print(f"  Total Clicks:    {kpis['total_clicks']:>12,}")
    print(f"  Conversions:     {kpis['total_conversions']:>12,.0f}")
    print(f"  CPA:            ${kpis['cpa']:>12,.2f}")
    print(f"  Conv Rate:       {kpis['conversion_rate']:>12.2%}")

    # Step 4: Generate report
    print("\n[4/4] Generating visual report...")
    from scripts.generate_report import main as generate_report
    generate_report()

    report_path = os.path.abspath(os.path.join("outputs", "report.html"))
    print("\n" + "=" * 60)
    print("  Demo complete!")
    print(f"  Report: {report_path}")
    print("=" * 60)

    # Open in browser
    webbrowser.open(f"file://{report_path}")


if __name__ == "__main__":
    main()
