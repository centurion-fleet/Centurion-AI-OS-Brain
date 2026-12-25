"""Publish agent telemetry to Swarm Hub activity feed."""

from __future__ import annotations

import re
from typing import Any

from centurion_cli.swarm_cloud import SwarmCloudClient, SwarmCloudError

_MAX_SUMMARY = 500
_MAX_BODY = 2048

_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*\S+"),
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),
    re.compile(r"ctk_(inst|proj|link)_[a-zA-Z0-9]+"),
)


def _redact(text: str) -> str:
    out = text
    for pattern in _SECRET_PATTERNS:
        out = pattern.sub("[redacted]", out)
    return out


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def build_activity_item(
    activity_type: str,
    summary: str,
    *,
    body: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "activity_type": activity_type,
        "summary": _truncate(_redact(summary), _MAX_SUMMARY),
    }
    if body:
        item["body"] = _truncate(_redact(body), _MAX_BODY)
    if metadata:
        item["metadata"] = metadata
    return item


def publish_activity(
    client: SwarmCloudClient,
    project_id: str,
    items: list[dict[str, Any]],
    *,
    quiet: bool = False,
) -> bool:
    if not items:
        return True
    try:
        client.post_activity(project_id, items)
        return True
    except SwarmCloudError:
        if not quiet:
            raise
        return False
