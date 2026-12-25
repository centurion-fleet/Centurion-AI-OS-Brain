"""Tests for centurion_cli.projects_db."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from centurion_cli import kanban_db as kb
from centurion_cli import projects_db as pdb
from centurion_cli.profiles import create_profile


@pytest.fixture
def home_env(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    home = tmp_path / ".centurion"
    home.mkdir()
    monkeypatch.setenv("CENTURION_HOME", str(home))
    pdb.init_db()
    kb.init_db()
    return home


def test_create_project_creates_kanban_board(home_env):
    project = pdb.create_project(title="My App", owner_profile="default")
    assert project.slug
    assert kb.board_exists(project.kanban_board_slug)


def test_list_projects_scoped_to_member(home_env):
    pdb.create_project(title="Alpha", owner_profile="default")
    create_profile("coder", no_skills=True)
    assert len(pdb.list_projects_for_profile("default")) == 1
    assert len(pdb.list_projects_for_profile("coder")) == 0


def test_invite_accept_flow(home_env, monkeypatch):
    create_profile("coder", no_skills=True)
    project = pdb.create_project(title="Shared", owner_profile="default")

    invite = pdb.create_invite(
        project_ref=project.slug,
        target_profile="coder",
        created_by="default",
        role="contributor",
    )
    assert len(invite.token) == 8

    joined = pdb.accept_invite(token=invite.token, profile="coder")
    assert joined.id == project.id
    assert len(pdb.list_projects_for_profile("coder")) == 1

    members = pdb.list_members(project.id)
    profiles = {m.member_id for m in members}
    assert profiles == {"default", "coder"}


def test_invite_wrong_profile_rejected(home_env):
    create_profile("coder", no_skills=True)
    create_profile("writer", no_skills=True)
    project = pdb.create_project(title="Shared", owner_profile="default")
    invite = pdb.create_invite(
        project_ref=project.slug,
        target_profile="coder",
        created_by="default",
    )
    with pytest.raises(PermissionError):
        pdb.accept_invite(token=invite.token, profile="writer")


def test_invite_expired(home_env, monkeypatch):
    create_profile("coder", no_skills=True)
    project = pdb.create_project(title="Shared", owner_profile="default")
    invite = pdb.create_invite(
        project_ref=project.slug,
        target_profile="coder",
        created_by="default",
        ttl_seconds=1,
    )
    time.sleep(1.1)
    with pytest.raises(ValueError, match="expired"):
        pdb.accept_invite(token=invite.token, profile="coder")


def test_revoke_member(home_env):
    create_profile("coder", no_skills=True)
    project = pdb.create_project(title="Shared", owner_profile="default")
    invite = pdb.create_invite(
        project_ref=project.slug,
        target_profile="coder",
        created_by="default",
    )
    pdb.accept_invite(token=invite.token, profile="coder")
    pdb.revoke_member(
        project_ref=project.slug,
        target_profile="coder",
        actor_profile="default",
    )
    assert len(pdb.list_projects_for_profile("coder")) == 0


def test_non_member_cannot_view(home_env):
    create_profile("coder", no_skills=True)
    project = pdb.create_project(title="Secret", owner_profile="default")
    with pytest.raises(PermissionError):
        pdb.get_project_for_profile(project.slug, "coder")


def test_update_checklist(home_env):
    project = pdb.create_project(title="Checklist", owner_profile="default")
    updated = pdb.update_checklist(
        project_ref=project.slug,
        profile="default",
        updates={"checklist_viable": True, "checklist_agreed": True},
    )
    assert updated.checklist_viable is True
    assert updated.checklist_agreed is True


def test_append_event_recorded(home_env):
    project = pdb.create_project(title="Audit", owner_profile="default")
    events = pdb.list_events(project.id)
    actions = [e.action for e in events]
    assert "project.created" in actions
