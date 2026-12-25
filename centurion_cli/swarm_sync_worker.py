"""Swarm Hub background sync — gateway watcher and optional CLI daemon."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import Any

from centurion_cli import project_sync as psync
from centurion_cli.swarm_cloud import SwarmCloudError
from centurion_cli.swarm_runtime import make_client, project_id, swarm_config, swarm_enabled

logger = logging.getLogger(__name__)


@dataclass
class SwarmSyncResult:
    project_id: str | None
    ok: bool
    tasks: int = 0
    artifacts: int = 0
    members: int = 0
    activity: int = 0
    error: str | None = None


def sync_in_gateway_enabled() -> bool:
    env_override = os.environ.get("CENTURION_SWARM_SYNC_IN_GATEWAY", "").strip().lower()
    if env_override in {"0", "false", "no", "off"}:
        return False
    if env_override in {"1", "true", "yes", "on"}:
        return True
    cfg = swarm_config()
    return bool(cfg.get("sync_in_gateway", True))


def sync_interval_seconds() -> float:
    raw = swarm_config().get("sync_interval_seconds", 120)
    try:
        interval = float(raw or 120)
    except (TypeError, ValueError):
        interval = 120.0
    return max(interval, 5.0)


def run_sync_tick(*, quiet: bool = True) -> SwarmSyncResult:
    """Pull incremental Swarm Hub state for the linked project."""
    pid = project_id()
    if not pid:
        return SwarmSyncResult(project_id=None, ok=False, error="no linked project")
    if not swarm_enabled():
        return SwarmSyncResult(project_id=pid, ok=False, error="swarm not linked")

    try:
        payload = psync.sync_once(make_client(), pid)
    except SwarmCloudError as exc:
        if not quiet:
            logger.warning("swarm sync failed: %s", exc)
        return SwarmSyncResult(project_id=pid, ok=False, error=str(exc))

    stats = psync.apply_sync_payload(pid, payload)
    if not quiet:
        logger.info(
            "swarm sync %s: %d tasks, %d artifacts, %d members, %d activity",
            pid,
            stats["tasks"],
            stats["artifacts"],
            stats["members"],
            stats["activity"],
        )
    return SwarmSyncResult(
        project_id=pid,
        ok=True,
        tasks=stats["tasks"],
        artifacts=stats["artifacts"],
        members=stats["members"],
        activity=stats["activity"],
    )


def run_daemon_loop(*, interval: float | None = None, once: bool = False) -> int:
    """Blocking sync loop for ``centurion swarm daemon``."""
    sleep_s = interval if interval is not None else sync_interval_seconds()
    ticks = 0
    while True:
        result = run_sync_tick(quiet=False)
        ticks += 1
        if not result.ok and result.error:
            print(f"Swarm sync: {result.error}")
        elif result.project_id:
            print(
                f"Swarm sync {result.project_id}: "
                f"{result.tasks} tasks, {result.artifacts} artifacts, "
                f"{result.members} members"
            )
        if once:
            return 0 if result.ok or result.project_id else 1
        time.sleep(sleep_s)
