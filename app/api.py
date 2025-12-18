import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request

from app.storage.db import get_conn, init_db
from app.pipelines.ingest_ppc_replay import ingest_ppc_file
from app.analytics.budget_optimizer import recommend_budget

load_dotenv()

app = Flask(__name__)

DB_PATH = os.getenv("DB_PATH", "data.duckdb")

conn = get_conn(DB_PATH)
init_db(conn)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "db_path": DB_PATH})


@app.get("/db/tables")
def list_tables():
    tables = conn.execute("SHOW TABLES;").fetchall()
    return jsonify({"tables": [t[0] for t in tables]})


# =========================
# PPC REPLAY INGESTION
# =========================
@app.post("/ingest/replay/ppc")
def ingest_replay_ppc():
    file_path = request.args.get("file")
    if not file_path:
        return jsonify({"error": "Required query param: file"}), 400

    result = ingest_ppc_file(conn, file_path)

    if "error" in result:
        return jsonify(result), 400

    return jsonify({"status": "ok", **result})


# =========================
# METRICS
# =========================
@app.get("/metrics/ppc")
def metrics_ppc():
    start = request.args.get("start")
    end = request.args.get("end")

    if not start or not end:
        return jsonify({"error": "Required query params: start, end"}), 400

    rows = conn.execute(
        """
        SELECT
            date,
            platform,
            SUM(spend) AS spend,
            SUM(revenue) AS revenue,
            SUM(clicks) AS clicks,
            SUM(conversions) AS conversions,
            CASE
                WHEN SUM(spend) > 0 THEN SUM(revenue) / SUM(spend)
                ELSE NULL
            END AS roas
        FROM ppc_campaign_facts
        WHERE date BETWEEN CAST(? AS DATE) AND CAST(? AS DATE)
        GROUP BY date, platform
        ORDER BY date, platform
        """,
        [start, end],
    ).fetchdf().to_dict(orient="records")

    return jsonify({"count": len(rows), "rows": rows})


# =========================
# BUDGET RECOMMENDATION (ML)
# =========================
@app.get("/recommend/budgets")
def recommend_budgets():
    as_of_date = request.args.get("date")
    total_budget = request.args.get("total_budget", type=float)
    lookback_days = request.args.get("lookback_days", default=30, type=int)

    if not as_of_date or total_budget is None:
        return jsonify(
            {"error": "Required query params: date (YYYY-MM-DD), total_budget"}
        ), 400

    result = recommend_budget(
        conn=conn,
        as_of_date=as_of_date,
        lookback_days=lookback_days,
        total_budget=total_budget,
    )

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True, use_reloader=False)
