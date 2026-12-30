# Who owns what

An MCP server that tells the agent **which team owns a component, who must approve a change, and whom to warn**.

The agent fixes a bug and touches three folders on the way. Two of them belong to other teams. In most companies the answer to “who should review this?” is in the head of one person, or in a Backstage portal the agent cannot see.

## Start

```bash
./setup.sh                  # starts a light stand-in for the Backstage Catalog API and installs the server
.venv/bin/python demo.py    # plays the agent, scene by scene
```

You need Docker and Python 3.10 or later. Port used: `127.0.0.1:17007`. To stop and erase everything: `docker compose down -v`.

Then open this folder with Claude Code (`.mcp.json`) or VS Code (`.vscode/mcp.json`) and ask:

- *Who owns the payment service?*
- *My change touches these files: who must approve it?*
- *I am changing Payment's API: which teams should I warn?*

Excerpt of `demo.py`:

```text
Who owns payment?
  call     : read_owner({'component': 'payment'})
  {
    "component": "payment",
    "role": "Collect and refund",
    "owner": {
      "team": "payment-team",
      "mission": "Master the complexity of banking",
      "team-topology": "complicated-subsystem",
      "channel": "#payment",
      "lead": "@payment-lead",
      "backup": "@payment-backup"
    }
  }
  remember : Lead, backup and channel. The on-call phone number is in Backstage, but the server withholds it.
```

## How it works

```mermaid
flowchart LR
  agent["Agent"] --> mcp["MCP server<br/>allow list of fields"] -->|"read token"| backstage[("Backstage<br/>teams and components")]
  mcp -.-x phone["On-call phone numbers"]
```

| Tool | Use |
| --- | --- |
| `list_components` | Every component of the system and the team that owns it. |
| `read_owner` | The team that owns a component: mission, channel, lead, backup, Team Topologies type. |
| `who_reviews` | For a list of changed files: which teams must approve, and which files have no owner? |
| `who_to_notify` | Teams with a component that depends on this one: notify them before a visible change. |

Everything is in [`mcp_ownership_ro.py`](mcp_ownership_ro.py). The data is fictional: a small online shop.

## Who guarantees read-only access?

The Backstage token, which can only read. The server adds a second filter: an allow list of fields. The on-call phone numbers are in Backstage, but never reach the agent. `check_lock.py` proves both.

```bash
.venv/bin/python check_lock.py    # tries to write without going through the MCP server
```

A sentence such as “you must not write” in a prompt guarantees nothing. And read only does not mean harmless, because whatever is read is sent to an LLM:

| Risk | Here | Answer |
| --- | --- | --- |
| Information disclosure | Personal data leaves for an LLM | Allow list of fields: a new field stays hidden until someone adds it |
| Spoofing | Someone steals the token | It only reads, and is sent to Backstage only. Keep the real one out of the repository |
| Repudiation | “The agent said it was approved” | The agent says who must approve. It never approves |

## The gate stays in CI

This project has no `check_ci.py`: the gate already exists in your forge. Use `CODEOWNERS` and required reviews. The MCP server helps the agent ask the right person earlier.

## Use it for real

Set `BACKSTAGE_URL` and `BACKSTAGE_TOKEN`, then replace the `shop.example/...` annotations with yours. The paths and the answer shapes are those of the real Catalog API. It was not tested against a real Backstage.

**Do not install it if** you have a single repository: a `CODEOWNERS` file already answers, and the agent can read it.

## Limits

- `init/backstage.py` is a stand-in: a full Backstage would take minutes to build for the same demonstration.
- Ownership by folder is simple. A file shared by two teams will show only one of them.

---

Same family: [EventCatalog](https://github.com/venantvr/Python.EventCatalog.MCP) · [ReadModel](https://github.com/venantvr/Python.ReadModel.MCP) · [ContextMap](https://github.com/venantvr/Python.ContextMap.MCP) · [Glossary](https://github.com/venantvr/Python.Glossary.MCP) · [Coupling](https://github.com/venantvr/Python.Coupling.MCP) · [ADR](https://github.com/venantvr/Python.ADR.MCP)

Teaching code, with the passwords and tokens of a local demonstration. Not production-ready.
