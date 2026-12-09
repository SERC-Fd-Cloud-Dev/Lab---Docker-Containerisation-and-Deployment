import httpx
import pytest

from app.clients.weather import WeatherUnavailable, fetch_weather


def make_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_normalises_current_reading():
    with make_client(lambda request: httpx.Response(
        200, json={"current": {"temperature_2m": 12.5, "time": "2026-01-01T12:00"}}
    )) as client:
        observation = fetch_weather(client)
    assert observation.temperature_c == 12.5
    assert observation.observed_at.isoformat() == "2026-01-01T12:00:00+00:00"


def test_malformed_reading_is_unavailable():
    with make_client(lambda _: httpx.Response(200, json={"current": {}})) as client:
        with pytest.raises(WeatherUnavailable):
            fetch_weather(client)


def test_timeout_is_unavailable():
    def timeout(_: httpx.Request):
        raise httpx.ReadTimeout("mock timeout")

    with make_client(timeout) as client:
        with pytest.raises(WeatherUnavailable):
            fetch_weather(client)
