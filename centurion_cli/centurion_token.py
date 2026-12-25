"""Centurion Token (CTK) storage for Swarm Hub operator access."""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

from centurion_constants import get_centurion_home

TokenKind = Literal["instance", "project", "link"]

_PREFIXES: dict[TokenKind, str] = {
    "instance": "ctk_inst_",
    "project": "ctk_proj_",
    "link": "ctk_link_",
}


@dataclass
class CenturionTokenRecord:
    kind: TokenKind
    token: str
    customer_id: str | None = None
    project_id: str | None = None
    issued_at: float = 0.0
    expires_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def tokens_path() -> Path:
    return get_centurion_home() / "auth" / "centurion_tokens.json"


def _load_raw() -> dict[str, Any]:
    path = tokens_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_raw(data: dict[str, Any]) -> None:
    path = tokens_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass


def classify_token(token: str) -> TokenKind | None:
    for kind, prefix in _PREFIXES.items():
        if token.startswith(prefix):
            return kind
    return None


def validate_token_prefix(token: str, kind: TokenKind) -> bool:
    return token.startswith(_PREFIXES[kind])


def get_token(kind: TokenKind) -> CenturionTokenRecord | None:
    raw = _load_raw().get(kind)
    if not isinstance(raw, dict) or not raw.get("token"):
        return None
    return CenturionTokenRecord(
        kind=kind,
        token=str(raw["token"]),
        customer_id=raw.get("customer_id"),
        project_id=raw.get("project_id"),
        issued_at=float(raw.get("issued_at") or 0),
        expires_at=raw.get("expires_at"),
    )


def save_token(
    kind: TokenKind,
    token: str,
    *,
    customer_id: str | None = None,
    project_id: str | None = None,
    expires_at: float | None = None,
) -> CenturionTokenRecord:
    if not validate_token_prefix(token, kind):
        raise ValueError(f"Token must start with {_PREFIXES[kind]}")
    record = CenturionTokenRecord(
        kind=kind,
        token=token,
        customer_id=customer_id,
        project_id=project_id,
        issued_at=time.time(),
        expires_at=expires_at,
    )
    data = _load_raw()
    data[kind] = record.to_dict()
    _save_raw(data)
    return record


def clear_token(kind: TokenKind) -> None:
    data = _load_raw()
    data.pop(kind, None)
    _save_raw(data)


def get_project_write_token() -> str | None:
    rec = get_token("project")
    return rec.token if rec else None


def get_instance_token() -> str | None:
    rec = get_token("instance")
    return rec.token if rec else None


def status_dict() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for kind in _PREFIXES:
        rec = get_token(kind)
        if rec:
            out[kind] = {
                "present": True,
                "customer_id": rec.customer_id,
                "project_id": rec.project_id,
                "issued_at": rec.issued_at,
                "expires_at": rec.expires_at,
                "token_preview": rec.token[:16] + "…",
            }
        else:
            out[kind] = {"present": False}
    return out
