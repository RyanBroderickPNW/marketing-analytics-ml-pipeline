import duckdb

from app.storage.schema import (
    CREATE_DAILY_CAMPAIGN_METRICS,
    CREATE_DAILY_ADGROUP_METRICS,
    CREATE_PPC_FACTS,
)

def get_conn(db_path: str) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(db_path)

def init_db(conn: duckdb.DuckDBPyConnection) -> None:
    # Always ensure required tables exist
    conn.execute(CREATE_DAILY_CAMPAIGN_METRICS)
    conn.execute(CREATE_DAILY_ADGROUP_METRICS)
    conn.execute(CREATE_PPC_FACTS)
