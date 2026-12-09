from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.clients.weather import Reading, WeatherUnavailable
from app.core.config import VERSION
from app.services.operations import database_ready, external_ready

router = APIRouter(tags=["Operations"])


@router.get("/health")
def health(request: Request):
    ready = database_ready(request.app.state.engine)
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"status": "healthy" if ready else "unhealthy", "database": "up" if ready else "down"},
    )


@router.get("/status")
def status(request: Request):
    db = database_ready(request.app.state.engine)
    external = external_ready(request.app.state.weather)
    state = "unhealthy" if not db else "healthy" if external else "degraded"
    return JSONResponse(
        status_code=200 if db else 503,
        content={
            "status": state,
            "version": VERSION,
            "release": request.app.state.settings.release,
            "checks": {
                "application": "up",
                "database": "up" if db else "down",
                "external_api": "up" if external else "down",
            },
        },
    )


@router.get("/weather", response_model=Reading)
def weather(request: Request):
    try:
        return request.app.state.weather()
    except WeatherUnavailable:
        raise HTTPException(503, "Weather temporarily unavailable") from None
