"""Tests for Swarm Hub client and Centurion Token storage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from centurion_cli import centurion_token as ctk
from centurion_cli import project_sync as psync
from centurion_cli.activity_publisher import build_activity_item
from centurion_cli.install_id import get_install_id
from centurion_cli.swarm import swarm_command
from centurion_cli.swarm_cloud import SwarmCloudClient, SwarmCloudError


@pytest.fixture
def home_env(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    home = tmp_path / ".centurion"
    home.mkdir()
    monkeypatch.setenv("CENTURION_HOME", str(home))
    return home


def test_install_id_stable(home_env):
    first = get_install_id()
    second = get_install_id()
    assert first == second
    assert len(first) == 36


def test_token_store_roundtrip(home_env):
    rec = ctk.save_token(
        "instance",
        "ctk_inst_testtoken123456789",
        customer_id="cust-1",
    )
    assert rec.customer_id == "cust-1"
    loaded = ctk.get_token("instance")
    assert loaded is not None
    assert loaded.token.startswith("ctk_inst_")
    assert (home_env / "auth" / "centurion_tokens.json").is_file()


def test_token_prefix_validation():
    assert ctk.validate_token_prefix("ctk_proj_abc", "project")
    assert not ctk.validate_token_prefix("ctk_inst_abc", "project")


def test_activity_item_redacts_secrets():
    item = build_activity_item(
        "tool_result",
        "api_key=supersecret value",
        body="sk-abcdefghijklmnopqrstuvwxyz1234567890",
    )
    assert "[redacted]" in item["summary"]
    assert "sk-" not in item.get("body", "")


def test_swarm_cloud_link_request(home_env):
    client = SwarmCloudClient(
        "https://example.com",
        install_id="install-1",
        centurion_id="researcher",
    )
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(
        {"ok": True, "customer_id": "cust-1"}
    ).encode()
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_resp) as urlopen:
        result = client.link_instance(
            "ctk_inst_abc",
            hostname="testhost",
            version="1.0",
        )

    assert result["customer_id"] == "cust-1"
    req = urlopen.call_args[0][0]
    assert req.full_url.endswith("/api/v1/swarm/link")
    assert req.get_header("Authorization") == "Bearer ctk_inst_abc"


def test_swarm_status_cli(home_env, capsys):
    ctk.save_token("project", "ctk_proj_testtoken1234567890", project_id="proj-1")
    rc = swarm_command(argparse.Namespace(swarm_cmd="status", json=False))
    assert rc == 0
    out = capsys.readouterr().out
    assert "Install ID:" in out
    assert "project:" in out


def test_sync_cursor_persisted(home_env):
    client = SwarmCloudClient(
        "https://example.com",
        install_id="install-1",
        centurion_id="researcher",
        bearer_token="ctk_proj_abc",
    )
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(
        {"server_time": "2026-06-18T12:00:00Z", "tasks": [], "artifacts": []}
    ).encode()
    mock_resp.__enter__ = lambda s: s
    mock_resp.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=mock_resp):
        payload = psync.sync_once(client, "proj-uuid")

    assert payload["server_time"] == "2026-06-18T12:00:00Z"
    cursor = psync.load_cursor("proj-uuid")
    assert cursor.get("server_time") == "2026-06-18T12:00:00Z"


def test_swarm_cloud_error_message():
    err = SwarmCloudError("bad token", status=401)
    assert "401" in str(err)
