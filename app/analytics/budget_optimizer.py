from __future__ import annotations

import pandas as pd

def recommend_budget(
    conn,
    as_of_date: str,
    lookback_days: int,
    total_budget: float,
    min_clicks: int = 50,
    min_conversions: float = 5.0,
    max_share: float = 0.25,
    min_share: float = 0.02,
) -> dict:
    if total_budget <= 0:
        return {"error": "total_budget must be > 0"}

    # Pull a lookback window ending at as_of_date
    df = conn.execute(f"""
      SELECT *
      FROM ppc_campaign_facts
      WHERE date BETWEEN (DATE '{as_of_date}' - INTERVAL {lookback_days} DAY) AND DATE '{as_of_date}'
    """).fetchdf()

    if df.empty:
        return {"error": "No data in lookback window"}

    # Aggregate by decision unit: campaign_id + platform
    g = (df.groupby(["campaign_id", "platform"], as_index=False)
           .agg(
               spend=("spend", "sum"),
               revenue=("revenue", "sum"),
               clicks=("clicks", "sum"),
               conversions=("conversions", "sum"),
               roas_mean=("roas", "mean"),
               roas_std=("roas", "std"),
           ))

    # Compute robust ROAS estimate (penalize volatile segments)
    g["roas_std"] = g["roas_std"].fillna(0.0)
    g["roas_est"] = (g["revenue"] / g["spend"].replace({0.0: pd.NA})).fillna(g["roas_mean"])
    g["roas_est"] = g["roas_est"].fillna(0.0)
    g["roas_risk_adj"] = (g["roas_est"] - 0.25 * g["roas_std"]).clip(lower=0.0)

    # Eligibility filters
    elig = g[(g["clicks"] >= min_clicks) & (g["conversions"] >= min_conversions)].copy()
    if elig.empty:
        return {"error": "No eligible segments after min_clicks/min_conversions filters"}

    # If all risk-adjusted ROAS are 0, fallback to uniform
    if elig["roas_risk_adj"].sum() <= 0:
        elig["weight"] = 1.0
    else:
        elig["weight"] = elig["roas_risk_adj"]

    elig["weight"] = elig["weight"] / elig["weight"].sum()

    # Apply min/max share guardrails
    n = len(elig)
    min_share_eff = min(min_share, 1.0 / max(n, 1))
    elig["alloc_share"] = elig["weight"].clip(lower=min_share_eff, upper=max_share)

    # Renormalize shares to sum to 1
    elig["alloc_share"] = elig["alloc_share"] / elig["alloc_share"].sum()

    elig["recommended_spend"] = elig["alloc_share"] * float(total_budget)
    elig["expected_revenue"] = elig["recommended_spend"] * elig["roas_est"]

    recs = elig.sort_values("recommended_spend", ascending=False).to_dict(orient="records")

    return {
        "as_of_date": as_of_date,
        "lookback_days": lookback_days,
        "total_budget": total_budget,
        "recommendations": recs,
        "notes": {
            "decision_unit": "campaign_id + platform",
            "roas_used": "risk-adjusted ROAS (roas_est - 0.25*std)",
            "guardrails": {"min_clicks": min_clicks, "min_conversions": min_conversions, "max_share": max_share, "min_share": min_share},
        },
    }
