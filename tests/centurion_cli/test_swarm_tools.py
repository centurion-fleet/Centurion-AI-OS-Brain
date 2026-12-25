"""Tests for Swarm Hub tools and agent telemetry."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from agent import swarm_telemetry as st
from centurion_cli import centurion_token as ctk
from tools import swarm_tools


@pytest.fixture
def home_env(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    home = tmp_path / ".centurion"
    home.mkdir()
    monkeypatch.setenv("CENTURION_HOME", str(home))
    monkeypatch.setenv("CENTURION_SWARM_PROJECT_ID", "proj-123")
    ctk.save_token("project", "ctk_proj_testtoken1234567890", project_id="proj-123")
    monkeypatch.setattr(
        "centurion_cli.swarm_runtime.profile_has_swarm_toolset",
        lambda: True,
    )
    return home


def test_swarm_telemetry_skips_when_disabled(monkeypatch):
    monkeypatch.setattr("centurion_cli.swarm_runtime.swarm_enabled", lambda: False)
    with patch("agent.swarm_telemetry._async_publish") as publish:
        st.on_pre_tool_call("terminal", {"command": "ls"})
        publish.assert_not_called()


def test_swarm_telemetry_publishes_tool_start(home_env):
    with patch("agent.swarm_telemetry._async_publish") as publish:
        st.on_pre_tool_call("terminal", {"command": "pytest tests/"})
        publish.assert_called_once()
        item = publish.call_args[0][0][0]
        assert item["activity_type"] == "tool_start"
        assert "terminal" in item["summary"]


def test_swarm_telemetry_skips_swarm_tools(home_env):
    with patch("agent.swarm_telemetry._async_publish") as publish:
        st.on_pre_tool_call("swarm_show", {})
        publish.assert_not_called()


def test_swarm_telemetry_reasoning_gated(home_env, monkeypatch):
    monkeypatch.setattr("agent.swarm_telemetry.publish_thoughts_enabled", lambda: False)
    with patch("agent.swarm_telemetry._async_publish") as publish:
        st.on_reasoning("thinking about auth")
        publish.assert_not_called()

    monkeypatch.setattr("agent.swarm_telemetry.publish_thoughts_enabled", lambda: True)
    with patch("agent.swarm_telemetry._async_publish") as publish:
        st.on_reasoning("thinking about auth")
        publish.assert_called_once()
        assert publish.call_args[0][0][0]["activity_type"] == "thought"


def test_swarm_create_task_tool(home_env):
    mock_client = MagicMock()
    mock_client.create_task.return_value = {"task": {"id": "task-1", "title": "Spec"}}
    with patch("tools.swarm_tools.make_client", return_value=mock_client), patch(
        "tools.swarm_tools.publish_activity"
    ):
        raw = swarm_tools._handle_create_task(title="Spec", body="details")
    data = json.loads(raw)
    assert data["success"] is True
    mock_client.create_task.assert_called_once_with(
        "proj-123",
        "Spec",
        body="details",
        status="todo",
        assignee_install_id=None,
    )
