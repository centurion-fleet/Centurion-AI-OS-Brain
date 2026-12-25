"""Shared Swarm Hub runtime helpers for CLI, tools, and telemetry."""

from __future__ import annotations

import os
from typing import Any

from centurion_cli import centurion_token as ctk
from centurion_cli.install_id import get_install_id
from centurion_cli.profiles import get_active_profile_name
from centurion_cli.swarm_cloud import SwarmCloudClient


def swarm_config() -> dict[str, Any]:
    from centurion_cli.config import load_config

    cfg = load_config()
    swarm = cfg.get("swarm") or {}
    return swarm if isinstance(swarm, dict) else {}


def portal_url() -> str:
    return str(swarm_config().get("portal_url") or "https://centurion.ai").rstrip("/")


def centurion_id() -> str:
    configured = swarm_config().get("centurion_id")
    if isinstance(configured, str) and configured.strip():
        return configured.strip()
    return get_active_profile_name() or "default"


def project_id() -> str | None:
    env_pid = os.environ.get("CENTURION_SWARM_PROJECT_ID", "").strip()
    if env_pid:
        return env_pid
    rec = ctk.get_token("project")
    if rec and rec.project_id:
        return rec.project_id
    return None


def publish_thoughts_enabled() -> bool:
    return bool(swarm_config().get("publish_thoughts", False))


def feed_verbosity() -> str:
    value = swarm_config().get("feed_verbosity") or "tools"
    return str(value)


def profile_has_swarm_toolset() -> bool:
    try:
        from centurion_cli.config import load_config

        cfg = load_config()
        toolsets = cfg.get("toolsets", [])
        return "swarm" in toolsets
    except Exception:
        return False


def swarm_enabled() -> bool:
    """True when linked to a project and can publish telemetry or use tools."""
    return bool(project_id() and ctk.get_project_write_token())


def make_client(*, bearer: str | None = None) -> SwarmCloudClient:
    return SwarmCloudClient.from_config(
        portal_url(),
        install_id=get_install_id(),
        centurion_id=centurion_id(),
        bearer_token=bearer,
    )
