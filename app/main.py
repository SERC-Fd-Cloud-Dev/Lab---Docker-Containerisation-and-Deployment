"""Compose the service and attach its runtime dependencies."""

from collections.abc import Callable
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api import equipment, operations
from app.clients.weather import Reading, current_weather
from app.core.config import Settings, VERSION
from app.db.session import make_engine

log = logging.getLogger("equipment")


def create_app(
    settings: Settings | None = None, weather: Callable[[], Reading] = current_weather
) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = make_engine(settings.database)
    log.setLevel(settings.log_level.upper())
    if not log.handlers:
        log.addHandler(logging.StreamHandler())
        log.propagate = False

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        log.info("Equipment API initialised in %s mode", settings.app_env if settings.app_env in {"production", "development", "test"} else "custom")
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Equipment Status API", version=VERSION, lifespan=lifespan, redoc_url=None)
    app.state.settings = settings
    app.state.engine = engine
    app.state.weather = weather
    app.include_router(operations.router)
    app.include_router(equipment.router)

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(_: Request, __: SQLAlchemyError):
        log.warning("Equipment database operation failed")
        return JSONResponse(status_code=503, content={"detail": "Database temporarily unavailable"})

    return app
