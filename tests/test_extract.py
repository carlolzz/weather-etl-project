
import pytest, requests
from unittest.mock import patch, MagicMock
from src.extract import fetch_city_weather_data
from tenacity import wait_none


"""
Mocking replaces requests.get with a fake that returns whatever you tell it, so you test your logic in isolation.
MagicMock is a stand-in object that auto-creates any attribute or method you access, and lets you script the return values:
"""


def _mock_response(json_data, status=200):
    m = MagicMock()
    # Calling m.json() returns json data
    # Calling raise_for_status does nothing? (200)
    m.json.return_value = json_data
    m.raise_for_status.side_effect = (
        None if status < 400 else requests.HTTPError(f"{status}")
    )
    return m


def test_returns_hourly_data(milan):
    lat, lon = milan
    fake = {"hourly": {"time": ["2026-07-01T00:00"] * 168}}
    # The return value is now m.json_return_value 
    # Instead of calling the actual function, we receive the mock value
    # Useful for testing logic
    with patch("src.extract.requests.get", return_value=_mock_response(fake)):
        data = fetch_city_weather_data(lat, lon, "2026-07-01", "2026-07-07")
    assert len(data["hourly"]["time"]) == 168


def test_invalid_coordinates_raise():
    with pytest.raises(ValueError):
        fetch_city_weather_data(999, 999, "2026-07-01", "2026-07-07")


def test_http_error_propagates_after_retries(milan):
    lat, lon = milan
    # We expect to receive a 500 http error, and see it retry
    fn = fetch_city_weather_data.retry_with(wait=wait_none())
    # retry_with gives a copy with different retry settings
    with patch("src.extract.requests.get", return_value=_mock_response({}, 500)):
        with pytest.raises(requests.HTTPError):
            fn(lat, lon, "2026-07-01", "2026-07-07")


@pytest.mark.integration
def test_real_api_call(milan):
    lat, lon = milan
    data = fetch_city_weather_data(lat, lon, "2026-07-01", "2026-07-07")
    assert len(data["hourly"]["time"]) == 168