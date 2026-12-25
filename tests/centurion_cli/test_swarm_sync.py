"""Tests for Swarm Hub sync worker and local cache."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from centurion_cli import centurion_token as ctk
from centurion_cli import project_sync as psync
from centurion_cli.swarm_sync_worker import (
    run_sync_tick,
    sync_in_gateway_enabled,
)


@pytest.fixture
def home_env(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    home = tmp_path / ".centurion"
    home.mkdir()
    monkeypatch.setenv("CENTURION_HOME", str(home))
    monkeypatch.setenv("CENTURION_SWARM_PROJECT_ID", "proj-abc")
    ctk.save_token("project", "ctk_proj_testtoken1234567890", project_id="proj-abc")
    return home


def test_apply_sync_payload_merges_tasks(home_env):
    psync.apply_sync_payload(
        "proj-abc",
        {
            "tasks": [{"id": "t1", "title": "First", "status": "todo"}],
            "artifacts": [],
            "members": [],
            "activity": [],
        },
    )
    psync.apply_sync_payload(
        "proj-abc",
        {
            "tasks": [{"id": "t1", "title": "First updated", "status": "running"}],
            "artifacts": [{"id": "a1", "path": "doc.md"}],
            "members": [{"install_id": "inst-1", "role": "contributor"}],
            "activity": [{"id": "ev1", "summary": "started"}],
        },
    )
    cache = psync.load_cache("proj-abc")
    assert len(cache["tasks"]) == 1
    assert cache["tasks"][0]["status"] == "running"
    assert len(cache["artifacts"]) == 1
    assert cache["members"][0]["install_id"] == "inst-1"
    assert cache["activity"][0]["summary"] == "started"


def test_tasks_assigned_to_install(home_env):
    psync.apply_sync_payload(
        "proj-abc",
        {
            "tasks": [
                {"id": "t1", "title": "Mine", "status": "ready", "assignee_install_id": "inst-x"},
                {"id": "t2", "title": "Done", "status": "done", "assignee_install_id": "inst-x"},
                {"id": "t3", "title": "Other", "status": "todo", "assignee_install_id": "inst-y"},
            ],
        },
    )
    mine = psync.tasks_assigned_to_install("proj-abc", "inst-x")
    assert len(mine) == 1
    assert mine[0]["id"] == "t1"


def test_run_sync_tick_success(home_env):
    payload = {
        "server_time": "2026-06-18T12:00:00Z",
        "tasks": [{"id": "t1", "title": "Spec"}],
        "artifacts": [],
        "members": [],
        "activity": [],
    }
    with patch("centurion_cli.swarm_sync_worker.make_client") as make_client:
        client = MagicMock()
        client.sync_project.return_value = payload
        make_client.return_value = client
        result = run_sync_tick(quiet=True)
    assert result.ok is True
    assert result.tasks == 1
    cache = psync.load_cache("proj-abc")
    assert cache["tasks"][0]["title"] == "Spec"


def test_sync_in_gateway_config_default(monkeypatch):
    monkeypatch.delenv("CENTURION_SWARM_SYNC_IN_GATEWAY", raising=False)
    with patch("centurion_cli.swarm_sync_worker.swarm_config", return_value={}):
        assert sync_in_gateway_enabled() is True
    with patch(
        "centurion_cli.swarm_sync_worker.swarm_config",
        return_value={"sync_in_gateway": False},
    ):
        assert sync_in_gateway_enabled() is False
