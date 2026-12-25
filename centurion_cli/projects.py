"""CLI for Centurion Projects — ``centurion project …`` subcommand."""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any, Optional

from centurion_cli import projects_db as pdb
from centurion_cli.profiles import get_active_profile_name, list_profiles


def _active_profile() -> str:
    return get_active_profile_name() or "default"


def _fmt_ts(ts: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, default=str))


def build_parser(parent_subparsers: argparse._SubParsersAction) -> argparse.ArgumentParser:
    parser = parent_subparsers.add_parser(
        "project",
        help="Shared projects — collaborate across Centurion profiles",
        description=(
            "Home-anchored project portfolio with Kanban board binding and "
            "profile-to-profile invites."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON",
    )
    subs = parser.add_subparsers(dest="project_cmd", metavar="command")
    subs.required = True

    subs.add_parser("init", help="Create projects.db if missing")

    create_p = subs.add_parser("create", help="Create a project (+ Kanban board)")
    create_p.add_argument("title", help="Project title")
    create_p.add_argument("--slug", help="URL-safe slug (auto-generated if omitted)")
    create_p.add_argument("--purpose", default=None, help="Project purpose / description")
    create_p.add_argument("--program", dest="program_id", default=None, help="Parent program id")
    create_p.add_argument("--workspace", dest="workspace_path", default=None, help="Shared workdir")
    create_p.add_argument(
        "--status",
        default="draft",
        choices=("draft", "active", "completed", "archived"),
    )

    subs.add_parser("list", help="List projects for the active profile")

    show_p = subs.add_parser("show", help="Show project detail")
    show_p.add_argument("ref", help="Project slug or id")

    invite_p = subs.add_parser("invite", help="Invite a profile to the project")
    invite_p.add_argument("ref", help="Project slug or id")
    invite_p.add_argument("--profile", required=True, help="Target profile name")
    invite_p.add_argument(
        "--role",
        default="contributor",
        choices=("contributor", "viewer"),
    )

    accept_p = subs.add_parser("accept", help="Accept a project invite token")
    accept_p.add_argument("token", help="Invite token")

    members_p = subs.add_parser("members", help="List project members")
    members_p.add_argument("ref", help="Project slug or id")

    revoke_p = subs.add_parser("revoke", help="Remove a member from the project")
    revoke_p.add_argument("ref", help="Project slug or id")
    revoke_p.add_argument("--profile", required=True, help="Profile to remove")

    profiles_p = subs.add_parser("profiles", help="List installable Centurion profiles")
    profiles_p.add_argument(
        "--all",
        action="store_true",
        help="Include profiles not on this machine (not supported in v1)",
    )

    return parser


def project_command(args: argparse.Namespace) -> int:
    cmd = args.project_cmd
    as_json = getattr(args, "json", False)
    profile = _active_profile()

    try:
        if cmd == "init":
            path = pdb.init_db()
            if as_json:
                _print_json({"ok": True, "path": str(path)})
            else:
                print(f"Projects database ready at {path}")
            return 0

        if cmd == "create":
            project = pdb.create_project(
                title=args.title,
                owner_profile=profile,
                slug=args.slug,
                purpose=args.purpose,
                program_id=args.program_id,
                workspace_path=args.workspace_path,
                status=args.status,
            )
            if as_json:
                _print_json(pdb.project_to_dict(project))
            else:
                print(f"Created project {project.slug!r} (board: {project.kanban_board_slug})")
                print(f"  id: {project.id}")
                print(f"  Open board: centurion kanban boards switch {project.kanban_board_slug}")
            return 0

        if cmd == "list":
            projects = pdb.list_projects_for_profile(profile)
            if as_json:
                _print_json([pdb.project_to_dict(p) for p in projects])
            else:
                if not projects:
                    print("No projects.")
                    return 0
                for p in projects:
                    print(f"{p.slug:24s}  {p.status:10s}  {p.title}")
            return 0

        if cmd == "show":
            project = pdb.get_project_for_profile(args.ref, profile)
            members = pdb.list_members(project.id)
            if as_json:
                _print_json({
                    "project": pdb.project_to_dict(project),
                    "members": [
                        {
                            "profile": m.member_id,
                            "role": m.role,
                            "joined_at": m.joined_at,
                        }
                        for m in members
                    ],
                })
            else:
                print(f"Project: {project.title} ({project.slug})")
                print(f"  Status: {project.status}")
                print(f"  Board:  {project.kanban_board_slug}")
                if project.purpose:
                    print(f"  Purpose: {project.purpose}")
                print("  Members:")
                for m in members:
                    print(f"    {m.member_id} ({m.role}) since {_fmt_ts(m.joined_at)}")
            return 0

        if cmd == "invite":
            invite = pdb.create_invite(
                project_ref=args.ref,
                target_profile=args.profile,
                created_by=profile,
                role=args.role,
            )
            if as_json:
                _print_json({
                    "token": invite.token,
                    "expires_at": invite.expires_at,
                    "target_profile": invite.target_profile,
                    "role": invite.role,
                })
            else:
                print(f"Invite created for profile {invite.target_profile!r}")
                print(f"  Token: {invite.token}")
                print(f"  Expires: {_fmt_ts(invite.expires_at)}")
                print(f"  Accept: centurion project accept {invite.token}")
            return 0

        if cmd == "accept":
            project = pdb.accept_invite(token=args.token, profile=profile)
            if as_json:
                _print_json(pdb.project_to_dict(project))
            else:
                print(f"Joined project {project.slug!r} as {profile}")
            return 0

        if cmd == "members":
            project = pdb.get_project_for_profile(args.ref, profile)
            members = pdb.list_members(project.id)
            if as_json:
                _print_json([
                    {"profile": m.member_id, "role": m.role, "joined_at": m.joined_at}
                    for m in members
                ])
            else:
                for m in members:
                    print(f"{m.member_id:20s}  {m.role}")
            return 0

        if cmd == "revoke":
            pdb.revoke_member(
                project_ref=args.ref,
                target_profile=args.profile,
                actor_profile=profile,
            )
            if as_json:
                _print_json({"ok": True, "revoked": args.profile})
            else:
                print(f"Revoked {args.profile!r} from project")
            return 0

        if cmd == "profiles":
            infos = list_profiles()
            if as_json:
                _print_json([{"name": p.name, "path": str(p.path)} for p in infos])
            else:
                for p in infos:
                    marker = " *" if p.name == profile else ""
                    print(f"{p.name}{marker}")
            return 0

        print(f"Unknown project command: {cmd}", file=sys.stderr)
        return 2

    except (ValueError, PermissionError) as exc:
        if as_json:
            _print_json({"error": str(exc)})
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
