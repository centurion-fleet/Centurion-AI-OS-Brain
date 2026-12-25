"""Centurion Projects — home-anchored SQLite store for shared collaboration.

Projects live at ``{get_default_centurion_root()}/projects.db``, shared across
profiles (same anchor as Kanban). Each project binds 1:1 to a Kanban board slug.
"""

from __future__ import annotations

import json
import re
import secrets
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Optional

from centurion_cli import kanban_db as kb
from centurion_cli.projects_types import (
    INVITE_TTL_SECONDS,
    PROJECT_CHECKLIST_KEYS,
    VALID_ROLES,
    Program,
    Project,
    ProjectEvent,
    ProjectInvite,
    ProjectMember,
)

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-_]{0,63}$")
_INVITE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_INVITE_LENGTH = 8

_SCHEMA = """
CREATE TABLE IF NOT EXISTS programs (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    purpose TEXT,
    current_phase TEXT NOT NULL DEFAULT 'situation',
    status TEXT NOT NULL DEFAULT 'active',
    owner_profile TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    program_id TEXT REFERENCES programs(id),
    slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    purpose TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    kanban_board_slug TEXT NOT NULL,
    workspace_path TEXT,
    checklist_viable INTEGER NOT NULL DEFAULT 0,
    checklist_agreed INTEGER NOT NULL DEFAULT 0,
    checklist_assigned INTEGER NOT NULL DEFAULT 0,
    checklist_understood INTEGER NOT NULL DEFAULT 0,
    checklist_resourced INTEGER NOT NULL DEFAULT 0,
    checklist_coordinated INTEGER NOT NULL DEFAULT 0,
    checklist_supervised INTEGER NOT NULL DEFAULT 0,
    checklist_completed INTEGER NOT NULL DEFAULT 0,
    checklist_reported INTEGER NOT NULL DEFAULT 0,
    owner_profile TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS project_members (
    project_id TEXT NOT NULL,
    member_type TEXT NOT NULL,
    member_id TEXT NOT NULL,
    role TEXT NOT NULL,
    joined_at REAL NOT NULL,
    invited_by TEXT,
    PRIMARY KEY (project_id, member_type, member_id)
);

CREATE TABLE IF NOT EXISTS project_invites (
    token TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    target_profile TEXT NOT NULL,
    role TEXT NOT NULL,
    created_by TEXT NOT NULL,
    expires_at REAL NOT NULL,
    accepted_at REAL,
    revoked_at REAL
);

CREATE TABLE IF NOT EXISTS project_events (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    actor_profile TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    details_json TEXT,
    created_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_projects_slug ON projects(slug);
CREATE INDEX IF NOT EXISTS idx_projects_program ON projects(program_id);
CREATE INDEX IF NOT EXISTS idx_members_profile ON project_members(member_type, member_id);
CREATE INDEX IF NOT EXISTS idx_invites_project ON project_invites(project_id);
CREATE INDEX IF NOT EXISTS idx_events_project ON project_events(project_id, created_at);
"""


def projects_db_path() -> Path:
    from centurion_constants import get_default_centurion_root

    return get_default_centurion_root() / "projects.db"


def connect() -> sqlite3.Connection:
    path = projects_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> Path:
    with connect() as conn:
        conn.executescript(_SCHEMA)
        conn.commit()
    return projects_db_path()


def _now() -> float:
    return time.time()


def _new_id(prefix: str = "") -> str:
    return f"{prefix}{uuid.uuid4().hex[:12]}" if prefix else uuid.uuid4().hex[:16]


def normalize_slug(slug: str) -> str:
    s = (slug or "").strip().lower()
    if not s:
        raise ValueError("slug is required")
    if not _SLUG_RE.match(s):
        raise ValueError(
            f"invalid slug {slug!r}: 1-64 lowercase alphanumerics, hyphens, underscores"
        )
    return s


