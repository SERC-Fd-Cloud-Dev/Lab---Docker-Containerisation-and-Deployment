from time import monotonic, sleep

import httpx
import pytest


def test_platform_readiness(live_api):
    """Worked example. Add separate tests for the release and its behaviour."""
    deadline = monotonic() + 45
    while monotonic() < deadline:
        try:
            response = live_api.get("/health")
        except (httpx.TimeoutException, httpx.NetworkError):
            sleep(2)
            continue
        if response.status_code not in {502, 503, 504}:
            assert response.status_code == 200
            assert response.json() == {"status": "healthy", "database": "up"}
            return
        sleep(2)
    pytest.fail("Readiness did not become healthy within the cold-start allowance")
