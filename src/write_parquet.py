
import json
import logging
import polars as pl
from datetime import date
from pathlib import Path
from extract import fetch_city_weather_data


logger = logging.getLogger(__name__)


def to_bronze(raw_data: dict, city: str) -> Path:
    # Create a polars DataFrame
    df = pl.DataFrame(raw_data["hourly"]).with_columns(
        pl.lit(city).alias("city"),
        pl.lit(str(date.today)).alias("ingestion_date")
    )
    out = Path(f"data/bronze/ingestion_date={date.today()}")
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{city}.parquet"
    df.write_parquet(path)
    logging.info(f"Wrote data to {path}.")

    return Path


def all_to_bronze():
    pass


if __name__ == "__main__":
    pass