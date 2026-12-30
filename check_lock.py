"""Proves two things: the token can only read, and the MCP server holds personal data back."""
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mcp_ownership_ro import list_components, read_owner

BACKSTAGE = os.environ.get("BACKSTAGE_URL", "http://127.0.0.1:17007")
TOKEN = os.environ.get("BACKSTAGE_TOKEN", "poc-read-token")
ATTEMPTS = [
    ("read the catalog", "GET", TOKEN, True),
    ("read without a token", "GET", "", False),
    ("add a component", "POST", TOKEN, False),
    ("delete a component", "DELETE", TOKEN, False),
]

failures = 0
raw = ""
for what, method, token, allowed in ATTEMPTS:
    request = Request(f"{BACKSTAGE}/api/catalog/entities", method=method, data=None if method == "GET" else b"{}",
                      headers={"Authorization": f"Bearer {token}"})
    try:
        with urlopen(request, timeout=3) as response:
            code, raw = response.status, raw or response.read().decode()
    except HTTPError as error:
        code = error.code
    as_expected = (code == 200) == allowed
    failures += not as_expected
    print(f"{'ok' if as_expected else 'PROBLEM'}  {what:22} {method:6} -> HTTP {code}")

seen_by_agent = json.dumps([read_owner(c["component"]) for c in list_components()])
withheld = "+1 555" in raw and "+1 555" not in seen_by_agent
failures += not withheld
print(f"{'ok' if withheld else 'PROBLEM'}  on-call phone numbers: present in Backstage, "
      f"{'absent from' if withheld else 'PRESENT in'} what the agent sees")
raise SystemExit(1 if failures else 0)
