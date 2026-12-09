"""One connection per short-lived session or readiness check."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool, StaticPool


def make_engine(url: URL) -> Engine:
    if url.get_backend_name() == "sqlite":
        pool = StaticPool if url.database == ":memory:" else NullPool
        return create_engine(
            url, poolclass=pool, connect_args={"check_same_thread": False, "timeout": 2}
        )
    return create_engine(
        url,
        poolclass=NullPool,
        connect_args={
            "connect_timeout": 2,
            "options": "-c statement_timeout=1500 -c lock_timeout=1500",
        },
    )


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


DatabaseSession = Annotated[Session, Depends(get_session)]
