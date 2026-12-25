"""Tests for the Projects dashboard plugin backend."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from centurion_cli import projects_db as pdb
from centurion_cli.profiles import create_profile


def _load_plugin_router():
    repo_root = Path(__file__).resolve().parents[2]
    plugin_file = repo_root / "plugins" / "projects" / "dashboard" / "plugin_api.py"
    spec = importlib.util.spec_from_file_location(
        "centurion_dashboard_plugin_projects_test", plugin_file,
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.router


@pytest.fixture
def home_env(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    home = tmp_path / ".centurion"
    home.mkdir()
    monkeypatch.setenv("CENTURION_HOME", str(home))
    pdb.init_db()
    return home


@pytest.fixture
def client(home_env):
    app = FastAPI()
    app.include_router(_load_plugin_router(), prefix="/api/plugins/projects")
    return TestClient(app)


def test_portfolio_empty(client):
    r = client.get("/api/plugins/projects/portfolio")
    assert r.status_code == 200
    data = r.json()
    assert data["standalone_projects"] == []
    assert data["programs"] == []


def test_create_and_get_project(client):
    r = client.post(
        "/api/plugins/projects/projects",
        json={"title": "Dashboard Project"},
    )
    assert r.status_code == 200
    slug = r.json()["slug"]

    r2 = client.get(f"/api/plugins/projects/projects/{slug}")
    assert r2.status_code == 200
    assert r2.json()["project"]["title"] == "Dashboard Project"
    assert len(r2.json()["members"]) == 1


def test_invite_via_api(client, home_env):
    create_profile("coder", no_skills=True)
    slug = client.post(
        "/api/plugins/projects/projects",
        json={"title": "Invite Test"},
    ).json()["slug"]

    r = client.post(
        f"/api/plugins/projects/projects/{slug}/invite",
        json={"profile": "coder", "role": "contributor"},
    )
    assert r.status_code == 200
    assert r.json()["token"]


def test_open_kanban_link_field(client):
    r = client.post(
        "/api/plugins/projects/projects",
        json={"title": "Board Link"},
    )
    assert r.status_code == 200
    assert r.json()["kanban_board_slug"] == r.json()["slug"]
