
import duckdb
import pathlib
from src.constants import PROJECT_ROOT


SILVER_TABLE_PATH = PROJECT_ROOT / "data" / "silver" / "warehouse.duckdb"


def create_table(db_path) -> None:

    # Create silver table if it doesn't exist
    pathlib.Path(PROJECT_ROOT, "data/silver").mkdir(parents=True, exist_ok=True)
    # as_posix() gives forward slashes which duckdb can handle
    bronze_glob = (PROJECT_ROOT / "data" / "bronze" / "*" / "*.parquet").as_posix()
    con = duckdb.connect(db_path)
    con.execute(
        """
        CREATE OR REPLACE TABLE silver AS
        SELECT
            city,
            CAST("time" AS TIMESTAMP) AS ts_utc,
            CAST(temperature_2m AS DOUBLE) AS temp_c,
            CAST(precipitation AS DOUBLE) AS precip_mm,
            ingestion_date
            FROM read_parquet(?, hive_partitioning = true)
        """
        [bronze_glob]
    )
    con.commit()


def clean_data() -> None:
    pass


if __name__ == "__main__":
    pass