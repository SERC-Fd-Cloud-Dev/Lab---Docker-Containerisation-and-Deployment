"""Dependency shared by the protected equipment routes."""

from secrets import compare_digest
from typing import Annotated

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader

header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(request: Request, key: Annotated[str | None, Security(header)]) -> None:
    expected = request.app.state.settings.api_key
    if key is None or not compare_digest(key.encode(), expected.encode()):
        raise HTTPException(401, "Valid API key required")