def slug_from_title(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if not base:
        base = "project"
    base = base[:48]
    if not _SLUG_RE.match(base):
        base = "project"
    candidate = base
    n = 2
    with connect() as conn:
        while conn.execute(
            "SELECT 1 FROM projects WHERE slug = ?", (candidate,)
        ).fetchone():
            candidate = f"{base}-{n}"
            n += 1
    return candidate


def _row_to_program(row: sqlite3.Row) -> Program:
    return Program(
        id=row["id"],
        title=row["title"],
        purpose=row["purpose"],
        current_phase=row["current_phase"],
        status=row["status"],
        owner_profile=row["owner_profile"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_project(row: sqlite3.Row) -> Project:
    return Project(
        id=row["id"],
        program_id=row["program_id"],
        slug=row["slug"],
        title=row["title"],
        purpose=row["purpose"],
        status=row["status"],
        kanban_board_slug=row["kanban_board_slug"],
        workspace_path=row["workspace_path"],
        owner_profile=row["owner_profile"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        checklist_viable=bool(row["checklist_viable"]),
        checklist_agreed=bool(row["checklist_agreed"]),
        checklist_assigned=bool(row["checklist_assigned"]),
        checklist_understood=bool(row["checklist_understood"]),
        checklist_resourced=bool(row["checklist_resourced"]),
        checklist_coordinated=bool(row["checklist_coordinated"]),
        checklist_supervised=bool(row["checklist_supervised"]),
        checklist_completed=bool(row["checklist_completed"]),
        checklist_reported=bool(row["checklist_reported"]),
    )


def _row_to_member(row: sqlite3.Row) -> ProjectMember:
    return ProjectMember(
        project_id=row["project_id"],
        member_type=row["member_type"],
        member_id=row["member_id"],
        role=row["role"],
        joined_at=row["joined_at"],
        invited_by=row["invited_by"],
    )


def project_to_dict(p: Project) -> dict[str, Any]:
    d: dict[str, Any] = {
        "id": p.id,
        "program_id": p.program_id,
        "slug": p.slug,
        "title": p.title,
        "purpose": p.purpose,
        "status": p.status,
        "kanban_board_slug": p.kanban_board_slug,
        "workspace_path": p.workspace_path,
        "owner_profile": p.owner_profile,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }
    for key in PROJECT_CHECKLIST_KEYS:
        d[key] = getattr(p, key)
    return d


def append_event(
    conn: sqlite3.Connection,
    *,
    project_id: str,
    actor_profile: str,
    action: str,
    entity_type: str,
    entity_id: str,
    details: Optional[dict[str, Any]] = None,
) -> str:
    event_id = _new_id("evt_")
    conn.execute(
        "INSERT INTO project_events "
        "(id, project_id, actor_profile, action, entity_type, entity_id, details_json, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            event_id,
            project_id,
            actor_profile,
            action,
            entity_type,
            entity_id,
            json.dumps(details) if details else None,
            _now(),
        ),
    )
    return event_id


def is_member(
    conn: sqlite3.Connection,
    project_id: str,
    profile: str,
) -> bool:
    row = conn.execute(
        "SELECT 1 FROM project_members "
        "WHERE project_id = ? AND member_type = 'profile' AND member_id = ?",
        (project_id, profile),
    ).fetchone()
    return row is not None


def get_member_role(
    conn: sqlite3.Connection,
    project_id: str,
    profile: str,
) -> Optional[str]:
    row = conn.execute(
        "SELECT role FROM project_members "
        "WHERE project_id = ? AND member_type = 'profile' AND member_id = ?",
        (project_id, profile),
    ).fetchone()
    return row["role"] if row else None


def require_member(
    conn: sqlite3.Connection,
    project_id: str,
    profile: str,
    *,
    min_role: Optional[str] = None,
) -> str:
    role = get_member_role(conn, project_id, profile)
    if not role:
        raise PermissionError(f"profile {profile!r} is not a member of this project")
    if min_role == "owner" and role != "owner":
        raise PermissionError("owner role required")
    if min_role == "contributor" and role not in ("owner", "contributor"):
        raise PermissionError("contributor role required")
    return role


def add_member(
    conn: sqlite3.Connection,
    *,
    project_id: str,
    profile: str,
    role: str,
    invited_by: Optional[str] = None,
) -> None:
    if role not in VALID_ROLES:
        raise ValueError(f"invalid role: {role}")
    conn.execute(
        "INSERT OR REPLACE INTO project_members "
        "(project_id, member_type, member_id, role, joined_at, invited_by) "
        "VALUES (?, 'profile', ?, ?, ?, ?)",
        (project_id, profile, role, _now(), invited_by),
    )


def create_program(
    *,
    title: str,
    purpose: Optional[str] = None,
    owner_profile: str,
    current_phase: str = "situation",
) -> Program:
    init_db()
    now = _now()
    program_id = _new_id("prog_")
    with connect() as conn:
        conn.execute(
            "INSERT INTO programs (id, title, purpose, current_phase, status, owner_profile, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'active', ?, ?, ?)",
            (program_id, title.strip(), purpose, current_phase, owner_profile, now, now),
        )
        append_event(
            conn,
            project_id=program_id,
            actor_profile=owner_profile,
            action="program.created",
            entity_type="program",
            entity_id=program_id,
            details={"title": title},
        )
        conn.commit()
        row = conn.execute("SELECT * FROM programs WHERE id = ?", (program_id,)).fetchone()
    return _row_to_program(row)


def create_project(
    *,
    title: str,
    owner_profile: str,
    slug: Optional[str] = None,
    purpose: Optional[str] = None,
    program_id: Optional[str] = None,
    workspace_path: Optional[str] = None,
    status: str = "draft",
) -> Project:
    init_db()
    kb.init_db()
    normed_slug = normalize_slug(slug) if slug else slug_from_title(title)
    now = _now()
    project_id = _new_id("proj_")

    kb.create_board(
        normed_slug,
        name=title.strip(),
        description=purpose or "",
        default_workdir=workspace_path,
    )

    with connect() as conn:
        if program_id:
            prog = conn.execute(
                "SELECT id FROM programs WHERE id = ?", (program_id,)
            ).fetchone()
            if not prog:
                raise ValueError(f"program not found: {program_id}")

        conn.execute(
            "INSERT INTO projects ("
            "id, program_id, slug, title, purpose, status, kanban_board_slug, "
            "workspace_path, owner_profile, created_at, updated_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                project_id,
                program_id,
                normed_slug,
                title.strip(),
                purpose,
                status,
                normed_slug,
                workspace_path,
                owner_profile,
                now,
                now,
            ),
        )
        add_member(
            conn,
            project_id=project_id,
            profile=owner_profile,
            role="owner",
            invited_by=None,
        )
        append_event(
            conn,
            project_id=project_id,
            actor_profile=owner_profile,
            action="project.created",
            entity_type="project",
            entity_id=project_id,
            details={"slug": normed_slug, "title": title},
        )
        conn.commit()
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return _row_to_project(row)


def _resolve_project(conn: sqlite3.Connection, ref: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM projects WHERE slug = ? OR id = ?", (ref, ref)
    ).fetchone()
    if not row:
        raise ValueError(f"project not found: {ref}")
    return row


def get_project_for_profile(ref: str, profile: str) -> Project:
    with connect() as conn:
        row = _resolve_project(conn, ref)
        require_member(conn, row["id"], profile)
        return _row_to_project(row)


def list_projects_for_profile(profile: str) -> list[Project]:
    init_db()
    with connect() as conn:
        rows = conn.execute(
            "SELECT p.* FROM projects p "
            "JOIN project_members m ON m.project_id = p.id "
            "WHERE m.member_type = 'profile' AND m.member_id = ? "
            "ORDER BY p.updated_at DESC",
            (profile,),
        ).fetchall()
    return [_row_to_project(r) for r in rows]


def list_programs_for_profile(profile: str) -> list[Program]:
    init_db()
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM programs WHERE owner_profile = ? ORDER BY updated_at DESC",
            (profile,),
        ).fetchall()
    return [_row_to_program(r) for r in rows]


def list_members(project_id: str) -> list[ProjectMember]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM project_members WHERE project_id = ? ORDER BY joined_at",
            (project_id,),
        ).fetchall()
    return [_row_to_member(r) for r in rows]


