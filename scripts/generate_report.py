"""
Generate a visual HTML report from campaign data in DuckDB.

Usage:
    python scripts/generate_report.py
    python scripts/generate_report.py --db data.duckdb --outdir outputs

Produces:
    outputs/report.html   - Self-contained HTML report
    outputs/charts/        - PNG chart images
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from base64 import b64encode

import duckdb
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_all_facts(conn: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = conn.execute("SELECT * FROM ppc_campaign_facts ORDER BY date").fetchdf()
    df["date"] = pd.to_datetime(df["date"])
    return df


# ---------------------------------------------------------------------------
# Chart generators (each returns a saved PNG path)
# ---------------------------------------------------------------------------

CHART_STYLE = {
    "figure.facecolor": "#1a1a2e",
    "axes.facecolor": "#16213e",
    "axes.edgecolor": "#e94560",
    "axes.labelcolor": "#eee",
    "text.color": "#eee",
    "xtick.color": "#aaa",
    "ytick.color": "#aaa",
    "grid.color": "#333",
    "grid.alpha": 0.3,
}

COLORS = ["#e94560", "#0f3460", "#533483", "#48c9b0", "#f39c12", "#3498db"]


def _apply_style():
    plt.rcParams.update(CHART_STYLE)
    plt.rcParams["font.size"] = 11


def chart_roas_over_time(df: pd.DataFrame, outdir: str) -> str:
    _apply_style()
    daily = df.groupby("date", as_index=False).agg(
        spend=("spend", "sum"), revenue=("revenue", "sum")
    )
    daily["roas"] = daily["revenue"] / daily["spend"].replace({0: pd.NA})
    daily = daily.dropna(subset=["roas"])

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(daily["date"], daily["roas"], color=COLORS[0], linewidth=2)
    ax.axhline(y=daily["roas"].mean(), color=COLORS[3], linestyle="--",
               linewidth=1, label=f'Mean ROAS: {daily["roas"].mean():.2f}')
    ax.set_title("ROAS Over Time", fontsize=16, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("ROAS (Revenue / Spend)")
    ax.legend()
    ax.grid(True)
    fig.tight_layout()
    path = os.path.join(outdir, "roas_over_time.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_spend_vs_revenue(df: pd.DataFrame, outdir: str) -> str:
    _apply_style()
    by_campaign = df.groupby(["campaign_id", "platform"], as_index=False).agg(
        spend=("spend", "sum"), revenue=("revenue", "sum")
    )

    fig, ax = plt.subplots(figsize=(10, 8))
    platforms = by_campaign["platform"].unique()
    for i, plat in enumerate(platforms):
        subset = by_campaign[by_campaign["platform"] == plat]
        ax.scatter(subset["spend"], subset["revenue"],
                   color=COLORS[i % len(COLORS)], label=plat, alpha=0.7, s=50)

    # Break-even line
    max_val = max(by_campaign["spend"].max(), by_campaign["revenue"].max())
    ax.plot([0, max_val], [0, max_val], color="#666", linestyle="--",
            linewidth=1, label="Break-even (ROAS=1)")
    ax.set_title("Spend vs Revenue by Campaign", fontsize=16, fontweight="bold")
    ax.set_xlabel("Total Spend ($)")
    ax.set_ylabel("Total Revenue ($)")
    ax.legend()
    ax.grid(True)
    fig.tight_layout()
    path = os.path.join(outdir, "spend_vs_revenue.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_platform_comparison(df: pd.DataFrame, outdir: str) -> str:
    _apply_style()
    plat = df.groupby("platform", as_index=False).agg(
        spend=("spend", "sum"),
        revenue=("revenue", "sum"),
        conversions=("conversions", "sum"),
    )
    plat["roas"] = plat["revenue"] / plat["spend"].replace({0: pd.NA})
    plat = plat.sort_values("revenue", ascending=True)

    fig, axes = plt.subplots(1, 3, figsize=(15, 6))

    # Revenue by platform
    axes[0].barh(plat["platform"], plat["revenue"], color=COLORS[0])
    axes[0].set_title("Revenue by Platform", fontweight="bold")
    axes[0].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    # Spend by platform
    axes[1].barh(plat["platform"], plat["spend"], color=COLORS[1])
    axes[1].set_title("Spend by Platform", fontweight="bold")
    axes[1].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    # ROAS by platform
    axes[2].barh(plat["platform"], plat["roas"], color=COLORS[3])
    axes[2].set_title("ROAS by Platform", fontweight="bold")
    axes[2].axvline(x=1.0, color="#e94560", linestyle="--", linewidth=1)

    for ax in axes:
        ax.grid(True, axis="x")

    fig.suptitle("Platform Performance Comparison", fontsize=16, fontweight="bold", y=1.02)
    fig.tight_layout()
    path = os.path.join(outdir, "platform_comparison.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_budget_allocation(df: pd.DataFrame, conn: duckdb.DuckDBPyConnection,
                            outdir: str) -> str:
    _apply_style()
    from app.analytics.budget_optimizer import recommend_budget

    max_date = df["date"].max().strftime("%Y-%m-%d")
    result = recommend_budget(conn, as_of_date=max_date, lookback_days=30, total_budget=10000.0)

    if "error" in result:
        # Fallback: show spend distribution instead
        plat = df.groupby("platform", as_index=False).agg(spend=("spend", "sum"))
        labels = plat["platform"].tolist()
        sizes = plat["spend"].tolist()
        title = "Historical Spend Distribution"
    else:
        recs = pd.DataFrame(result["recommendations"])
        labels = [f"{r['campaign_id']}\n({r['platform']})" for _, r in recs.head(8).iterrows()]
        sizes = recs.head(8)["recommended_spend"].tolist()
        title = "Budget Allocation Recommendation ($10K)"

    fig, ax = plt.subplots(figsize=(10, 8))
    colors = [COLORS[i % len(COLORS)] for i in range(len(labels))]
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, autopct="%1.1f%%", colors=colors,
        textprops={"color": "#eee", "fontsize": 9}
    )
    ax.set_title(title, fontsize=16, fontweight="bold")
    fig.tight_layout()
    path = os.path.join(outdir, "budget_allocation.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_daily_spend_revenue(df: pd.DataFrame, outdir: str) -> str:
    _apply_style()
    daily = df.groupby("date", as_index=False).agg(
        spend=("spend", "sum"), revenue=("revenue", "sum")
    )

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.fill_between(daily["date"], daily["revenue"], alpha=0.3, color=COLORS[3], label="Revenue")
    ax.fill_between(daily["date"], daily["spend"], alpha=0.3, color=COLORS[0], label="Spend")
    ax.plot(daily["date"], daily["revenue"], color=COLORS[3], linewidth=2)
    ax.plot(daily["date"], daily["spend"], color=COLORS[0], linewidth=2)
    ax.set_title("Daily Spend vs Revenue", fontsize=16, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Amount ($)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend()
    ax.grid(True)
    fig.tight_layout()
    path = os.path.join(outdir, "daily_spend_revenue.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_conversion_funnel(df: pd.DataFrame, outdir: str) -> str:
    _apply_style()
    total_impressions = df["impressions"].sum()
    total_clicks = df["clicks"].sum()
    total_conversions = df["conversions"].sum()

    stages = ["Impressions", "Clicks", "Conversions"]
    values = [total_impressions, total_clicks, total_conversions]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(stages[::-1], values[::-1], color=[COLORS[1], COLORS[2], COLORS[0]])
    for bar, val in zip(bars, values[::-1]):
        ax.text(bar.get_width() + max(values) * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{val:,.0f}", va="center", color="#eee", fontsize=12)

    # Conversion rates between stages
    ctr = total_clicks / total_impressions * 100 if total_impressions > 0 else 0
    cvr = total_conversions / total_clicks * 100 if total_clicks > 0 else 0
    ax.set_title(f"Conversion Funnel  |  CTR: {ctr:.2f}%  |  CVR: {cvr:.2f}%",
                 fontsize=14, fontweight="bold")
    ax.set_xlabel("Count")
    ax.grid(True, axis="x")
    fig.tight_layout()
    path = os.path.join(outdir, "conversion_funnel.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# HTML report builder
# ---------------------------------------------------------------------------

def _img_to_base64(path: str) -> str:
    with open(path, "rb") as f:
        return b64encode(f.read()).decode("utf-8")


def build_html_report(
    kpis: dict,
    chart_paths: dict,
    platform_df: pd.DataFrame,
    top_campaigns_df: pd.DataFrame,
    generated_at: str,
) -> str:
    def kpi_card(label: str, value: str) -> str:
        return f"""
        <div class="kpi-card">
            <div class="kpi-value">{value}</div>
            <div class="kpi-label">{label}</div>
        </div>"""

    def img_tag(chart_name: str) -> str:
        path = chart_paths.get(chart_name, "")
        if not path or not os.path.exists(path):
            return ""
        b64 = _img_to_base64(path)
        return f'<img src="data:image/png;base64,{b64}" alt="{chart_name}">'

    def df_to_html_table(df: pd.DataFrame, float_fmt: str = ",.2f") -> str:
        rows = ""
        for _, row in df.iterrows():
            cells = ""
            for col in df.columns:
                val = row[col]
                if isinstance(val, float):
                    if col in ("roas", "ctr", "conversion_rate"):
                        cells += f"<td>{val:.3f}</td>"
                    elif col in ("spend", "revenue", "cpc", "cpa"):
                        cells += f"<td>${val:,.2f}</td>"
                    else:
                        cells += f"<td>{val:,.2f}</td>"
                elif isinstance(val, int):
                    cells += f"<td>{val:,}</td>"
                else:
                    cells += f"<td>{val}</td>"
            rows += f"<tr>{cells}</tr>\n"

        headers = "".join(f"<th>{c}</th>" for c in df.columns)
        return f"<table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Marketing Analytics Report</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
        background: #0f0f23;
        color: #e0e0e0;
        padding: 40px;
    }}
    .header {{
        text-align: center;
        margin-bottom: 40px;
        border-bottom: 2px solid #e94560;
        padding-bottom: 20px;
    }}
    .header h1 {{
        font-size: 2.5em;
        color: #e94560;
        margin-bottom: 8px;
    }}
    .header .subtitle {{
        color: #888;
        font-size: 1.1em;
    }}
    .kpi-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 16px;
        margin-bottom: 40px;
    }}
    .kpi-card {{
        background: #16213e;
        border: 1px solid #333;
        border-radius: 12px;
        padding: 24px 16px;
        text-align: center;
    }}
    .kpi-value {{
        font-size: 1.8em;
        font-weight: bold;
        color: #48c9b0;
    }}
    .kpi-label {{
        font-size: 0.85em;
        color: #888;
        margin-top: 8px;
        text-transform: uppercase;
        letter-spacing: 1px;
    }}
    .section {{
        margin-bottom: 40px;
    }}
    .section h2 {{
        font-size: 1.5em;
        color: #e94560;
        margin-bottom: 16px;
        border-bottom: 1px solid #333;
        padding-bottom: 8px;
    }}
    .chart-container {{
        background: #1a1a2e;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 24px;
        text-align: center;
    }}
    .chart-container img {{
        max-width: 100%;
        height: auto;
        border-radius: 8px;
    }}
    .chart-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
        gap: 24px;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        background: #16213e;
        border-radius: 8px;
        overflow: hidden;
    }}
    th {{
        background: #0f3460;
        color: #e94560;
        padding: 12px 16px;
        text-align: left;
        font-size: 0.85em;
        text-transform: uppercase;
        letter-spacing: 1px;
    }}
    td {{
        padding: 10px 16px;
        border-bottom: 1px solid #222;
    }}
    tr:hover {{ background: #1a1a3e; }}
    .footer {{
        text-align: center;
        color: #555;
        font-size: 0.85em;
        margin-top: 40px;
        padding-top: 20px;
        border-top: 1px solid #333;
    }}
</style>
</head>
<body>
<div class="header">
    <h1>Marketing Analytics Report</h1>
    <div class="subtitle">Campaign Performance Analysis &middot; Generated {generated_at}</div>
</div>

<div class="kpi-grid">
    {kpi_card("Total Spend", f"${kpis['total_spend']:,.2f}")}
    {kpi_card("Total Revenue", f"${kpis['total_revenue']:,.2f}")}
    {kpi_card("ROAS", f"{kpis['roas']:.2f}x")}
    {kpi_card("Total Clicks", f"{kpis['total_clicks']:,}")}
    {kpi_card("Conversions", f"{kpis['total_conversions']:,.0f}")}
    {kpi_card("CPA", f"${kpis['cpa']:,.2f}")}
    {kpi_card("CTR", f"{kpis['ctr']:.2%}")}
    {kpi_card("Conv Rate", f"{kpis['conversion_rate']:.2%}")}
</div>

<div class="section">
    <h2>Performance Trends</h2>
    <div class="chart-grid">
        <div class="chart-container">{img_tag("roas_over_time")}</div>
        <div class="chart-container">{img_tag("daily_spend_revenue")}</div>
    </div>
</div>

<div class="section">
    <h2>Platform Analysis</h2>
    <div class="chart-container">{img_tag("platform_comparison")}</div>
    {df_to_html_table(platform_df)}
</div>

<div class="section">
    <h2>Campaign Efficiency</h2>
    <div class="chart-grid">
        <div class="chart-container">{img_tag("spend_vs_revenue")}</div>
        <div class="chart-container">{img_tag("conversion_funnel")}</div>
    </div>
</div>

<div class="section">
    <h2>Budget Allocation Recommendation</h2>
    <div class="chart-container">{img_tag("budget_allocation")}</div>
</div>

<div class="section">
    <h2>Top Campaigns by Revenue</h2>
    {df_to_html_table(top_campaigns_df)}
</div>

<div class="footer">
    Marketing Analytics ML Pipeline &middot; Flask + DuckDB + Python
</div>
</body>
</html>"""
    return html


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate marketing analytics report")
    parser.add_argument("--db", default=os.getenv("DB_PATH", "data.duckdb"))
    parser.add_argument("--outdir", default="outputs")
    args = parser.parse_args()

    # Setup
    charts_dir = os.path.join(args.outdir, "charts")
    os.makedirs(charts_dir, exist_ok=True)

    # Connect and load
    conn = duckdb.connect(args.db)
    print("Loading campaign data...")
    df = load_all_facts(conn)
    print(f"  Loaded {len(df):,} records")

    if df.empty:
        print("ERROR: No data in ppc_campaign_facts. Run ingestion first.")
        sys.exit(1)

    # Compute KPIs
    from app.analytics.kpis import summary_kpis, platform_summary, top_campaigns
    print("Computing KPIs...")
    kpis = summary_kpis(df)
    plat_df = platform_summary(df)
    top_df = top_campaigns(df, n=10)

    # Generate charts
    print("Generating charts...")
    chart_paths = {}
    chart_paths["roas_over_time"] = chart_roas_over_time(df, charts_dir)
    chart_paths["spend_vs_revenue"] = chart_spend_vs_revenue(df, charts_dir)
    chart_paths["platform_comparison"] = chart_platform_comparison(df, charts_dir)
    chart_paths["budget_allocation"] = chart_budget_allocation(df, conn, charts_dir)
    chart_paths["daily_spend_revenue"] = chart_daily_spend_revenue(df, charts_dir)
    chart_paths["conversion_funnel"] = chart_conversion_funnel(df, charts_dir)
    print(f"  Saved {len(chart_paths)} charts to {charts_dir}/")

    # Build HTML
    print("Building report...")
    html = build_html_report(
        kpis=kpis,
        chart_paths=chart_paths,
        platform_df=plat_df,
        top_campaigns_df=top_df,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

    report_path = os.path.join(args.outdir, "report.html")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\nReport generated: {report_path}")
    print(f"Open in browser to view.")


if __name__ == "__main__":
    main()
