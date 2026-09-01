
import logging
import statistics, time
import duckdb
from src.constants import PROJECT_ROOT
from src.transform_spark import build_spark, daily_agg


logger = logging.getLogger(__name__)


BRONZE_GLOB = (PROJECT_ROOT / "data" / "bronze").as_posix() + "/*/*.parquet"
DUCKDB_SQL = f"""
SELECT COUNT(*) FROM (
    SELECT
        city,
        CAST(time AS DATE) AS day,
        AVG(temperature_2m) AS mean_temp,
        MAX(temperature_2m) AS min_temp,
        SUM(precipitation)  AS precip_mm,
        COUNT(*)            AS hours_observed
    FROM (
        SELECT *, ROW_NUMBER() OVER (
            PARTITION BY city, time
            ORDER BY ingestion_date DESC
        ) AS rn
        FROM read_parquet('{BRONZE_GLOB}')
    )
    WHERE rn = 1
    GROUP BY city, day
) 
"""


def time_it(fn, runs: int = 3):
    fn()
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times), times


def _fmt(times: list[float]) -> str:
    return ", ".join(f"{t:.2f}" for t in times)


# Performance comparison
def main() -> None:

    con = duckdb.connect(":memory")

    def duckdb_daily() -> int:
        return con.execute(DUCKDB_SQL).fetchone()[0]

    # Startup spark startup time
    t0 = time.perf_counter()
    spark = build_spark()
    
    startup_s = time.perf_counter() - t0

    def spark_daily() -> int:
        return daily_agg(spark, BRONZE_GLOB)

    duckdb_rows, spark_rows = duckdb_daily(), spark_daily()
    if duckdb_rows != spark_rows:
        raise ValueError(
            f"Row counts differ - DuckDB {duckdb_rows}, Spark Rows: {spark_rows}"
            "The two engines are not computing the same thing; benchmark void."
        )

    bronze_rows = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{BRONZE_GLOB}')"
    ).fetchone()[0]

    duckdb_median, duckdb_times = time_it(duckdb_daily)
    spark_median, spark_times = time_it(spark_daily)

    logger.info("Rows in:  %s", f"{bronze_rows:,}")
    logger.info("Rows out: %s (both engines agree)", f"{duckdb_rows:,}")
    logger.info("SparkSession startup: %.1f s (excluded from timings)", startup_s)
    logger.info("")
    logger.info("| Engine           | Median of 3  | Runs (s)        |")
    logger.info("|------------------|-------------:|-----------------|")
    logger.info("| DuckDB           | %8.2f s | %s |", duckdb_median, _fmt(duckdb_times))
    logger.info("| PySpark local[*] | %8.2f s | %s |", spark_median, _fmt(spark_times))
    logger.info("")
    logger.info("DuckDB faster by %.1fx", spark_median / duckdb_median)

    spark.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()