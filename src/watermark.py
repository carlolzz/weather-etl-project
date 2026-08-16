
import json
import logging
from pathlib import Path
import polars as pl
from src.logging_config import setup_logging
from src.constants import PROJECT_ROOT


logger = logging.getLogger(__name__)



# Watermark: we have data up to here
WM = Path(PROJECT_ROOT, "data/_watermark.json")
BRONZE = Path(PROJECT_ROOT, "data", "bronze")


def read_watermark(default="2015-01-01") -> str:
    if not WM.exists():
        return default  
    return json.loads(WM.read_text())["last_date"]


def write_watermark(d: str) -> None:
    WM.parent.mkdir(parents=True, exist_ok=True)
    WM.write_text(json.dumps({"last_date": d}))
    logger.info("Succesfully wrote watermark. Data up to date %s.", d)


def get_last_date(bronze_path):
    glob = (bronze_path / "**" / "*.parquet").as_posix()
    last = (
        pl.scan_parquet(glob)
        .group_by("city")
        .agg(pl.col("time").max().alias("city_max"))
        .select(pl.col("city_max").min())
        .collect()
        .item()
    )
    # "2026-08-15T23:00" -> "2026-08-15"
    return last[:10]


if __name__ == "__main__":
    setup_logging()
    last_date = get_last_date(BRONZE)
    write_watermark(last_date)