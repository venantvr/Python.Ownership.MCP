import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

BACKSTAGE = os.environ.get("BACKSTAGE_URL", "http://127.0.0.1:17007")
TOKEN = os.environ.get("BACKSTAGE_TOKEN", "poc-read-token")

mcp = MCPServer("store-ownership-ro", instructions=(
    "Before changing a file outside the current context, call who_reviews. "
    "You say who must approve; you never approve in their place."))


def entities(**filters: str) -> list[dict]:
    """Entities of the Backstage catalog that match every filter."""
    query = ",".join(f"{key.replace('__', '.')}={value}" for key, value in filters.items())
    request = Request(f"{BACKSTAGE}/api/catalog/entities?{urlencode({'filter': query})}",
                      headers={"Authorization": f"Bearer {TOKEN}"})
    try:
        with urlopen(request, timeout=3) as response:
            return json.load(response)
    except HTTPError as error:
        raise ToolError(f"Backstage refused the request (HTTP {error.code}). Check BACKSTAGE_TOKEN.") from None
    except (URLError, TimeoutError):
        raise ToolError("Backstage unreachable. Run: docker compose up -d --wait") from None


def team_card(reference: str) -> dict:
    """Team card reduced to an ALLOW LIST of fields: the on-call phone number never gets out."""
    name = reference.rsplit("/", 1)[-1]
    found = entities(kind="group", metadata__name=name)
    if not found:
        raise ToolError(f"Unknown team: {name}.")
    notes = found[0]["metadata"]["annotations"]
    return {"team": name, "mission": found[0]["metadata"].get("description", ""),
            **{field: notes.get(f"shop.example/{field}", "") for field in ("team-topology", "channel", "lead", "backup")}}


def component_card(component: dict) -> dict:
    return {"component": component["metadata"]["name"], "role": component["metadata"].get("description", ""),
            "owner": team_card(component["spec"]["owner"])}


@mcp.tool()
def list_components() -> list[dict]:
    """Every component of the system and the team that owns it."""
    return [{"component": c["metadata"]["name"], "role": c["metadata"].get("description", ""),
             "team": c["spec"]["owner"].rsplit("/", 1)[-1]} for c in entities(kind="component")]


@mcp.tool()
def read_owner(component: str) -> dict:
    """The team that owns a component: mission, channel, lead, backup, Team Topologies type."""
    found = entities(kind="component", metadata__name=component)
    if not found:
        raise ToolError(f"Unknown component: {component}. Call list_components.")
    return component_card(found[0])


@mcp.tool()
def who_reviews(files: list[str]) -> dict:
    """For a list of changed files: which teams must approve, and which files have no owner?"""
    folders = {f: c for c in entities(kind="component")
               for f in c["metadata"]["annotations"].get("shop.example/folders", "").split(",") if f}
    reviews: dict[str, dict] = {}
    orphans = []
    for file in files[:500]:
        candidates = [f for f in folders if file.startswith(f)]
        if not candidates:
            orphans.append(file)
            continue
        component = folders[max(candidates, key=len)]  # the most specific folder wins
        name = component["metadata"]["name"]
        reviews.setdefault(name, {**component_card(component), "files": []})["files"].append(file)
    return {"reviews_needed": list(reviews.values()), "without_owner": orphans}


@mcp.tool()
def who_to_notify(component: str) -> list[dict]:
    """Teams with a component that depends on this one: notify them before a visible change."""
    read_owner(component)  # refuses an unknown name
    reference = f"component:default/{component}"
    return [component_card(c) for c in entities(kind="component") if reference in c["spec"].get("dependsOn", [])]


if __name__ == "__main__":
    mcp.run()
