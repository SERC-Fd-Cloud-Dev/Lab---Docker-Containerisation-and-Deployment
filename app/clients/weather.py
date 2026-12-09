"""Normalise a current Open-Meteo reading for fixed training coordinates."""

from datetime import datetime, UTC
import logging
from math import isfinite

import httpx
from pydantic import BaseModel

log = logging.getLogger("equipment")
URL = "https://api.open-meteo.com/v1/forecast"
PARAMS = {"latitude": 54.60, "longitude": -5.93, "current": "temperature_2m", "timezone": "UTC"}


class WeatherUnavailable(Exception):
    pass


class Reading(BaseModel):
    temperature_c: float
    observed_at: datetime


def fetch_weather(client: httpx.Client) -> Reading:
    try:
        response = client.get(URL, params=PARAMS)
        response.raise_for_status()
        current = response.json()["current"]
        temperature = current["temperature_2m"]
        if type(temperature) not in {int, float} or not isfinite(temperature):
            raise ValueError
        timestamp = datetime.fromisoformat(current["time"])
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        return Reading(temperature_c=temperature, observed_at=timestamp.astimezone(UTC))
    except (httpx.HTTPError, KeyError, TypeError, ValueError, OverflowError):
        log.warning("Optional weather reading unavailable")
        raise WeatherUnavailable from None


def current_weather() -> Reading:
    with httpx.Client(timeout=httpx.Timeout(1.5, connect=1.0), trust_env=False) as client:
        return fetch_weather(client)
