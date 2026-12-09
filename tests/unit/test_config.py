import pytest

from app.core.config import database_url

@pytest.mark.parametrize("prefix", ["postgres", "postgresql", "postgresql+psycopg"])
def test_postgres_url_and_password(monkeypatch, prefix):
    monkeypatch.setenv("DATABASE_URL", f"{prefix}://user:dummy%40key@database/db")
    url = database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.password == "dummy@key"


def test_production_cannot_use_sqlite(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./local.db")
    with pytest.raises(ValueError, match="PostgreSQL"):
        database_url()
