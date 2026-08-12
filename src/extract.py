
import requests
from requests import HTTPError
from typing import List, Optional
from tenacity import retry, stop_after_attempt, wait_exponential
from src.write_parquet import to_bronze
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging
from datetime import date
import time
import logging
import json
import argparse
from pathlib import Path


BASE_URL:str = "https://archive-api.open-meteo.com/v1/archive"
# START_DATE = "2020-08-08"
# END_DATE = "2026-08-08"


logger = logging.getLogger(__name__)


def get_parser() -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description="Data extraction CLI tool of Open-Meteo's weather API data."
    )

    parser.add_argument(
        "--backfill",
        nargs=2,
        required=True,
        metavar=("START_DATE", "END_DATE"),
        help="Run backfill between START_DATE and END DATE (YYYY-MM-DD)",
    )

    return parser.parse_args()
    

# Load cities and corresponding (lat, lon) touples as keys
def load_data(filename) -> dict[str, list[float]]:
    with open(file=filename, mode='r', encoding='utf-8') as f:
        j_data = json.load(f)
    return j_data


# Fetch data for 1 set of coordinates
@retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=2, min=2, max=60), reraise=True)
def fetch_city_weather_data(lat: float, lon: float, start, end) -> Optional[List]:

    # Check correct latitude and longitude values
    if (abs(lat) > 90 or abs(lon) > 180):    
        raise ValueError(f"Invalid coordinates: lat={lat}, lon={lon}")

    params = {
        "latitude": lat,    
        "longitude": lon,
        "start_date": start,
        "end_date": end,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation",
        "timezone": "UTC",
    }

    try:
        r = requests.get(url=BASE_URL, params=params, timeout=30)
        r.raise_for_status()
    except HTTPError:
        logger.exception("Request failed for lat=%s lon=%s", lat, lon)
        raise
    
    logger.info("Fetched %s→%s for (%s, %s)", start, end, lat, lon)
    return r.json()


def fetch_all(j_data: dict[str, list[float]], start: str, end: str) -> None:

    if not j_data:
        logger.warning("Can't perform API calls with empty data.")
        return

    for city, (lat, lon) in j_data.items():
        req_data = fetch_city_weather_data(lat, lon, start, end)
        # Write single parquet file here?
        to_bronze(req_data, city)
        # Small sleep pause for the API
        time.sleep(1)

    return 


if __name__ == "__main__":
    setup_logging() 
    filename = PROJECT_ROOT / "src" / "json_data" / "cities_geodata.json"
    parser = get_parser()

    start_date, end_date = parser.backfill
    if not start_date or not end_date:
        start_date = date.today()
        end_date = date.today()

    j_data = load_data(filename)

    logger.info("Fetching data between %s and %s...", start_date, end_date)
    fetch_all(j_data, start_date, end_date)
    # fetch_all