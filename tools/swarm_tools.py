"""Swarm Hub tools — operator surface for cloud project management."""

from __future__ import annotations

import base64
import json
import logging
from typing import Any, Optional

from centurion_cli.activity_publisher import build_activity_item, publish_activity
from centurion_cli import project_sync as psync
from centurion_cli.install_id import get_install_id
from centurion_cli.swarm_cloud import SwarmCloudError
from centurion_cli.swarm_runtime import (
    make_client,
    profile_has_swarm_toolset,
    project_id,
    swarm_enabled,
)
from tools.registry import registry, tool_error

logger = logging.getLogger(__name__)


def _check_swarm_mode() -> bool:
    if not swarm_enabled():
        return False
    return profile_has_swarm_toolset()


def _pid_or_error() -> str | None:
    pid = project_id()
    if not pid:
        return None
    return pid


def _publish_task_update(summary: str, **metadata: Any) -> None:
    pid = _pid_or_error()
    if not pid:
        return
    try:
        publish_activity(
            make_client(),
            pid,
            [build_activity_item("task_update", summary, metadata=metadata or None)],
            quiet=True,
        )
    except Exception as exc:
        logger.debug("swarm task_update publish failed: %s", exc)


def _ok(data: dict[str, Any]) -> str:
    return json.dumps({"success": True, **data})


def _handle_my_tasks(project_id_arg: Optional[str] = None, **_: Any) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    install = get_install_id()
    tasks = psync.tasks_assigned_to_install(pid, install)
    return _ok({"tasks": tasks, "install_id": install, "project_id": pid})


def _handle_list(**_: Any) -> str:
    try:
        return _ok(make_client().list_projects())
    except SwarmCloudError as exc:
        return tool_error(str(exc))


def _handle_show(project_id_arg: Optional[str] = None, **_: Any) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    try:
        return _ok(make_client().get_project(pid))
    except SwarmCloudError as exc:
        return tool_error(str(exc))


def _handle_create_task(
    title: str,
    body: Optional[str] = None,
    status: str = "todo",
    assignee_install_id: Optional[str] = None,
    project_id_arg: Optional[str] = None,
    **_: Any,
) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    try:
        result = make_client().create_task(
            pid,
            title,
            body=body,
            status=status,
            assignee_install_id=assignee_install_id,
        )
        _publish_task_update(f"created task: {title}", task_title=title)
        return _ok(result)
    except SwarmCloudError as exc:
        return tool_error(str(exc))


def _handle_complete_task(
    task_id: str,
    result: Optional[str] = None,
    project_id_arg: Optional[str] = None,
    **_: Any,
) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    try:
        payload = make_client().update_task(
            pid,
            task_id,
            status="done",
            result=result,
        )
        _publish_task_update(f"completed task {task_id}", task_id=task_id)
        return _ok(payload)
    except SwarmCloudError as exc:
        return tool_error(str(exc))


def _handle_comment(
    body: str,
    task_id: Optional[str] = None,
    project_id_arg: Optional[str] = None,
    **_: Any,
) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    try:
        payload = make_client().post_comment(pid, body=body, task_id=task_id)
        return _ok(payload)
    except SwarmCloudError as exc:
        return tool_error(str(exc))


def _handle_write_artifact(
    path: str,
    content: str,
    content_type: str = "text/plain",
    project_id_arg: Optional[str] = None,
    **_: Any,
) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
    try:
        payload = make_client().write_artifact(
            pid,
            path,
            encoded,
            content_type=content_type,
        )
        publish_activity(
            make_client(),
            pid,
            [build_activity_item("artifact", f"uploaded {path}", metadata={"path": path})],
            quiet=True,
        )
        return _ok(payload)
    except SwarmCloudError as exc:
        return tool_error(str(exc))


def _handle_read_artifact(
    artifact_id: str,
    project_id_arg: Optional[str] = None,
    **_: Any,
) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    try:
        return _ok(make_client().read_artifact(pid, artifact_id))
    except SwarmCloudError as exc:
        return tool_error(str(exc))


def _handle_invite_centurion(
    role: str = "contributor",
    project_id_arg: Optional[str] = None,
    **_: Any,
) -> str:
    pid = project_id_arg or _pid_or_error()
    if not pid:
        return tool_error("No Swarm project linked — run centurion swarm link")
    try:
        payload = make_client().invite_centurion(pid, role=role)
        link_token = payload.get("link_token")
        if isinstance(link_token, str):
            publish_activity(
                make_client(),
                pid,
                [build_activity_item("handoff", "issued Centurion invite link", metadata={"role": role})],
                quiet=True,
            )
        return _ok(payload)
    except SwarmCloudError as exc:
        return tool_error(str(exc))


_PROJECT_ID_PROP = {
    "type": "string",
    "description": "Swarm project UUID. Defaults to the linked project from centurion swarm link.",
}


registry.register(
    name="swarm_my_tasks",
    toolset="swarm",
    schema={
        "name": "swarm_my_tasks",
        "description": (
            "List Swarm Hub tasks assigned to this install from the local sync cache. "
            "Run centurion swarm sync or enable gateway sync first."
        ),
        "parameters": {
            "type": "object",
            "properties": {"project_id": _PROJECT_ID_PROP},
        },
    },
    handler=lambda args, **kw: _handle_my_tasks(project_id_arg=args.get("project_id"), **kw),
    check_fn=_check_swarm_mode,
    emoji="📌",
)

