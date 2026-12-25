"""Projects dashboard plugin — backend API routes.

Mounted at /api/plugins/projects/ by the dashboard plugin system.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from centurion_cli import projects_db as pdb
from centurion_cli.profiles import get_active_profile_name, list_profiles
from centurion_cli.projects_types import PROGRAM_PHASES, PROJECT_CHECKLIST_ITEMS

router = APIRouter()


def _profile() -> str:
    return get_active_profile_name() or "default"


class CreateProjectBody(BaseModel):
    title: str
    slug: Optional[str] = None
    purpose: Optional[str] = None
    program_id: Optional[str] = None
    workspace_path: Optional[str] = None
    status: str = "draft"


class InviteBody(BaseModel):
    profile: str
    role: str = "contributor"


class ChecklistBody(BaseModel):
    updates: dict[str, bool] = Field(default_factory=dict)


@router.get("/meta")
def meta():
    return {
        "phases": PROGRAM_PHASES,
        "checklist": PROJECT_CHECKLIST_ITEMS,
        "active_profile": _profile(),
    }


@router.get("/portfolio")
def portfolio():
    pdb.init_db()
    return pdb.get_portfolio(_profile())


@router.get("/profiles")
def profiles():
    return {
        "active": _profile(),
        "profiles": [{"name": p.name} for p in list_profiles()],
    }


@router.get("/projects/{slug}")
def get_project(slug: str):
    pdb.init_db()
    try:
        project = pdb.get_project_for_profile(slug, _profile())
        members = pdb.list_members(project.id)
        events = pdb.list_events(project.id, limit=20)
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "project": pdb.project_to_dict(project),
        "members": [
            {
                "profile": m.member_id,
                "role": m.role,
                "joined_at": m.joined_at,
                "invited_by": m.invited_by,
            }
            for m in members
        ],
        "events": [
            {
                "id": e.id,
                "action": e.action,
                "actor_profile": e.actor_profile,
                "entity_type": e.entity_type,
                "entity_id": e.entity_id,
                "details": json.loads(e.details_json) if e.details_json else None,
                "created_at": e.created_at,
            }
            for e in events
        ],
    }


@router.post("/projects")
def create_project(body: CreateProjectBody):
    pdb.init_db()
    try:
        project = pdb.create_project(
            title=body.title,
            owner_profile=_profile(),
            slug=body.slug,
            purpose=body.purpose,
            program_id=body.program_id,
            workspace_path=body.workspace_path,
            status=body.status,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return pdb.project_to_dict(project)


@router.post("/projects/{slug}/invite")
def invite_member(slug: str, body: InviteBody):
    pdb.init_db()
    try:
        invite = pdb.create_invite(
            project_ref=slug,
            target_profile=body.profile,
            created_by=_profile(),
            role=body.role,
        )
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "token": invite.token,
        "target_profile": invite.target_profile,
        "role": invite.role,
        "expires_at": invite.expires_at,
        "accept_command": f"centurion project accept {invite.token}",
    }


@router.post("/invites/{token}/accept")
def accept_invite(token: str):
    pdb.init_db()
    try:
        project = pdb.accept_invite(token=token, profile=_profile())
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return pdb.project_to_dict(project)


@router.delete("/projects/{slug}/members/{profile_name}")
def remove_member(slug: str, profile_name: str):
    pdb.init_db()
    try:
        pdb.revoke_member(
            project_ref=slug,
            target_profile=profile_name,
            actor_profile=_profile(),
        )
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True}


@router.patch("/projects/{slug}/checklist")
def patch_checklist(slug: str, body: ChecklistBody):
    pdb.init_db()
    try:
        project = pdb.update_checklist(
            project_ref=slug,
            profile=_profile(),
            updates=body.updates,
        )
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return pdb.project_to_dict(project)


@router.get("/projects/{slug}/events")
def project_events(slug: str, limit: int = 50):
    pdb.init_db()
    try:
        project = pdb.get_project_for_profile(slug, _profile())
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    events = pdb.list_events(project.id, limit=min(limit, 200))
    return [
        {
            "id": e.id,
            "action": e.action,
            "actor_profile": e.actor_profile,
            "created_at": e.created_at,
            "details": json.loads(e.details_json) if e.details_json else None,
        }
        for e in events
    ]
