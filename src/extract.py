
from src.write_parquet import to_bronze
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging
from src.watermark import read_watermark, write_watermark, get_last_date, BRONZE
import requests
from requests import HTTPError
from tenacity import retry, stop_after_attempt, wait_exponential
from datetime import date, timedelta
import time
import logging
import json
import argparse


BASE_URL:str = "https://archive-api.open-meteo.com/v1/archive"
# Only used when no watermark exists yet
DEFAULT_START = "2015-01-01"
# Refetch recent days to catch upstream revisions
OVERLAP_DAYS = 3


logger = logging.getLogger(__name__)


def get_parser() -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description="Data extraction CLI tool of Open-Meteo's weather API data."
    )

    parser.add_argument(
        "--backfill",
        nargs=2,
        required=False,
        metavar=("START_DATE", "END_DATE"),
        help="Run backfill between START_DATE and END DATE (YYYY-MM-DD)",
    )

    return parser.parse_args()
    

# Load cities and corresponding (lat, lon) touples as keys
def load_data(filename) -> dict[str, list[float]]:
    """Load the json file with all cities information. e.g ["Milan": (lat, lon)]"""
    with open(file=filename, mode='r', encoding='utf-8') as f:
        j_data = json.load(f)
    return j_data


# Fetch data for 1 set of coordinates
@retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=2, min=2, max=60), reraise=True)
def fetch_city_weather_data(lat: float, lon: float, start, end) -> dict:
    """Function that retrieves data for one city (one set of coordinates)."""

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
        r = requests.get(url=BASE_URL, params=params, timeout=300)
        r.raise_for_status()
    except HTTPError:
        logger.exception("Request failed for lat=%s lon=%s", lat, lon)
        raise
    
    logger.info("Fetched %s→%s for (%s, %s)", start, end, lat, lon)
    return r.json()
 

def fetch_all(j_data: dict[str, list[float]], start: str, end: str, sleep_d: int) -> list[str]:
    """Fetch data from the open-meteo API for all cities."""

    if not j_data:
        logger.warning("Can't perform API calls with empty data.")
        return []

    failed: list[str] = []
    for city, (lat, lon) in j_data.items():
        try:
            req_data = fetch_city_weather_data(lat, lon, start, end)
            # Write single parquet file here
            to_bronze(req_data, city)
        except Exception:
            logger.exception("Error fetching data from city %s (lat: %s, lon: %s).", city, lat, lon)
            failed.append(city)
        finally:
            # Small sleep pause for the API
            time.sleep(sleep_d)
    return failed


def run_extract(start: str | None = None, end: str | None = None) -> dict:
    """Fetch every city and advance the watermark. Returns run stats."""

    filename = PROJECT_ROOT / "src" / "json_data" / "cities_geodata.json"
    is_backfill = start is not None

    # Starting date not provided, we read it from the last watermark
    if start is None:
        wm = read_watermark(default=DEFAULT_START)
        start = str(date.fromisoformat(wm) - timedelta(days=OVERLAP_DAYS))
        logger.info("Incremental run: resuming from watermark %s with %s-day overlap", wm, OVERLAP_DAYS)
    if end is None:
        # Yesterday
        end = str(date.today() - timedelta(days=1))

    j_data = load_data(filename)
    logger.info("Fetching data between %s and %s...", start, end)

    failed = fetch_all(j_data, start, end, sleep_d=5 if is_backfill else 1)

    if failed:
        raise RuntimeError(
            f"Extraction failed for {len(failed)}/{len(j_data)} cities: {failed} - watermark not advanced."
        )

    last = get_last_date(BRONZE)
    write_watermark(last)
    return {
        "cities": len(j_data), 
        "last_date": last, 
        "start": start,
        "end": end
    }


def main() -> None:

    args = get_parser()
    start, end = args.backfill if args.backfill else (None, None)

    try:
        stats = run_extract(start, end)
    except RuntimeError:
        logger.exception("Extract failed")
        raise SystemExit(1)
    logger.info("Extract complete: %s", stats)


if __name__ == "__main__":
    setup_logging() 
    main()
    