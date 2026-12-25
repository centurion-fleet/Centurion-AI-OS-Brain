"""Tests for centurion_cli.projects CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from centurion_cli import projects_db as pdb
from centurion_cli.profiles import create_profile
from centurion_cli.projects import project_command


@pytest.fixture
def home_env(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    home = tmp_path / ".centurion"
    home.mkdir()
    monkeypatch.setenv("CENTURION_HOME", str(home))
    pdb.init_db()
    return home


def _args(**kwargs):
    base = {
        "json": False,
        "project_cmd": "list",
        "title": None,
        "slug": None,
        "purpose": None,
        "program_id": None,
        "workspace_path": None,
        "status": "draft",
        "ref": None,
        "profile": None,
        "role": "contributor",
        "token": None,
        "all": False,
    }
    base.update(kwargs)
    return argparse.Namespace(**base)


def test_cli_create_and_list(home_env, capsys):
    rc = project_command(_args(project_cmd="create", title="CLI Project"))
    assert rc == 0
    out = capsys.readouterr().out
    assert "Created project" in out

    rc = project_command(_args(project_cmd="list"))
    assert rc == 0
    assert "CLI Project" in capsys.readouterr().out


def test_cli_invite_accept(home_env, capsys, monkeypatch):
    create_profile("coder", no_skills=True)
    project_command(_args(project_cmd="create", title="Collab", json=True))
    import json
    slug = json.loads(capsys.readouterr().out)["slug"]

    rc = project_command(_args(
        project_cmd="invite",
        ref=slug,
        profile="coder",
        role="contributor",
    ))
    assert rc == 0
    out = capsys.readouterr().out
    token_line = [ln for ln in out.splitlines() if "Token:" in ln][0]
    token = token_line.split("Token:")[1].strip()

    coder_home = home_env / "profiles" / "coder"
    monkeypatch.setenv("CENTURION_HOME", str(coder_home))
    rc = project_command(_args(project_cmd="accept", token=token))
    assert rc == 0
    assert "Joined project" in capsys.readouterr().out
