"""Read runtime configuration for both the API and Alembic."""

from dataclasses import dataclass
import os
import re

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

VERSION = "1.0.0"
FULL_SHA = re.compile(r"[0-9a-f]{40}")


def database_url() -> URL:
    raw = os.environ.get("DATABASE_URL", "")
    try:
        url = make_url(raw)
        if url.get_backend_name() in {"postgres", "postgresql"}:
            if url.drivername in {"postgres", "postgresql"}:
                return url.set(drivername="postgresql+psycopg")
            return url
        if url.get_backend_name() == "sqlite" and url.database:
            if os.environ.get("APP_ENV") == "production":
                raise ValueError("Use PostgreSQL in production")
            return url
    except ArgumentError:
        pass
    raise ValueError("Set DATABASE_URL to a valid SQLite or PostgreSQL URL")


@dataclass(frozen=True)
class Settings:
    database: URL
    api_key: str
    app_env: str
    release: str
    log_level: str

    @classmethod
    def from_env(cls) -> "Settings":
        database = database_url()
        api_key = os.environ.get("API_KEY", "")
        if not api_key:
            raise ValueError("Set API_KEY in the runtime environment")
        git_commit = os.environ.get("RENDER_GIT_COMMIT", "")
        release = git_commit if FULL_SHA.fullmatch(git_commit) else "local"
        log_level = os.environ.get("LOG_LEVEL", "info").lower()
        if log_level not in {"debug", "info", "warning", "error", "critical"}:
            raise ValueError("Set LOG_LEVEL to debug, info, warning, error or critical")
        return cls(database, api_key, os.environ.get("APP_ENV", "development"), release, log_level)
