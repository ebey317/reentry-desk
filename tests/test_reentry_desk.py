import json
from pathlib import Path

import server


def test_save_and_load_client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "CLIENTS_DIR", tmp_path / "clients")
    server.CLIENTS_DIR.mkdir(exist_ok=True)

    profile = {"id": "jdoe", "name": "Jane Doe", "phone": "555-0100"}
    server.save_client(profile)
    loaded = server.load_client("jdoe")
    assert loaded == profile


def test_load_client_by_name(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "CLIENTS_DIR", tmp_path / "clients")
    server.CLIENTS_DIR.mkdir(exist_ok=True)

    profile = {"id": "jdoe", "name": "Jane Doe"}
    server.save_client(profile)
    loaded = server.load_client("Jane Doe")
    assert loaded["id"] == "jdoe"


def test_template_merge(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "TEMPLATES_DIR", tmp_path / "templates")
    server.TEMPLATES_DIR.mkdir(exist_ok=True)

    base = {
        "title": "Base",
        "fields": {"name": "string", "phone": "string"},
        "required_fields": ["name"],
    }
    (server.TEMPLATES_DIR / "base.json").write_text(json.dumps(base))

    housing = {
        "title": "Housing Intake",
        "fields": {"monthly_income": "number"},
        "required_fields": ["monthly_income"],
    }
    (server.TEMPLATES_DIR / "housing_intake.json").write_text(json.dumps(housing))

    merged = server.load_template("housing_intake")
    assert merged["fields"]["name"] == "string"
    assert merged["fields"]["monthly_income"] == "number"
    assert "name" in merged["required_fields"]
    assert "monthly_income" in merged["required_fields"]


def test_create_client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "CLIENTS_DIR", tmp_path / "clients")
    server.CLIENTS_DIR.mkdir(exist_ok=True)

    result = server.create_client(name="Jane Doe", contact_email="jane@example.com", phone="555-0100")
    assert "created" in result.lower()

    client = server.load_client("jane_doe")
    assert client["name"] == "Jane Doe"


def test_mark_complete_and_get_status(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "CLIENTS_DIR", tmp_path / "clients")
    server.CLIENTS_DIR.mkdir(exist_ok=True)

    server.create_client(name="Jane Doe")
    status_before = server.get_status("jane_doe")
    assert "0/5 forms completed" in status_before

    result = server.mark_complete("jane_doe", "housing_intake")
    assert "complete" in result.lower()

    status_after = server.get_status("jane_doe")
    assert "1/5 forms completed" in status_after


def test_http_bridge_health():
    from http_bridge import app
    with app.test_client() as client:
        rv = client.get("/api/health")
        assert rv.status_code == 200
        assert rv.get_json()["ok"] is True