def _new_invite_token() -> str:
    return "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(_INVITE_LENGTH))


def create_invite(
    *,
    project_ref: str,
    target_profile: str,
    created_by: str,
    role: str = "contributor",
    ttl_seconds: int = INVITE_TTL_SECONDS,
) -> ProjectInvite:
    from centurion_cli.profiles import profile_exists

    if role not in VALID_ROLES or role == "owner":
        raise ValueError("invite role must be contributor or viewer")
    target = target_profile.strip().lower()
    if target == "default":
        pass  # default profile always exists
    elif not profile_exists(target):
        raise ValueError(f"profile not found: {target}")

    init_db()
    with connect() as conn:
        row = _resolve_project(conn, project_ref)
        project_id = row["id"]
        require_member(conn, project_id, created_by, min_role="owner")
        if is_member(conn, project_id, target):
            raise ValueError(f"profile {target!r} is already a member")

        token = _new_invite_token()
        while conn.execute(
            "SELECT 1 FROM project_invites WHERE token = ?", (token,)
        ).fetchone():
            token = _new_invite_token()

        expires = _now() + ttl_seconds
        conn.execute(
            "INSERT INTO project_invites "
            "(token, project_id, target_profile, role, created_by, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (token, project_id, target, role, created_by, expires),
        )
        append_event(
            conn,
            project_id=project_id,
            actor_profile=created_by,
            action="invite.created",
            entity_type="invite",
            entity_id=token,
            details={"target_profile": target, "role": role},
        )
        conn.commit()
        inv = conn.execute(
            "SELECT * FROM project_invites WHERE token = ?", (token,)
        ).fetchone()
    return ProjectInvite(
        token=inv["token"],
        project_id=inv["project_id"],
        target_profile=inv["target_profile"],
        role=inv["role"],
        created_by=inv["created_by"],
        expires_at=inv["expires_at"],
        accepted_at=inv["accepted_at"],
        revoked_at=inv["revoked_at"],
    )


