"""Trigger one exact-commit deploy and wait for that deploy ID."""

import os
import re
import sys
from time import monotonic, sleep

import httpx

SHA = re.compile(r"[0-9a-f]{40}")
HOOK_PATH = re.compile(r"/deploy/(srv-[A-Za-z0-9]+)")
DEPLOY_ID = re.compile(r"dep-[A-Za-z0-9]+")
ACTIVE = {"created", "queued", "build_in_progress", "pre_deploy_in_progress", "update_in_progress"}
API_ROOT = "https://api.render.com/v1"


class DeployError(Exception):
    pass


def deploy(client, hook, api_key, expected, *, clock=monotonic, pause=sleep, wait_seconds=600):
    if not SHA.fullmatch(expected) or not api_key:
        raise DeployError("Supply a full EXPECTED_RELEASE and a Render API token")
    try:
        url = httpx.URL(hook)
    except httpx.InvalidURL:
        raise DeployError("Use the service's HTTPS Render deploy hook") from None
    path = HOOK_PATH.fullmatch(url.path)
    if (
        url.scheme != "https" or url.host != "api.render.com" or url.port not in {None, 443}
        or url.userinfo or url.fragment or not path or not url.params.get("key")
    ):
        raise DeployError("Use the service's HTTPS Render deploy hook")
    service_id = path[1]
    try:
        # A timeout during the POST has an uncertain outcome. Never retry the trigger.
        started = client.post(url.copy_merge_params({"ref": expected}))
        if started.status_code != 200:
            raise DeployError(
                f"Hook returned HTTP {started.status_code}. Check Render Events before any retry"
            )
        deploy_id = started.json()["deploy"]["id"]
        if not isinstance(deploy_id, str) or not DEPLOY_ID.fullmatch(deploy_id):
            raise DeployError("Hook did not identify a deploy. Check Render Events")
    except (ValueError, TypeError, KeyError, httpx.HTTPError):
        raise DeployError("Hook could not be confirmed. Check Render Events before any retry") from None

    target = f"{API_ROOT}/services/{service_id}/deploys/{deploy_id}"
    deadline = clock() + wait_seconds
    while clock() < deadline:
        remaining = deadline - clock()
        try:
            response = client.get(
                target, headers={"Authorization": f"Bearer {api_key}"}, timeout=min(8, remaining)
            )
            if response.status_code not in {429, 500, 502, 503, 504}:
                response.raise_for_status()
                record = response.json()
                if record["id"] != deploy_id:
                    raise DeployError("Render returned a different deploy ID")
                status = record["status"]
                commit_id = (record.get("commit") or {}).get("id")
                if commit_id and commit_id != expected:
                    raise DeployError("Render returned a different commit")
                if status == "live":
                    if commit_id != expected:
                        raise DeployError("The live deploy has no verified commit")
                    print(f"Render deploy {deploy_id} is live at {expected}")
                    return
                if status not in ACTIVE:
                    raise DeployError("Render deploy ended unsuccessfully. Inspect Events")
        except (httpx.TimeoutException, httpx.NetworkError):
            pass  # Retry reading this exact deploy, never the write request.
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise DeployError("Could not read the deploy status. Check token and Render Events") from None
        pause(max(0, min(4, deadline - clock())))
    raise DeployError("Timed out waiting for this deploy. Inspect Render Events before retrying")


def main():
    try:
        with httpx.Client(timeout=10, follow_redirects=False, trust_env=False) as client:
            deploy(
                client,
                os.environ.get("RENDER_DEPLOY_HOOK_URL", ""),
                os.environ.get("RENDER_API_KEY", ""),
                os.environ.get("EXPECTED_RELEASE", ""),
            )
    except DeployError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
