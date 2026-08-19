
import polars as pl
import duckdb
import pathlib
import logging
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging


logger = logging.getLogger(__name__)


def bronze_to_silver(root_path) -> None:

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
def clean_silver_data(root_path) -> None:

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


def add_rolling_features(root_path):

    silver_dir = root_path / "data" / "silver"
    silver_parquet = (root_path / "data" / "silver" / "silver.parquet").as_posix()
    out_path = (silver_dir / "silver_rolling.parquet").as_posix()
    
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


def silver_to_gold():
    pass


if __name__ == "__main__":
    setup_logging()
    bronze_to_silver(PROJECT_ROOT)
    clean_silver_data(PROJECT_ROOT)
    add_rolling_features(PROJECT_ROOT)