"""Shared types and constants for Centurion Projects (Target-System port)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ProgramPhase = Literal[
    "situation", "why", "program", "project", "execute", "complete", "report"
]
ProgramStatus = Literal["active", "completed", "inactive"]
ProjectStatus = Literal["draft", "active", "completed", "archived"]
MemberRole = Literal["owner", "contributor", "viewer"]
MemberType = Literal["profile"]

PROGRAM_PHASES: list[dict[str, str]] = [
    {"key": "situation", "label": "Situation", "description": "Analyze the current scene"},
    {"key": "why", "label": "WHY", "description": "Determine underlying cause or purpose"},
    {"key": "program", "label": "Program", "description": "Develop the overall program"},
    {"key": "project", "label": "Project", "description": "Break down into specific projects"},
    {"key": "execute", "label": "Execute", "description": "Carry out targets in sequence"},
    {"key": "complete", "label": "Complete", "description": "Finish and verify completion"},
    {"key": "report", "label": "Report", "description": "Document results and submit report"},
]

PROJECT_CHECKLIST_KEYS: tuple[str, ...] = (
    "checklist_viable",
    "checklist_agreed",
    "checklist_assigned",
    "checklist_understood",
    "checklist_resourced",
    "checklist_coordinated",
    "checklist_supervised",
    "checklist_completed",
    "checklist_reported",
)

PROJECT_CHECKLIST_ITEMS: list[dict[str, str]] = [
    {"key": "checklist_viable", "label": "Viable", "description": "Project is doable and worthwhile"},
    {"key": "checklist_agreed", "label": "Agreed Upon", "description": "All parties agreed"},
    {"key": "checklist_assigned", "label": "Assigned", "description": "Personnel assigned"},
    {"key": "checklist_understood", "label": "Understood", "description": "Assignees understand the work"},
    {"key": "checklist_resourced", "label": "Resourced", "description": "Resources allocated"},
    {"key": "checklist_coordinated", "label": "Coordinated", "description": "Actions coordinated"},
    {"key": "checklist_supervised", "label": "Supervised", "description": "Supervision in place"},
    {"key": "checklist_completed", "label": "Completed", "description": "Work completed"},
    {"key": "checklist_reported", "label": "Reported", "description": "Completion reported"},
]

INVITE_TTL_SECONDS = 7 * 24 * 3600  # 7 days
VALID_ROLES: frozenset[str] = frozenset({"owner", "contributor", "viewer"})


@dataclass
class Program:
    id: str
    title: str
    purpose: str | None
    current_phase: str
    status: str
    owner_profile: str
    created_at: float
    updated_at: float


@dataclass
class Project:
    id: str
    program_id: str | None
    slug: str
    title: str
    purpose: str | None
    status: str
    kanban_board_slug: str
    workspace_path: str | None
    owner_profile: str
    created_at: float
    updated_at: float
    checklist_viable: bool = False
    checklist_agreed: bool = False
    checklist_assigned: bool = False
    checklist_understood: bool = False
    checklist_resourced: bool = False
    checklist_coordinated: bool = False
    checklist_supervised: bool = False
    checklist_completed: bool = False
    checklist_reported: bool = False


@dataclass
class ProjectMember:
    project_id: str
    member_type: str
    member_id: str
    role: str
    joined_at: float
    invited_by: str | None


@dataclass
class ProjectInvite:
    token: str
    project_id: str
    target_profile: str
    role: str
    created_by: str
    expires_at: float
    accepted_at: float | None
    revoked_at: float | None


@dataclass
class ProjectEvent:
    id: str
    project_id: str
    actor_profile: str
    action: str
    entity_type: str
    entity_id: str
    details_json: str | None
    created_at: float
