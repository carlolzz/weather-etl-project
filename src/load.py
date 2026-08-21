
import os
import logging
import duckdb
import psycopg2
from psycopg2.extras import execute_values

from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging


logger = logging.getLogger(__name__)


def read_sql(root_path, *parts) -> str:
    return root_path.joinpath("sql", *parts).read_text(encoding='utf-8')


def pg_connect():
    
    return psycopg2.connect(
        host=os.environ.get("PG_HOST", "localhost"),
        port=int(os.environ.get("PG_PORT", 5432)),
        dbname=os.environ.get("PG_DB", "weather"),
        user=os.environ.get("PG_USER", "etl"),
        password=os.environ.get("PG_PASSWORD", "etl"),
    )


def load_daily(root_path) -> dict:

    db_path = root_path / "data" / "silver" / "warehouse.duckdb"

    with duckdb.connect(str(db_path), read_only=True) as con:
        rows = con.execute(
            """
            SELECT city, day, mean_temp, max_temp, min_temp, precip_mm, hours_observed
            FROM gold_daily
            ORDER BY city, day
            """
        ).fetchall()

    logger.info("Read %s rows from gold_daily", len(rows))

    # 'with' on a psycopg2 connection commits on a clean exist and rolls back on an exception
    # It does not however close the connection, so we have to use a try/finally block
    conn = pg_connect()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(read_sql(root_path, "ddl.sql"))
            execute_values(
                cur,
                read_sql(root_path, "upsert_daily.sql"),
                rows,
                page_size=1000,
            )
    finally:
        conn.close()

    logger.info("Upserted %s rows into daily weather", len(rows))
    return {"rows_loaded": len(rows)}


if __name__ == "__main__":
    setup_logging()
    load_daily(PROJECT_ROOT)