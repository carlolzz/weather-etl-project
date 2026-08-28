
import polars as pl
import duckdb
import pathlib
import logging
from pathlib import Path
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging


logger = logging.getLogger(__name__)


def bronze_to_silver(root_path: Path) -> None:

    # Create silver table if it doesn't exist
    pathlib.Path(root_path, "data/silver").mkdir(parents=True, exist_ok=True)
    # as_posix() gives forward slashes which duckdb can handle
    bronze_glob = (root_path / "data" / "bronze" / "*" / "*.parquet").as_posix()
    silver_table_path = root_path / "data" / "silver" / "warehouse.duckdb"

    with duckdb.connect(str(silver_table_path)) as con:
        con.execute(
            """
            CREATE OR REPLACE TABLE silver_raw AS
            SELECT
                city,
                CAST("time" AS TIMESTAMP) AS ts_utc,
                CAST(temperature_2m AS DOUBLE) AS temp_c,
                CAST(precipitation AS DOUBLE) AS precip_mm,
                ingestion_date
            FROM read_parquet(?, hive_partitioning = true)
            """,
            [bronze_glob],
        )
    logger.info("Successfully created the silver table as a duckdb database.")


# Weather archives get revised so the same hour can arrive twice with different values
# Here I keep the most recently ingested version
def clean_silver_data(root_path: Path) -> None:

    silver_dir = root_path / "data" / "silver"
    silver_table_path = silver_dir / "warehouse.duckdb"
    silver_parquet = (silver_dir / "silver.parquet").as_posix()

    with duckdb.connect(str(silver_table_path)) as con:
        con.execute(
            """
            CREATE OR REPLACE TABLE silver AS
            SELECT * EXCLUDE(rn) FROM (
                SELECT *, row_number() OVER (
                    PARTITION BY city, ts_utc
                    ORDER BY ingestion_date DESC
                ) AS rn
                FROM silver_raw
            ) WHERE rn = 1
            """,
        )
        con.execute(f"COPY silver TO '{silver_parquet}' (FORMAT PARQUET)")

    logger.info("Successfully cleaned the existing silver table and exported to %s.", silver_parquet)


def add_rolling_features(root_path: Path):

    silver_dir = root_path / "data" / "silver"
    silver_parquet = (root_path / "data" / "silver" / "silver.parquet").as_posix()
    out_path = (silver_dir / "silver_rolling.parquet").as_posix()

    # Add a rolling average temperature column
    df = (
        pl.scan_parquet(silver_parquet)
        .sort(["city", "ts_utc"])
        .with_columns(
            pl.col("temp_c")
            .rolling_mean(window_size=24)
            .over("city")
            .alias("temp_24h_average")
        )
        .collect()
    )
    df.write_parquet(out_path)
    logger.info("Wrote %s rows with 24h rolling mean to %s" ,df.height, out_path)


def silver_to_gold(root_path: Path):

    silver_dir = root_path / "data" / "silver"
    gold_dir = root_path / "data" / "gold"
    gold_dir.mkdir(parents=True, exist_ok=True)

    db_path = silver_dir / "warehouse.duckdb"
    daily_parquet = (gold_dir / "gold_daily.parquet").as_posix()
    summer_parquet = (gold_dir / "gold_summer.parquet").as_posix()

    # new gold table 'gold_daily' will be 1 row = 1 city and aggregate data
    # new gold table 'gold_summer' will be 1 row = 1 city and 1 year, summer aggregate data
    # is_complete is useful in case the extraction completes without the current year's summer
    with duckdb.connect(str(db_path)) as con:
        con.execute(
            """
            CREATE OR REPLACE TABLE gold_daily AS
            SELECT
                city,
                ts_utc::DATE    AS day,
                avg(temp_c)     AS mean_temp,
                max(temp_c)     AS max_temp,
                min(temp_c)     AS min_temp,
                sum(precip_mm)  AS precip_mm,
                count(*)        AS hours_observed
            FROM silver
            GROUP BY city, day
            """
        )

        con.execute(
            """
            CREATE OR REPLACE TABLE gold_summer AS
            SELECT 
                city,
                year(day)                               AS yr,
                avg(mean_temp)                          AS avg_summer_temp,
                count(*) FILTER (WHERE max_temp > 35)   AS days_over_35,
                count(*)                                AS summer_days,
                count(*) >= 90                          AS is_complete
            FROM gold_daily
            WHERE month(day) BETWEEN 6 AND 8
            GROUP BY city, yr
            """
        )

        con.execute(f"COPY gold_daily TO '{daily_parquet}' (FORMAT PARQUET)")
        con.execute(f"COPY gold_summer TO '{summer_parquet}' (FORMAT PARQUET)")

    logger.info("Built gold_daily and gold_summer, exported to %s", gold_dir)


def run_transform(root_path: Path) -> dict:
    bronze_to_silver(root_path)
    clean_silver_data(root_path)
    add_rolling_features(root_path)
    silver_to_gold(root_path)
    return {
        "gold_dir": str(root_path / "data" / "gold")
    }


if __name__ == "__main__":
    setup_logging()
    run_transform(PROJECT_ROOT)
    