"""A separate, opt-in suite sending real HTTP requests."""

import os

import httpx
import pytest


@pytest.fixture(scope="session")
def live_api():
    raw = os.environ.get("SMOKE_TEST_BASE_URL", "")
    url = httpx.URL(raw)
    loopback = (
        os.environ.get("SMOKE_ALLOW_HTTP_LOOPBACK") == "1"
        and url.scheme == "http" and url.host in {"localhost", "127.0.0.1", "::1"}
    )
    if (
        not url.host or (url.scheme != "https" and not loopback)
        or url.userinfo or url.query or url.fragment or url.path not in {"", "/"}
    ):
        pytest.fail("Set SMOKE_TEST_BASE_URL to your HTTPS origin; use opt-in for loopback")
    with httpx.Client(base_url=url, timeout=5, follow_redirects=False, trust_env=False) as client:
        yield client
