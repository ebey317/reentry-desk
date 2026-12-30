# reentry-desk

> **⚠️ Legacy / No longer maintained**
>
> This repository is no longer under active development. The code remains available for reference, but no new features, bug fixes, or dependency updates are planned.
An MCP server + HTTP bridge for managing client intake and form completion across reentry programs. Built to pair with browser automation tools so case workers can onboard clients and fill program forms without touching a database.

[![License: All rights reserved](https://img.shields.io/badge/License-All%20rights%20reserved-red.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](requirements.txt)
[![MCP](https://img.shields.io/badge/MCP-FastMCP-green)](https://github.com/modelcontextprotocol)

## What It Does

Reentry programs (housing, SNAP, SSI, ID replacement, job applications) each have their own intake forms. `reentry-desk` gives a single, small backend that exposes six reusable operations:

| Tool | Purpose |
|---|---|
| `create_client` | Create a new client profile stored as JSON |
| `get_client` | Retrieve a client profile by ID or name |
| `list_forms` | Return pending and completed forms for a client |
| `fill_form` | Return a merged client + template handoff payload for browser autofill |
| `mark_complete` | Mark a form completed and log a timestamp |
| `get_status` | Show overall completion status for a client |

Profiles live in `clients/` and templates live in `templates/` — no database, no cloud dependency, trivial to back up or version control.

## Architecture

```text
┌─────────────────────────────────────────────┐
│  MCP Client (Claude, Continue, Cursor, etc.) │
└──────────────┬──────────────────────────────┘
               │ stdio
┌──────────────▼──────────────────────────────┐
│  reentry-desk MCP server (server.py)         │
│  • create_client / get_client                │
│  • list_forms / fill_form                    │
│  • mark_complete / get_status                │
└──────────────┬──────────────────────────────┘
               │ reads/writes JSON
┌──────────────▼──────────────────────────────┐
│  clients/  +  templates/                     │
└─────────────────────────────────────────────┘
```

An optional HTTP bridge (`http_bridge.py`) exposes the same operations as REST endpoints on `http://localhost:8091` so a browser extension or web UI can call them via `fetch()`.

## Quick Start

```bash
git clone https://github.com/ebey317/reentry-desk.git
cd reentry-desk
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run the MCP server
python3 server.py

# Or run the HTTP bridge
python3 http_bridge.py
```

## MCP Client Configuration

Add this server to your MCP client config:

```json
{
  "mcpServers": {
    "reentry-desk": {
      "command": "python3",
      "args": ["/full/path/to/reentry-desk/server.py"]
    }
  }
}
```

## HTTP Bridge Endpoints

With `http_bridge.py` running on port `8091`:

| Method | Endpoint | Description |
|---|---|---|
| `GET`  | `/api/health` | Health check |
| `GET`  | `/api/clients` | List client IDs |
| `POST` | `/api/clients` | Create a client (`{"name": "Jane Doe"}`) |
| `GET`  | `/api/clients/<id>` | Get a client |
| `GET`  | `/api/clients/<id>/forms` | Return handoff payload for the next pending form |
| `POST` | `/api/clients/<id>/forms/<form_name>` | Return handoff payload for a specific form |
| `POST` | `/api/clients/<id>/forms/<form_name>/complete` | Mark a form complete |
| `GET`  | `/api/clients/<id>/status` | Get completion status |
| `POST` | `/api/clients/<id>/forms/<form_name>/undo` | Revert a form to pending |

## Templates

Templates in `templates/` define form fields and required fields. `base.json` holds shared fields (name, address, contact info) that every form inherits automatically.

```json
{
  "title": "Housing Intake",
  "fields": {
    "current_shelter": "string",
    "monthly_income": "number"
  },
  "required_fields": ["current_shelter", "monthly_income"]
}
```

## Testing

```bash
make install
make test
```

## Roadmap

- [x] MCP server with six tools
- [x] JSON profile + template storage
- [x] `base.json` shared-field merging
- [x] HTTP bridge for browser UI integration
- [ ] CSV export for case-management imports
- [ ] Encrypted at-rest profiles
- [ ] Multi-language template support

## License

Copyright © 2026 Master AI (Elijah Wilkins). All rights reserved. See [LICENSE](LICENSE).