def accept_invite(*, token: str, profile: str) -> Project:
    init_db()
    now = _now()
    with connect() as conn:
        inv = conn.execute(
            "SELECT * FROM project_invites WHERE token = ?", (token.strip().upper(),)
        ).fetchone()
        if not inv:
            raise ValueError("invite not found")
        if inv["revoked_at"]:
            raise ValueError("invite was revoked")
        if inv["accepted_at"]:
            raise ValueError("invite already accepted")
        if inv["expires_at"] < now:
            raise ValueError("invite expired")
        if inv["target_profile"] != profile:
            raise PermissionError(
                f"invite is for profile {inv['target_profile']!r}, not {profile!r}"
            )

        project_id = inv["project_id"]
        add_member(
            conn,
            project_id=project_id,
            profile=profile,
            role=inv["role"],
            invited_by=inv["created_by"],
        )
        conn.execute(
            "UPDATE project_invites SET accepted_at = ? WHERE token = ?",
            (now, inv["token"]),
        )
        append_event(
            conn,
            project_id=project_id,
            actor_profile=profile,
            action="member.joined",
            entity_type="profile",
            entity_id=profile,
            details={"role": inv["role"], "invite": inv["token"]},
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
    return _row_to_project(row)


def revoke_member(
    *,
    project_ref: str,
    target_profile: str,
    actor_profile: str,
) -> None:
    init_db()
    with connect() as conn:
        row = _resolve_project(conn, project_ref)
        project_id = row["id"]
        require_member(conn, project_id, actor_profile, min_role="owner")
        if target_profile == actor_profile:
            raise ValueError("cannot revoke yourself; transfer ownership first")
        target_role = get_member_role(conn, project_id, target_profile)
        if not target_role:
            raise ValueError(f"profile {target_profile!r} is not a member")
        if target_role == "owner":
            raise ValueError("cannot revoke another owner")

        conn.execute(
            "DELETE FROM project_members "
            "WHERE project_id = ? AND member_type = 'profile' AND member_id = ?",
            (project_id, target_profile),
        )
        append_event(
            conn,
            project_id=project_id,
            actor_profile=actor_profile,
            action="member.revoked",
            entity_type="profile",
            entity_id=target_profile,
        )
        conn.commit()


def revoke_invite(*, token: str, actor_profile: str) -> None:
    init_db()
    with connect() as conn:
        inv = conn.execute(
            "SELECT * FROM project_invites WHERE token = ?", (token.strip().upper(),)
        ).fetchone()
        if not inv:
            raise ValueError("invite not found")
        require_member(conn, inv["project_id"], actor_profile, min_role="owner")
        conn.execute(
            "UPDATE project_invites SET revoked_at = ? WHERE token = ?",
            (_now(), inv["token"]),
        )
        conn.commit()


def update_checklist(
    *,
    project_ref: str,
    profile: str,
    updates: dict[str, bool],
) -> Project:
    init_db()
    valid = set(PROJECT_CHECKLIST_KEYS)
    bad = set(updates) - valid
    if bad:
        raise ValueError(f"unknown checklist keys: {bad}")

    with connect() as conn:
        row = _resolve_project(conn, project_ref)
        require_member(conn, row["id"], profile, min_role="contributor")
        sets = ", ".join(f"{k} = ?" for k in updates)
        vals = [1 if updates[k] else 0 for k in updates]
        vals.append(_now())
        vals.append(row["id"])
        conn.execute(
            f"UPDATE projects SET {sets}, updated_at = ? WHERE id = ?",
            vals,
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (row["id"],)
        ).fetchone()
    return _row_to_project(updated)


def list_events(project_id: str, *, limit: int = 50) -> list[ProjectEvent]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM project_events WHERE project_id = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (project_id, limit),
        ).fetchall()
    return [
        ProjectEvent(
            id=r["id"],
            project_id=r["project_id"],
            actor_profile=r["actor_profile"],
            action=r["action"],
            entity_type=r["entity_type"],
            entity_id=r["entity_id"],
            details_json=r["details_json"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


def get_portfolio(profile: str) -> dict[str, Any]:
    """Programs + projects visible to profile."""
    programs = list_programs_for_profile(profile)
    projects = list_projects_for_profile(profile)
    by_program: dict[str | None, list[dict[str, Any]]] = {}
    for p in projects:
        by_program.setdefault(p.program_id, []).append(project_to_dict(p))
    return {
        "programs": [
            {
                "id": g.id,
                "title": g.title,
                "purpose": g.purpose,
                "current_phase": g.current_phase,
                "status": g.status,
                "owner_profile": g.owner_profile,
                "projects": by_program.get(g.id, []),
            }
            for g in programs
        ],
        "standalone_projects": by_program.get(None, []),
    }
