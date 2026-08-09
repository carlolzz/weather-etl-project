
import requests
from requests import HTTPError
from typing import List, Optional
from tenacity import retry, stop_after_attempt, wait_exponential
import time
import logging
import json


BASE_URL:str = "https://archive-api.open-meteo.com/v1/archive"
START_DATE = "2020-08-08"
END_DATE = "2026-08-08"


logger = logging.getLogger(__name__)


# Load cities and corresponding (lat, lon) touples as keys
def load_data(filename) -> List[dict]:
    with open(file=filename, mode='r', encoding='utf-8') as f:
        j_data = json.load(f)
    return j_data


@retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=2, min=2, max=60))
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


def fetch_all(j_data: List[dict]) -> None:

    # Result that will hold all json data that will be written to parquet files
    result = list[dict]
    if not j_data:
        logger.warning("Can't perform the multiple API calls with empty data.")
        return

    for d in j_data:
        lat = d["lat"]
        lon = d["lon"]
        req_data = fetch_city_weather_data(lat, lon, START_DATE, END_DATE)
        result.append(req_data)
        # logging here...

    return result
    # Then write_all_parquet will write all parquet files
    # raise NotImplementedError("Not implemented yet.")


if __name__ == "__main__":

    filename = "json_data/cities_geodata.json"
    j_data = load_data(filename)
    fetch_all(j_data)
    # fetch_all