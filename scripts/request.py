"""Print one teaching API response without putting the key on the command line."""

import argparse
import json
import os
import sys

import httpx

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("method", choices=("GET", "POST", "PATCH", "DELETE"))
parser.add_argument("path")
parser.add_argument("--auth", action="store_true")
parser.add_argument("--json", dest="payload", type=json.loads)
parser.add_argument("--expect", type=int)
args = parser.parse_args()

base = httpx.URL(os.environ.get("BASE_URL", "http://127.0.0.1:8000"))
if base.scheme != "https" and not (
    base.scheme == "http" and base.host in {"localhost", "127.0.0.1", "::1"}
):
    sys.exit("Use your own HTTPS service URL or loopback HTTP")
if not base.host or base.userinfo or base.query or base.fragment or base.path not in {"", "/"}:
    sys.exit("BASE_URL must be the origin of your service")
if not args.path.startswith("/") or args.path.startswith("//") or "\\" in args.path:
    sys.exit("Supply an absolute path on the configured service")
headers = {}
if args.auth:
    key = os.environ.get("API_KEY", "")
    if not key:
        sys.exit("Load API_KEY before an authorised request")
    headers["X-API-Key"] = key
try:
    with httpx.Client(base_url=base, timeout=10, trust_env=False) as client:
        response = client.request(args.method, args.path, headers=headers, json=args.payload)
except httpx.HTTPError:
    sys.exit("Request failed. Check service address, status and logs")
print(f"HTTP {response.status_code}")
if response.content:
    print(response.text)
if args.expect is not None and response.status_code != args.expect:
    sys.exit(1)
