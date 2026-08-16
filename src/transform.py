
import duckdb
import os, pathlib


SILVER_TABLE_PATH = "data/warehouse.duckdb"


def create_table(db_path) -> None:
    con = duckdb.connect(db_path)
    con.execute(
        """
        CREATE OR REPLACE silver AS
        SELECT
            city,
            CAST(time AS TIMESTAMP) AS ts_utc,
            CAST(temperature_2m AS DOUBLE) AS temp_c,
            CAST(precipitation AS DOUBLE) AS precip_mm,
            ingestion_date
            FROM read_parquet('data/bronze/**/*.parquet', hive_partitoning = true)
        """
    )
    con.commit()


def clean_data() -> None:
    pass


if __name__ == "__main__":
    create_table()
    clean_data()