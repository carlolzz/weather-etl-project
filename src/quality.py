
import duckdb
import logging
from pathlib import Path
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging


logger = logging.getLogger(__name__)


CHECKS = [
    ("not_empty",   "SELECT count(*) > 0 FROM silver"),
    ("no_nulls",    "SELECT count(*) = 0 FROM silver WHERE city IS NULL OR ts_utc IS NULL"),
    ("unique_key",  "SELECT count(*) = count(DISTINCT (city, ts_utc)) FROM silver"),
    ("sane_temps",  "SELECT count(*) = 0 FROM silver WHERE temp_c < -40 OR temp_c > 55"),
    ("fresh",       "SELECT max(ts_utc) > now() - INTERVAL 3 DAY FROM silver"),
]


def run_checks(silver_path: Path) -> dict:
    with duckdb.connect(str(silver_path)) as con:
        failed = [check_name for check_name, sql in CHECKS if not con.execute(sql).fetchone()[0]]
        if failed:
            raise ValueError(f"Data quality checks failed: {failed}")      
        rows, max_ts = con.execute(
            "SELECT COUNT(*), max(ts_utc) FROM silver"
        ).fetchone()
    logger.info("All %s data quality checks passed.", len(CHECKS))
    return {
        "checks_passed": len(CHECKS),
        "rows": rows,
        "max_ts": str(max_ts)
    }


def main():
    silver_table_path = PROJECT_ROOT / "data" / "silver" / "warehouse.duckdb"
    run_checks(silver_table_path)
    

if __name__ == "__main__":
    setup_logging()
    main()