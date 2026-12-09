"""Dependency policy used by the operational routes."""

from collections.abc import Callable
import logging

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.clients.weather import Reading, WeatherUnavailable

log = logging.getLogger("equipment")


def database_ready(engine: Engine) -> bool:
    try:
        with engine.connect() as connection:
            return connection.execute(text("SELECT 1")).scalar_one() == 1
    except SQLAlchemyError:
        log.warning("Essential database check failed")
        return False


def external_ready(weather: Callable[[], Reading]) -> bool:
    try:
        weather()
        return True
    except WeatherUnavailable:
        return False