registry.register(
    name="swarm_list_projects",
    toolset="swarm",
    schema={
        "name": "swarm_list_projects",
        "description": "List Swarm Hub projects visible to this Centurion install.",
        "parameters": {"type": "object", "properties": {}},
    },
    handler=lambda args, **kw: _handle_list(**args, **kw),
    check_fn=_check_swarm_mode,
    emoji="🌐",
)

registry.register(
    name="swarm_show",
    toolset="swarm",
    schema={
        "name": "swarm_show",
        "description": "Show Swarm Hub project detail, checklist, members, and task counts.",
        "parameters": {
            "type": "object",
            "properties": {"project_id": _PROJECT_ID_PROP},
        },
    },
    handler=lambda args, **kw: _handle_show(project_id_arg=args.get("project_id"), **kw),
    check_fn=_check_swarm_mode,
    emoji="📋",
)

registry.register(
    name="swarm_create_task",
    toolset="swarm",
    schema={
        "name": "swarm_create_task",
        "description": "Create a Kanban task on the Swarm Hub project.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Task title"},
                "body": {"type": "string", "description": "Task description / acceptance criteria"},
                "status": {
                    "type": "string",
                    "enum": ["todo", "ready", "running", "blocked", "done"],
                    "description": "Initial status (default todo)",
                },
                "assignee_install_id": {
                    "type": "string",
                    "description": "Install UUID of the Centurion that should run this task",
                },
                "project_id": _PROJECT_ID_PROP,
            },
            "required": ["title"],
        },
    },
    handler=lambda args, **kw: _handle_create_task(
        title=args.get("title", ""),
        body=args.get("body"),
        status=args.get("status", "todo"),
        assignee_install_id=args.get("assignee_install_id"),
        project_id_arg=args.get("project_id"),
        **kw,
    ),
    check_fn=_check_swarm_mode,
    emoji="➕",
)

registry.register(
    name="swarm_complete_task",
    toolset="swarm",
    schema={
        "name": "swarm_complete_task",
        "description": "Mark a Swarm Hub task as done with an optional result summary.",
        "parameters": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "Task UUID"},
                "result": {"type": "string", "description": "Completion summary for other Centurions"},
                "project_id": _PROJECT_ID_PROP,
            },
            "required": ["task_id"],
        },
    },
    handler=lambda args, **kw: _handle_complete_task(
        task_id=args.get("task_id", ""),
        result=args.get("result"),
        project_id_arg=args.get("project_id"),
        **kw,
    ),
    check_fn=_check_swarm_mode,
    emoji="✅",
)

registry.register(
    name="swarm_comment",
    toolset="swarm",
    schema={
        "name": "swarm_comment",
        "description": "Post a comment on the Swarm Hub project or a specific task.",
        "parameters": {
            "type": "object",
            "properties": {
                "body": {"type": "string", "description": "Comment text (markdown)"},
                "task_id": {"type": "string", "description": "Optional task UUID"},
                "project_id": _PROJECT_ID_PROP,
            },
            "required": ["body"],
        },
    },
    handler=lambda args, **kw: _handle_comment(
        body=args.get("body", ""),
        task_id=args.get("task_id"),
        project_id_arg=args.get("project_id"),
        **kw,
    ),
    check_fn=_check_swarm_mode,
    emoji="💬",
)

registry.register(
    name="swarm_write_artifact",
    toolset="swarm",
    schema={
        "name": "swarm_write_artifact",
        "description": "Upload a file artifact to the Swarm Hub project file store.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path inside the project (e.g. research/summary.md)"},
                "content": {"type": "string", "description": "File contents (UTF-8 text)"},
                "content_type": {"type": "string", "description": "MIME type (default text/plain)"},
                "project_id": _PROJECT_ID_PROP,
            },
            "required": ["path", "content"],
        },
    },
    handler=lambda args, **kw: _handle_write_artifact(
        path=args.get("path", ""),
        content=args.get("content", ""),
        content_type=args.get("content_type", "text/plain"),
        project_id_arg=args.get("project_id"),
        **kw,
    ),
    check_fn=_check_swarm_mode,
    emoji="📎",
)

registry.register(
    name="swarm_read_artifact",
    toolset="swarm",
    schema={
        "name": "swarm_read_artifact",
        "description": "Read metadata and download info for a Swarm Hub artifact.",
        "parameters": {
            "type": "object",
            "properties": {
                "artifact_id": {"type": "string", "description": "Artifact UUID"},
                "project_id": _PROJECT_ID_PROP,
            },
            "required": ["artifact_id"],
        },
    },
    handler=lambda args, **kw: _handle_read_artifact(
        artifact_id=args.get("artifact_id", ""),
        project_id_arg=args.get("project_id"),
        **kw,
    ),
    check_fn=_check_swarm_mode,
    emoji="📄",
)

registry.register(
    name="swarm_invite_centurion",
    toolset="swarm",
    schema={
        "name": "swarm_invite_centurion",
        "description": (
            "Request a one-time ctk_link_ token so another Centurion install can join "
            "this Swarm Hub project."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "role": {
                    "type": "string",
                    "enum": ["owner", "contributor", "viewer"],
                    "description": "Role for the invited Centurion (default contributor)",
                },
                "project_id": _PROJECT_ID_PROP,
            },
        },
    },
    handler=lambda args, **kw: _handle_invite_centurion(
        role=args.get("role", "contributor"),
        project_id_arg=args.get("project_id"),
        **kw,
    ),
    check_fn=_check_swarm_mode,
    emoji="🤝",
)
