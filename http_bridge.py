#!/usr/bin/env python3
"""
reentry-desk HTTP bridge — exposes the 6 MCP tools as REST endpoints
so Pupil (browser UI) can call them via fetch().

Port: 8091
Run: python3 ~/projects/reentry-desk/http_bridge.py
"""

import json
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

BASE_DIR = Path(__file__).parent
CLIENTS_DIR = BASE_DIR / "clients"
TEMPLATES_DIR = BASE_DIR / "templates"
CLIENTS_DIR.mkdir(exist_ok=True)
TEMPLATES_DIR.mkdir(exist_ok=True)

KNOWN_FORMS = [
    "snap_enrollment",
    "housing_intake",
    "job_application",
    "ssi",
    "id_replacement",
]

app = Flask(__name__)
CORS(app)


# ---------------------------------------------------------------------------
# helpers (mirrors server.py exactly)
# ---------------------------------------------------------------------------

def load_client(client_id: str):
    path = CLIENTS_DIR / f"{client_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    for f in CLIENTS_DIR.glob("*.json"):
        profile = json.loads(f.read_text())
        if profile.get("name", "").lower() == client_id.lower():
            return profile
    return None


def save_client(profile: dict):
    path = CLIENTS_DIR / f"{profile['id']}.json"
    path.write_text(json.dumps(profile, indent=2))


def load_template(form_name: str):
    path = TEMPLATES_DIR / f"{form_name}.json"
    if not path.exists():
        return None
    template = json.loads(path.read_text())
    if form_name == "base":
        return template
    base_path = TEMPLATES_DIR / "base.json"
    if base_path.exists():
        base = json.loads(base_path.read_text())
        merged_fields = {**base.get("fields", {}), **template.get("fields", {})}
        merged_required = list(dict.fromkeys(
            base.get("required_fields", []) + template.get("required_fields", [])
        ))
        template = {**template, "fields": merged_fields, "required_fields": merged_required}
    return template


# ---------------------------------------------------------------------------
# routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return jsonify({"ok": True, "service": "reentry-desk"})


@app.get("/api/clients")
def list_clients():
    clients = []
    for f in sorted(CLIENTS_DIR.glob("*.json")):
        try:
            p = json.loads(f.read_text())
            statuses = p.get("form_status", {})
            done = sum(1 for s in statuses.values() if s == "completed")
            clients.append({"id": p["id"], "name": p["name"], "done": done, "total": len(statuses)})
        except Exception:
            continue
    return jsonify(clients)


@app.post("/api/clients")
def create_client():
    data = request.get_json(force=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "name required"}), 400

    client_id = name.lower().replace(" ", "_")
    if load_client(client_id):
        return jsonify({"error": f"Client '{name}' already exists"}), 409

    profile = {
        "id": client_id,
        "name": name,
        "contact_email": data.get("contact_email", ""),
        "phone": data.get("phone", ""),
        "notes": data.get("notes", ""),
        "created_at": datetime.now().isoformat(),
        "completed_forms": [],
        "form_status": {f: "pending" for f in KNOWN_FORMS},
    }
    save_client(profile)
    return jsonify({"ok": True, "id": client_id}), 201


@app.get("/api/clients/<client_id>")
def get_client(client_id):
    profile = load_client(client_id)
    if not profile:
        return jsonify({"error": f"Client '{client_id}' not found"}), 404
    return jsonify(profile)


@app.get("/api/clients/<client_id>/forms")
def list_forms(client_id):
    profile = load_client(client_id)
    if not profile:
        return jsonify({"error": f"Client '{client_id}' not found"}), 404
    statuses = profile.get("form_status", {})
    return jsonify({
        "client": profile["name"],
        "forms": [{"name": f, "status": s} for f, s in statuses.items()]
    })


@app.post("/api/clients/<client_id>/forms/<form_name>")
def fill_form(client_id, form_name):
    profile = load_client(client_id)
    if not profile:
        return jsonify({"error": f"Client '{client_id}' not found"}), 404
    template = load_template(form_name)
    if not template:
        available = [p.stem for p in TEMPLATES_DIR.glob("*.json")]
        return jsonify({"error": f"Template '{form_name}' not found", "available": available}), 404
    return jsonify({
        "client": profile,
        "form": form_name,
        "template": template,
        "timestamp": datetime.now().isoformat(),
    })


@app.post("/api/clients/<client_id>/forms/<form_name>/complete")
def mark_complete(client_id, form_name):
    profile = load_client(client_id)
    if not profile:
        return jsonify({"error": f"Client '{client_id}' not found"}), 404
    if form_name not in profile.get("form_status", {}):
        return jsonify({"error": f"Form '{form_name}' not recognized", "known": KNOWN_FORMS}), 400
    profile["form_status"][form_name] = "completed"
    already = [e["form"] for e in profile.get("completed_forms", [])]
    if form_name not in already:
        profile.setdefault("completed_forms", []).append(
            {"form": form_name, "completed_at": datetime.now().isoformat()}
        )
    save_client(profile)
    return jsonify({"ok": True, "form": form_name, "client": profile["name"]})


@app.get("/api/clients/<client_id>/status")
def get_status(client_id):
    profile = load_client(client_id)
    if not profile:
        return jsonify({"error": f"Client '{client_id}' not found"}), 404
    statuses = profile.get("form_status", {})
    total = len(statuses)
    done = sum(1 for s in statuses.values() if s == "completed")
    return jsonify({
        "id": profile["id"],
        "name": profile["name"],
        "contact_email": profile.get("contact_email", ""),
        "phone": profile.get("phone", ""),
        "created_at": profile.get("created_at", ""),
        "progress": {"done": done, "total": total},
        "forms": {f: s for f, s in statuses.items()},
    })


@app.post("/api/clients/<client_id>/forms/<form_name>/undo")
def undo_complete(client_id, form_name):
    profile = load_client(client_id)
    if not profile:
        return jsonify({"error": f"Client '{client_id}' not found"}), 404
    if form_name not in profile.get("form_status", {}):
        return jsonify({"error": f"Form '{form_name}' not recognized"}), 400
    profile["form_status"][form_name] = "pending"
    profile["completed_forms"] = [
        e for e in profile.get("completed_forms", []) if e["form"] != form_name
    ]
    save_client(profile)
    return jsonify({"ok": True, "form": form_name, "status": "pending"})


if __name__ == "__main__":
    print("reentry-desk HTTP bridge → http://localhost:8091")
    app.run(host="127.0.0.1", port=8091, debug=False)
