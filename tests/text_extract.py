
import pytest, requests
from unittest.mock import patch, MagicMock
from src.extract import fetch_city_weather_data


def _mock_response(json_data, status=200):
    m = MagicMock()
    m.json_return_value = json_data
    m.raise_for_status.side_effect = (
        None if status < 400 else requests.HTTPError(f"{status}")
    )
    return m


def test_returns_hourly_data(milan):
    lat, lon = milan
    fake = {"hourly": {"time": ["2026-07-01T00:00"] * 168}}
    with patch("src.extract.requests.get", return_value=_mock_response(fake)):
        data = fetch_city_weather_data(lat, lon, "2026-07-01", "2026-07-07")
    assert len(data["hourly"]["time"]) == 168


def test_invalid_coordinates_raise():
    with pytest.raises(ValueError):
        fetch_city_weather_data(999, 999, "2026-07-01", "2026-07-07")


def test_http_error_propagates_after_retries(milan):
    lat, lon = milan
    with patch("src.extract.requests.get", return_value=_mock_response({}, 500)):
        with pytest.raises(requests.HTTPError):
            fetch_city_weather_data(lat, lon, "2026-07-01", "2026-07-07")

@pytest.mark.integration
def test_real_api_call(milan):
    lat, lon = milan
    data = fetch_city_weather_data(lat, lon, "2026-07-01", "2026-07-07")
    assert len(data["hourly"]["time"]) == 168


# def test_fetch_milan_one_week() -> None:
#     # Milan, test
#     fixed_date = "2026-07-01"
#     cities = cities()
# 
#     assert isinstance(_cities, dict) and _cities, "Error, the cities json data is missing or empty."
#     lat, lon = _cities["Milan"]
# 
#     data = fetch_city_weather_data(lat=lat, lon=lon, start=fixed_date, end=fixed_date)
#     assert len(data["hourly"]["time"]) == 168, "Error, this API call should return with 168 hours of valid data."