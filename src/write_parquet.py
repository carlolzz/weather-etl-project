
import json
import polars as pl
from datetime import date
from pathlib import Path
from extract import fetch_city_weather_data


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
    return Path


if __name__ == "__main__":
    # Test, with city name as Milan
    # Load jsonl file, populate a new json dictionary with city names as keys, and fields lat and lon
    fixed_date = "2026-08-05"
    city = "Milan"
    with open(file="cities_geodata.json", mode='r', encoding='utf-8') as f:
        cities_dict = json.loads(f)

    lat = cities_dict[city]["lat"]
    lon = cities_dict[city]["lon"]
    raw = fetch_city_weather_data(lat=lat, lon=lon, start=fixed_date, end=fixed_date)
    to_bronze(raw, "Milan")