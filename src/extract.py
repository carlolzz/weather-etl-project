
import requests
from requests import HTTPError
from typing import List, Optional
from tenacity import retry, stop_after_attempt, wait_exponential


BASE_URL:str = "https://archive-api.open-meteo.com/v1/archive"


@retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=2, min=2, max=60))
def fetch_city_weather_data(lat: float, lon: float, start, end) -> Optional[List]:

    # Check correct latitude and longitude values
    if (abs(lon) > 90 or abs(lat) > 180):    
        print(f"Please provide correct latitude and longitude coordinates.\n")
        return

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
        return r.json()
    except HTTPError as e:
        print(f"Request failed, exception details: {e}\n")


if __name__ == "__main__":
    # Milan, test
    data = fetch_city_weather_data(lat=45.46, lon=9.19, start="2026-07-01", end="2026-07-07")
    print(f"{len(data["hourly"]["time"])} hours")