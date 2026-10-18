#!/usr/bin/env python3
"""
reentry-desk: MCP server for managing client intake and form completion.
6 tools for creating clients, tracking forms, and managing completion status.
"""

import json
from datetime import datetime
from pathlib import Path

from mcp.server.mcpserver import MCPServer

# Paths
BASE_DIR = Path(__file__).parent
CLIENTS_DIR = BASE_DIR / "clients"
TEMPLATES_DIR = BASE_DIR / "templates"
CLIENTS_DIR.mkdir(exist_ok=True)
TEMPLATES_DIR.mkdir(exist_ok=True)

mcp = MCPServer("reentry-desk")

KNOWN_FORMS = [
    "snap_enrollment",
    "housing_intake",
    "job_application",
    "ssi",
    "id_replacement",
]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def load_client(client_id: str) -> dict | None:
    """Load client profile by ID or name."""
    path = CLIENTS_DIR / f"{client_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    # Search by name
    for f in CLIENTS_DIR.glob("*.json"):
        profile = json.loads(f.read_text())
        if profile.get("name", "").lower() == client_id.lower():
            return profile
    return None


def save_client(profile: dict) -> None:
    """Save client profile to JSON file."""
    path = CLIENTS_DIR / f"{profile['id']}.json"
    path.write_text(json.dumps(profile, indent=2))


def load_template(form_name: str) -> dict | None:
    """Load form template by name, merged with base.json shared fields.

    base.json fields come first; the specific template's fields override/extend.
    Templates named 'base' are returned raw (no self-merge).
    """
    path = TEMPLATES_DIR / f"{form_name}.json"
    if not path.exists():
        return None
    template = json.loads(path.read_text())
    if form_name == "base":
        return template

    base_path = TEMPLATES_DIR / "base.json"
    if base_path.exists():
        base = json.loads(base_path.read_text())
        # Merge: base fields first, template-specific fields extend/override
        merged_fields = {**base.get("fields", {}), **template.get("fields", {})}
        # Required fields: union of both lists
        merged_required = list(dict.fromkeys(
            base.get("required_fields", []) + template.get("required_fields", [])
        ))
        template = {**template, "fields": merged_fields, "required_fields": merged_required}

    return template


# ---------------------------------------------------------------------------
# tools
# ---------------------------------------------------------------------------

@mcp.tool()
def create_client(
    name: str,
    contact_email: str = "",
    phone: str = "",
    notes: str = "",
) -> str:
    """Create a new client and build intake profile. Saves to clients/ directory."""
    client_id = name.lower().replace(" ", "_")
    if load_client(client_id):
        return f"Client '{name}' already exists (ID: '{client_id}'). Use get_client to retrieve."

    profile = {
        "id": client_id,
        "name": name,
        "contact_email": contact_email,
        "phone": phone,
        "notes": notes,
        "created_at": datetime.now().isoformat(),
        "completed_forms": [],
        "form_status": {f: "pending" for f in KNOWN_FORMS},
    }
    save_client(profile)
    return f"Client '{name}' created with ID '{client_id}'."


@mcp.tool()
def get_client(client_id: str) -> str:
    """Retrieve client profile by ID or name."""
    profile = load_client(client_id)
    if not profile:
        return f"Client '{client_id}' not found."
    return json.dumps(profile, indent=2)


@mcp.tool()
def list_forms(client_id: str) -> str:
    """Return which forms the client still needs completed."""
    profile = load_client(client_id)
    if not profile:
        return f"Client '{client_id}' not found."

    statuses = profile.get("form_status", {})
    pending = [f for f, s in statuses.items() if s == "pending"]
    completed = [f for f, s in statuses.items() if s == "completed"]

    lines = [f"Client: {profile['name']}"]
    lines.append(f"\nPending ({len(pending)}):")
    for f in pending:
        lines.append(f"  - {f}")
    lines.append(f"\nCompleted ({len(completed)}):")
    for f in completed:
        lines.append(f"  - {f}")
    return "\n".join(lines)


@mcp.tool()
def fill_form(client_id: str, form_name: str) -> str:
    """Pass client profile + form template to browser layer for autofill.
    Returns the merged handoff payload ready for browser automation."""
    profile = load_client(client_id)
    if not profile:
        return f"Client '{client_id}' not found."
    template = load_template(form_name)
    if not template:
        available = [p.stem for p in TEMPLATES_DIR.glob("*.json")]
        return f"Template '{form_name}' not found. Available: {available}"

    handoff = {
        "client": profile,
        "form": form_name,
        "template": template,
        "timestamp": datetime.now().isoformat(),
    }
    return json.dumps(handoff, indent=2)


@mcp.tool()
def mark_complete(client_id: str, form_name: str) -> str:
    """Log form as done with timestamp."""
    profile = load_client(client_id)
    if not profile:
        return f"Client '{client_id}' not found."
    if form_name not in profile.get("form_status", {}):
        return f"Form '{form_name}' not recognized. Known forms: {KNOWN_FORMS}"

    profile["form_status"][form_name] = "completed"
    # Append to completed log if not already there
    already = [e["form"] for e in profile.get("completed_forms", [])]
    if form_name not in already:
        profile.setdefault("completed_forms", []).append(
            {"form": form_name, "completed_at": datetime.now().isoformat()}
        )
    save_client(profile)
    return f"Form '{form_name}' marked complete for '{profile['name']}'."


@mcp.tool()
def get_status(client_id: str) -> str:
    """Return full pipeline status for a client."""
    profile = load_client(client_id)
    if not profile:
        return f"Client '{client_id}' not found."

    statuses = profile.get("form_status", {})
    total = len(statuses)
    done = sum(1 for s in statuses.values() if s == "completed")

    lines = [
        "CLIENT PIPELINE STATUS",
        "======================",
        f"Name:    {profile['name']}",
        f"ID:      {profile['id']}",
        f"Created: {profile.get('created_at', 'N/A')}",
        f"Contact: {profile.get('contact_email', 'N/A')} | {profile.get('phone', 'N/A')}",
        f"\nProgress: {done}/{total} forms completed",
        "\nForm Status:",
    ]
    for form, status in sorted(statuses.items()):
        mark = "✓" if status == "completed" else "○"
        lines.append(f"  {mark} {form}: {status}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
