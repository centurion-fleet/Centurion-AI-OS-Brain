"""CLI for Swarm Hub — ``centurion swarm …`` subcommand."""

from __future__ import annotations

import argparse
import json
import platform
import socket
import sys
from typing import Any

from centurion_cli import centurion_token as ctk
from centurion_cli import project_sync as psync
from centurion_cli.install_id import get_install_id
from centurion_cli.swarm_cloud import SwarmCloudClient, SwarmCloudError
from centurion_cli.swarm_runtime import centurion_id, make_client, portal_url, project_id
from centurion_cli.swarm_sync_worker import run_daemon_loop, run_sync_tick


def _client(bearer: str | None = None) -> SwarmCloudClient:
    return make_client(bearer=bearer)


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, default=str))


def build_parser(parent_subparsers: argparse._SubParsersAction) -> argparse.ArgumentParser:
    parser = parent_subparsers.add_parser(
        "swarm",
        help="Swarm Hub — cloud collaboration via Centurion Website",
        description=(
            "Pair this install to the hosted Swarm Hub, sync projects, and "
            "collaborate with other Centurions through centurion.ai (no peer links)."
        ),
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    subs = parser.add_subparsers(dest="swarm_cmd", metavar="command")
    subs.required = True

    link_p = subs.add_parser("link", help="Pair this install with your customer account")
    link_p.add_argument("--token", required=True, help="Instance token (ctk_inst_…) from /account/swarm")

    subs.add_parser("status", help="Show install id and stored Centurion Tokens")

    accept_p = subs.add_parser("accept-link", help="Join a project via one-time link token")
    accept_p.add_argument("token", help="Link token (ctk_link_…)")

    create_p = subs.add_parser("create-project", help="Create a project on Swarm Hub")
    create_p.add_argument("title", help="Project title")
    create_p.add_argument("--purpose", default=None)
    create_p.add_argument("--slug", default=None)
    create_p.add_argument("--program", dest="program_id", default=None)

    sync_p = subs.add_parser("sync", help="Pull incremental state from Swarm Hub")
    sync_p.add_argument(
        "project_id",
        nargs="?",
        default=None,
        help="Project UUID (defaults to linked project)",
    )
    sync_p.add_argument(
        "--once",
        action="store_true",
        help="Sync once and exit (also used by daemon --once)",
    )

    daemon_p = subs.add_parser(
        "daemon",
        help="Run background Swarm Hub sync loop (standalone alternative to gateway)",
    )
    daemon_p.add_argument(
        "--interval",
        type=float,
        default=None,
        help="Seconds between sync ticks (default: swarm.sync_interval_seconds)",
    )
    daemon_p.add_argument("--once", action="store_true", help="Sync once and exit")

    list_p = subs.add_parser("list", help="List projects visible to this install")
    list_p.set_defaults(swarm_cmd="list")

    return parser


def swarm_command(args: argparse.Namespace) -> int:
    cmd = args.swarm_cmd
    as_json = bool(getattr(args, "json", False))

    if cmd == "status":
        data = {
            "install_id": get_install_id(),
            "portal_url": portal_url(),
            "centurion_id": centurion_id(),
            "tokens": ctk.status_dict(),
        }
        if as_json:
            _print_json(data)
        else:
            print(f"Install ID:   {data['install_id']}")
            print(f"Portal URL:   {data['portal_url']}")
            print(f"Centurion ID: {data['centurion_id']}")
            for kind, info in data["tokens"].items():
                if info.get("present"):
                    print(f"  {kind}: {info['token_preview']} (project={info.get('project_id') or '—'})")
                else:
                    print(f"  {kind}: not configured")
        return 0

    if cmd == "link":
        token = args.token.strip()
        if not ctk.validate_token_prefix(token, "instance"):
            print("Error: --token must start with ctk_inst_", file=sys.stderr)
            return 1
        client = _client(bearer=token)
        try:
            from centurion_cli import __version__

            version = __version__
        except Exception:
            version = None
        try:
            result = client.link_instance(
                token,
                hostname=socket.gethostname(),
                version=version or platform.platform(),
            )
        except SwarmCloudError as exc:
            print(f"Link failed: {exc}", file=sys.stderr)
            return 1
        ctk.save_token("instance", token, customer_id=result.get("customer_id"))
        project_token = result.get("project_token")
        if isinstance(project_token, str) and project_token.startswith("ctk_proj_"):
            ctk.save_token(
                "project",
                project_token,
                customer_id=result.get("customer_id"),
                project_id=result.get("project_id"),
            )
        if as_json:
            _print_json({"ok": True, **result})
        else:
            print("Linked to Swarm Hub.")
            if result.get("customer_id"):
                print(f"  Customer: {result['customer_id']}")
            if result.get("project_id"):
                print(f"  Project:  {result['project_id']}")
            print("Run centurion swarm status to verify stored tokens.")
        return 0

    if cmd == "accept-link":
        token = args.token.strip()
        if not ctk.validate_token_prefix(token, "link"):
            print("Error: token must start with ctk_link_", file=sys.stderr)
            return 1
        client = _client(bearer=token)
        try:
            result = client.accept_link(token)
        except SwarmCloudError as exc:
            print(f"Accept failed: {exc}", file=sys.stderr)
            return 1
        project_token = result.get("project_token")
        if isinstance(project_token, str):
            ctk.save_token(
                "project",
                project_token,
                customer_id=result.get("customer_id"),
                project_id=result.get("project_id"),
            )
        if as_json:
            _print_json({"ok": True, **result})
        else:
            print("Joined project on Swarm Hub.")
            if result.get("project_id"):
                print(f"  Project: {result['project_id']}")
        return 0

    if cmd == "create-project":
        client = _client()
        try:
            result = client.create_project(
                args.title,
                purpose=args.purpose,
                slug=args.slug,
                program_id=args.program_id,
            )
        except SwarmCloudError as exc:
            print(f"Create failed: {exc}", file=sys.stderr)
            return 1
        project = result.get("project") or result
        project_id = project.get("id") if isinstance(project, dict) else result.get("id")
        project_token = result.get("project_token")
        if isinstance(project_token, str) and project_id:
            ctk.save_token(
                "project",
                project_token,
                customer_id=result.get("customer_id"),
                project_id=str(project_id),
            )
        if as_json:
            _print_json(result)
        else:
            title = project.get("title") if isinstance(project, dict) else args.title
            print(f"Created project: {title}")
            if project_id:
                print(f"  ID: {project_id}")
        return 0

    if cmd == "sync":
        pid = args.project_id or project_id()
        if not pid:
            print("No project linked — pass project_id or run centurion swarm link", file=sys.stderr)
            return 1
        if getattr(args, "once", False):
            result = run_sync_tick(quiet=False)
            return 0 if result.ok else 1
        client = _client()
        return psync.sync_command(client, pid)

    if cmd == "daemon":
        return run_daemon_loop(
            interval=getattr(args, "interval", None),
            once=bool(getattr(args, "once", False)),
        )

    if cmd == "list":
        client = _client()
        try:
            result = client.list_projects()
        except SwarmCloudError as exc:
            print(f"List failed: {exc}", file=sys.stderr)
            return 1
        if as_json:
            _print_json(result)
        else:
            projects = result.get("projects") or result.get("data") or []
            if not projects:
                print("No projects found.")
            for p in projects:
                if isinstance(p, dict):
                    print(f"{p.get('id', '?'):36s}  {p.get('title', '(untitled)')}")
        return 0

    print(f"Unknown swarm command: {cmd}", file=sys.stderr)
    return 2
