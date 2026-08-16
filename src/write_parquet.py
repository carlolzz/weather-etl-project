
import logging
import polars as pl
from datetime import date
from pathlib import Path
from src.constants import PROJECT_ROOT


logger = logging.getLogger(__name__)


def to_bronze(raw_data: dict, city: str, base_dir: str | Path = "data/bronze") -> Path:

    bronze_dir = Path(PROJECT_ROOT, base_dir)
    # Create a polars DataFrame
    df = pl.DataFrame(raw_data["hourly"]).with_columns(
        pl.lit(city).alias("city"),
        # ingestion_date tells duckdb to read the date from the directory file and treat it as a real column inside the file
        pl.lit(date.today().isoformat()).alias("ingestion_date") 
    )
    out = Path(bronze_dir) / f"ingestion_date={date.today()}"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{city}.parquet"

    df.write_parquet(path)
    logger.info("Wrote %s rows of %s to %s", df.height, city, path)
    return path


def all_to_bronze():
    pass


if __name__ == "__main__":
    pass