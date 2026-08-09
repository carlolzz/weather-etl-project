
from extract import fetch_city_weather_data, load_data
from write_parquet import to_bronze
import json


def test_first_write_to_bronze():
    # Test, with city name as Milan
    fixed_date = "2026-08-05"
    cities = load_data("json_data/cities_geodata.json")

    assert isinstance(cities, dict) and cities, "Error, the cities json data is missing or empty."

    lat, lon = cities["Milan"]
    raw = fetch_city_weather_data(lat=lat, lon=lon, start=fixed_date, end=fixed_date)
    to_bronze(raw, "Milan")