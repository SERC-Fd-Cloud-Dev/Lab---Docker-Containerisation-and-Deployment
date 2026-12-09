import httpx
import pytest

from scripts.deploy_render import DeployError, deploy

EXPECTED = "a" * 40
HOOK = "https://api.render.com/deploy/srv-demo?key=dummy"
DEPLOY_PATH = "/v1/services/srv-demo/deploys/dep-teaching"


def test_tracks_one_deploy_and_full_commit():
    stages = iter(["build_in_progress", "live"])
    seen = []

    def render(request):
        seen.append(request.method)
        if request.method == "POST":
            assert request.url.params["ref"] == EXPECTED
            assert "Authorization" not in request.headers
            return httpx.Response(200, json={"deploy": {"id": "dep-teaching"}})
        assert request.url.path == DEPLOY_PATH
        assert request.headers["Authorization"] == "Bearer dummy-api-token"
        return httpx.Response(200, json={
            "id": "dep-teaching", "status": next(stages), "commit": {"id": EXPECTED}
        })

    with httpx.Client(transport=httpx.MockTransport(render)) as client:
        deploy(client, HOOK, "dummy-api-token", EXPECTED, pause=lambda _: None)
    assert seen == ["POST", "GET", "GET"]


@pytest.mark.parametrize("status,commit,expected_message", [
    ("live", "b" * 40, "different commit"),
    ("build_failed", EXPECTED, "unsuccessfully"),
])
def test_fails_closed_against_stale_or_failed_deployment(status, commit, expected_message):
    def render(request):
        if request.method == "POST":
            return httpx.Response(200, json={"deploy": {"id": "dep-teaching"}})
        return httpx.Response(200, json={"id": "dep-teaching", "status": status, "commit": {"id": commit}})

    with httpx.Client(transport=httpx.MockTransport(render)) as client:
        with pytest.raises(DeployError, match=expected_message):
            deploy(client, HOOK, "dummy-api-token", EXPECTED)


def test_accepted_without_id_is_not_live():
    def render(request):
        assert request.method == "POST"
        return httpx.Response(202)

    with httpx.Client(transport=httpx.MockTransport(render)) as client:
        with pytest.raises(DeployError, match="202"):
            deploy(client, HOOK, "dummy-api-token", EXPECTED)
