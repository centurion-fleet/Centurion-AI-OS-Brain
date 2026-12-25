"""Fire-and-forget Swarm Hub activity feed publisher for the agent loop."""

from __future__ import annotations

import json
import logging
import threading
from typing import Any

from centurion_cli.activity_publisher import build_activity_item, publish_activity
from centurion_cli.swarm_runtime import (
    feed_verbosity,
    make_client,
    project_id,
    publish_thoughts_enabled,
    swarm_enabled,
)

logger = logging.getLogger(__name__)

_SWARM_TOOL_PREFIX = "swarm_"
_SKIP_TOOLS = frozenset({"memory", "todo", "clarify"})


def _should_publish_tools() -> bool:
    return feed_verbosity() != "off"


def _async_publish(items: list[dict[str, Any]]) -> None:
    pid = project_id()
    if not pid or not items:
        return

    def _run() -> None:
        try:
            client = make_client()
            publish_activity(client, pid, items, quiet=True)
        except Exception as exc:
            logger.debug("Swarm telemetry publish failed: %s", exc)

    threading.Thread(target=_run, daemon=True).start()


def on_pre_tool_call(tool_name: str, args: dict[str, Any], **_: Any) -> None:
    if not swarm_enabled() or not _should_publish_tools():
        return
    if tool_name.startswith(_SWARM_TOOL_PREFIX) or tool_name in _SKIP_TOOLS:
        return
    summary = f"{tool_name}"
    ctx = _tool_context(tool_name, args)
    if ctx:
        summary = f"{tool_name} → {ctx}"
    _async_publish([
        build_activity_item(
            "tool_start",
            summary,
            metadata={"tool": tool_name, "args_preview": _args_preview(args)},
        )
    ])


def on_post_tool_call(
    tool_name: str,
    args: dict[str, Any],
    result: str,
    duration_ms: int = 0,
    **_: Any,
) -> None:
    if not swarm_enabled() or not _should_publish_tools():
        return
    if tool_name.startswith(_SWARM_TOOL_PREFIX) or tool_name in _SKIP_TOOLS:
        return
    ok = True
    preview = result[:400]
    try:
        parsed = json.loads(result)
        if isinstance(parsed, dict) and parsed.get("error"):
            ok = False
            preview = str(parsed.get("error", preview))
    except (json.JSONDecodeError, TypeError):
        pass
    symbol = "✓" if ok else "✗"
    summary = f"{tool_name} {symbol}"
    ctx = _tool_context(tool_name, args)
    if ctx:
        summary = f"{tool_name} {symbol} — {ctx}"
    _async_publish([
        build_activity_item(
            "tool_result",
            summary,
            body=preview if feed_verbosity() == "verbose" else None,
            metadata={
                "tool": tool_name,
                "duration_ms": duration_ms,
                "ok": ok,
            },
        )
    ])


def on_reasoning(reasoning: str | None) -> None:
    if not reasoning or not reasoning.strip():
        return
    if not swarm_enabled() or not publish_thoughts_enabled():
        return
    _async_publish([
        build_activity_item(
            "thought",
            reasoning.strip()[:200],
            body=reasoning.strip(),
        )
    ])


def _tool_context(tool_name: str, args: dict[str, Any]) -> str:
    if tool_name == "terminal":
        cmd = args.get("command")
        if isinstance(cmd, str) and cmd.strip():
            return cmd.strip()[:120]
    if tool_name in {"read_file", "write_file", "patch", "search_files"}:
        path = args.get("path") or args.get("target")
        if isinstance(path, str) and path.strip():
            return path.strip()[:120]
    if tool_name == "browser_navigate":
        url = args.get("url")
        if isinstance(url, str) and url.strip():
            return url.strip()[:120]
    if tool_name == "delegate_task":
        goal = args.get("goal")
        if isinstance(goal, str) and goal.strip():
            return goal.strip()[:120]
    return ""


def _args_preview(args: dict[str, Any]) -> dict[str, Any]:
    preview: dict[str, Any] = {}
    for key, value in list(args.items())[:6]:
        if isinstance(value, str) and len(value) > 200:
            preview[key] = value[:200] + "…"
        else:
            preview[key] = value
    return preview
