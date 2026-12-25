"""Swarm Hub sync worker — pull/push canonical project state via the website."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from centurion_constants import get_centurion_home
from centurion_cli.swarm_cloud import SwarmCloudClient, SwarmCloudError


def _cursor_path(project_id: str) -> Path:
    return get_centurion_home() / "swarm" / f"{project_id}.sync.json"


def _cache_path(project_id: str) -> Path:
    return get_centurion_home() / "swarm" / f"{project_id}.cache.json"


def load_cursor(project_id: str) -> dict[str, Any]:
    path = _cursor_path(project_id)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def save_cursor(project_id: str, data: dict[str, Any]) -> None:
    path = _cursor_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def load_cache(project_id: str) -> dict[str, Any]:
    path = _cache_path(project_id)
    if not path.is_file():
        return {"tasks": [], "artifacts": [], "members": [], "activity": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"tasks": [], "artifacts": [], "members": [], "activity": []}
    if not isinstance(data, dict):
        return {"tasks": [], "artifacts": [], "members": [], "activity": []}
    for key in ("tasks", "artifacts", "members", "activity"):
        if not isinstance(data.get(key), list):
            data[key] = []
    return data


def save_cache(project_id: str, data: dict[str, Any]) -> None:
    path = _cache_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _merge_by_id(existing: list[dict[str, Any]], incoming: list[Any], id_key: str = "id") -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for item in existing:
        if isinstance(item, dict) and item.get(id_key):
            by_id[str(item[id_key])] = item
    for item in incoming:
        if not isinstance(item, dict) or not item.get(id_key):
            continue
        by_id[str(item[id_key])] = item
    return list(by_id.values())


def apply_sync_payload(project_id: str, payload: dict[str, Any]) -> dict[str, int]:
    """Merge a sync response into the local cache. Returns counts from payload."""
    cache = load_cache(project_id)
    tasks = payload.get("tasks") or []
    artifacts = payload.get("artifacts") or []
    members = payload.get("members") or []
    activity = payload.get("activity") or []

    if tasks:
        cache["tasks"] = _merge_by_id(cache.get("tasks", []), tasks)
    if artifacts:
        cache["artifacts"] = _merge_by_id(cache.get("artifacts", []), artifacts)
    if members:
        cache["members"] = _merge_by_id(
            cache.get("members", []),
            members,
            id_key="install_id",
        )
    if activity:
        merged = list(cache.get("activity", []))
        seen = {str(a.get("id")) for a in merged if isinstance(a, dict) and a.get("id")}
        for item in activity:
            if not isinstance(item, dict):
                continue
            item_id = item.get("id")
            if item_id and str(item_id) in seen:
                continue
            merged.append(item)
        cache["activity"] = merged[-500:]
    cache["updated_at"] = time.time()
    save_cache(project_id, cache)

    return {
        "tasks": len(tasks) if isinstance(tasks, list) else 0,
        "artifacts": len(artifacts) if isinstance(artifacts, list) else 0,
        "members": len(members) if isinstance(members, list) else 0,
        "activity": len(activity) if isinstance(activity, list) else 0,
    }


def sync_once(client: SwarmCloudClient, project_id: str) -> dict[str, Any]:
    """Pull incremental state from Swarm Hub and update local cursor."""
    cursor = load_cursor(project_id)
    since = cursor.get("server_time")
    payload = client.sync_project(project_id, since=since if isinstance(since, str) else None)
    server_time = payload.get("server_time")
    if server_time:
        cursor["server_time"] = server_time
        cursor["last_sync_at"] = time.time()
        save_cursor(project_id, cursor)
    apply_sync_payload(project_id, payload)
    return payload


def sync_command(client: SwarmCloudClient, project_id: str) -> int:
    try:
        payload = sync_once(client, project_id)
    except SwarmCloudError as exc:
        print(f"Swarm sync failed: {exc}")
        return 1
    tasks = payload.get("tasks") or []
    artifacts = payload.get("artifacts") or []
    members = payload.get("members") or []
    activity = payload.get("activity") or []
    print(
        f"Synced project {project_id}: "
        f"{len(tasks)} tasks, {len(artifacts)} artifacts, "
        f"{len(members)} members, {len(activity)} activity"
    )
    return 0


def tasks_assigned_to_install(project_id: str, install_id: str) -> list[dict[str, Any]]:
    """Return cached hub tasks assigned to this install (best-effort)."""
    cache = load_cache(project_id)
    tasks = cache.get("tasks") or []
    out: list[dict[str, Any]] = []
    for task in tasks:
        if not isinstance(task, dict):
            continue
        assignee = task.get("assignee_install_id") or task.get("assignee")
        status = str(task.get("status") or "")
        if assignee == install_id and status not in {"done", "archived"}:
            out.append(task)
    return out
