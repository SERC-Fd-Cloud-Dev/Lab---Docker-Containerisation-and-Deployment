from datetime import datetime, UTC

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.clients.weather import Reading, WeatherUnavailable
from app.main import create_app

PAYLOAD = {"name": "Outdoor pump", "location": "Training yard", "status": "operational"}
AUTH = {"X-API-Key": "equipment-local-test"}


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("API_KEY", AUTH["X-API-Key"])
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)
    command.upgrade(Config("alembic.ini"), "head")

    def weather():
        return Reading(temperature_c=11.0, observed_at=datetime(2026, 1, 1, tzinfo=UTC))

    return create_app(weather=weather)


def test_crud_validation_and_protection(app):
    with TestClient(app) as client:
        assert client.get("/equipment").json() == []
        invalid = {**PAYLOAD, "name": "   "}
        assert client.post("/equipment", json=invalid, headers=AUTH).status_code == 422
        for headers in ({}, {"X-API-Key": "incorrect"}):
            assert client.post("/equipment", json=PAYLOAD, headers=headers).status_code == 401
        assert client.get("/equipment").json() == []
        created = client.post("/equipment", json=PAYLOAD, headers=AUTH)
        assert created.status_code == 201
        record = created.json()
        assert type(record["id"]) is int
        assert record == {**PAYLOAD, "id": record["id"]}
        path = f"/equipment/{record['id']}"
        assert client.get(path).json() == record
        assert client.patch(path, json={"status": "maintenance"}).status_code == 401
        assert client.patch(path, json={"location": None}, headers=AUTH).status_code == 422
        assert client.patch(path, json={"status": "maintenance"}, headers=AUTH).json()["status"] == "maintenance"
        assert client.delete(path).status_code == 401
        assert client.delete(path, headers=AUTH).status_code == 204
        assert client.get(path).status_code == 404


def test_health_is_independent_of_external_service(app):
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "healthy", "database": "up"}
        assert client.get("/status").json() == {
            "status": "healthy",
            "version": "1.0.0",
            "release": "local",
            "checks": {"application": "up", "database": "up", "external_api": "up"},
        }
        assert client.get("/weather").json() == {
            "temperature_c": 11.0, "observed_at": "2026-01-01T00:00:00Z"
        }

        def outage():
            raise WeatherUnavailable

        app.state.weather = outage
        assert client.get("/health").status_code == 200
        status = client.get("/status")
        assert status.status_code == 200
        assert status.json()["status"] == "degraded"
        assert status.json()["checks"]["external_api"] == "down"
        assert client.get("/weather").status_code == 503


def test_database_down_is_unhealthy(app, monkeypatch):
    from sqlalchemy.exc import OperationalError

    def offline():
        raise OperationalError(None, None, RuntimeError("private internal detail"))

    monkeypatch.setattr(app.state.engine, "connect", offline)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 503
        response = client.get("/status")
        assert response.status_code == 503
        assert response.json()["checks"]["database"] == "down"
        assert "private internal detail" not in response.text
