from __future__ import annotations

import os
import pandas as pd

REQUIRED_COLS = {
    "Campaign_ID", "Budget", "Clicks", "CTR", "CPC", "Conversions", "CPA",
    "Conversion_Rate", "Duration", "Platform", "Content_Type",
    "Target_Age", "Target_Gender", "Region", "Revenue", "Spend", "ROAS",
    "Date", "Impressions"
}

def ingest_ppc_file(conn, path: str) -> dict:
    if not os.path.exists(path):
        return {"inserted": 0, "error": f"File not found: {path}"}

    ext = os.path.splitext(path.lower())[1]

    try:
        if ext == ".csv":
            df = pd.read_csv(path)
        elif ext in (".xlsx", ".xls"):
            # Requires openpyxl for .xlsx
            df = pd.read_excel(path)
        else:
            return {"inserted": 0, "error": f"Unsupported file type: {ext}. Use .csv or .xlsx"}
    except Exception as e:
        return {"inserted": 0, "error": f"Failed to read file: {e}"}

    missing = REQUIRED_COLS.difference(df.columns)
    if missing:
        return {"inserted": 0, "error": f"Missing columns: {sorted(list(missing))}"}

    out = pd.DataFrame({
        "date": pd.to_datetime(df["Date"]).dt.date,
        "campaign_id": df["Campaign_ID"].astype(str),
        "platform": df["Platform"].astype(str),
        "content_type": df["Content_Type"].astype(str),
        "target_age": df["Target_Age"].astype(str),
        "target_gender": df["Target_Gender"].astype(str),
        "region": df["Region"].astype(str),
        "duration_days": pd.to_numeric(df["Duration"], errors="coerce").fillna(0).astype(int),

        "budget": pd.to_numeric(df["Budget"], errors="coerce").fillna(0.0),
        "spend": pd.to_numeric(df["Spend"], errors="coerce").fillna(0.0),
        "impressions": pd.to_numeric(df["Impressions"], errors="coerce").fillna(0).astype("int64"),
        "clicks": pd.to_numeric(df["Clicks"], errors="coerce").fillna(0).astype("int64"),
        "conversions": pd.to_numeric(df["Conversions"], errors="coerce").fillna(0.0),
        "revenue": pd.to_numeric(df["Revenue"], errors="coerce").fillna(0.0),

        "ctr": pd.to_numeric(df["CTR"], errors="coerce"),
        "cpc": pd.to_numeric(df["CPC"], errors="coerce"),
        "cpa": pd.to_numeric(df["CPA"], errors="coerce"),
        "conversion_rate": pd.to_numeric(df["Conversion_Rate"], errors="coerce"),
        "roas": pd.to_numeric(df["ROAS"], errors="coerce"),
    })

    # If ROAS missing but revenue/spend exist, compute it
    mask = out["roas"].isna()
    out.loc[mask, "roas"] = out.loc[mask].apply(
        lambda r: (r["revenue"] / r["spend"]) if r["spend"] else None, axis=1
    )

    min_date = out["date"].min()
    max_date = out["date"].max()

    conn.execute("BEGIN TRANSACTION;")
    conn.execute("DELETE FROM ppc_campaign_facts WHERE date BETWEEN ? AND ?;", [min_date, max_date])
    conn.register("ppc_df", out)
    conn.execute("INSERT INTO ppc_campaign_facts SELECT * FROM ppc_df")
    conn.execute("COMMIT;")

    return {"inserted": len(out), "min_date": str(min_date), "max_date": str(max_date)}
