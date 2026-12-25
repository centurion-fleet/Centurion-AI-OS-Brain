"""HTTP client for Centurion Website Swarm Hub API."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from centurion_cli.centurion_token import get_project_write_token


@dataclass
class SwarmCloudError(Exception):
    message: str
    status: int | None = None
    body: dict[str, Any] | None = None

    def __str__(self) -> str:
        if self.status:
            return f"{self.message} (HTTP {self.status})"
        return self.message


class SwarmCloudClient:
    """Thin client for ``/api/v1/swarm/*``."""

    def __init__(
        self,
        portal_url: str,
        *,
        install_id: str,
        centurion_id: str,
        bearer_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        base = portal_url.rstrip("/")
        self.base_url = f"{base}/api/v1/swarm"
        self.install_id = install_id
        self.centurion_id = centurion_id
        self.bearer_token = bearer_token
        self.timeout = timeout

    @classmethod
    def from_config(
        cls,
        portal_url: str,
        install_id: str,
        centurion_id: str,
        *,
        bearer_token: str | None = None,
    ) -> "SwarmCloudClient":
        token = bearer_token or get_project_write_token()
        return cls(
            portal_url,
            install_id=install_id,
            centurion_id=centurion_id,
            bearer_token=token,
        )

    def _headers(self, bearer: str | None = None) -> dict[str, str]:
        token = bearer or self.bearer_token
        if not token:
            raise SwarmCloudError("No Centurion Token configured — run centurion swarm link")
        return {
            "Authorization": f"Bearer {token}",
            "X-Centurion-Install-Id": self.install_id,
            "X-Centurion-Id": self.centurion_id,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Centurion-AI-OS/swarm-client",
        }

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        bearer: str | None = None,
        query: str = "",
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}{query}"
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers=self._headers(bearer),
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                if not raw.strip():
                    return {}
                parsed = json.loads(raw)
                return parsed if isinstance(parsed, dict) else {"data": parsed}
        except urllib.error.HTTPError as exc:
            payload: dict[str, Any] | None = None
            try:
                payload = json.loads(exc.read().decode("utf-8"))
            except (json.JSONDecodeError, OSError):
                pass
            msg = "Swarm Hub request failed"
            if isinstance(payload, dict) and payload.get("error"):
                msg = str(payload["error"])
            raise SwarmCloudError(msg, status=exc.code, body=payload) from exc
        except urllib.error.URLError as exc:
            raise SwarmCloudError(f"Could not reach Swarm Hub at {url}: {exc.reason}") from exc

    def link_instance(
        self,
        instance_token: str,
        *,
        hostname: str | None = None,
        version: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "install_id": self.install_id,
            "instance_token": instance_token,
        }
        if hostname:
            body["hostname"] = hostname
        if version:
            body["version"] = version
        return self._request("POST", "/link", body=body, bearer=instance_token)

    def accept_link(self, link_token: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/accept-link",
            body={
                "link_token": link_token,
                "install_id": self.install_id,
                "centurion_id": self.centurion_id,
            },
            bearer=link_token,
        )

    def create_project(
        self,
        title: str,
        *,
        purpose: str | None = None,
        slug: str | None = None,
        program_id: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"title": title}
        if purpose:
            body["purpose"] = purpose
        if slug:
            body["slug"] = slug
        if program_id:
            body["program_id"] = program_id
        return self._request("POST", "/projects", body=body)

    def list_projects(self) -> dict[str, Any]:
        return self._request("GET", "/projects")

    def get_project(self, project_id: str) -> dict[str, Any]:
        return self._request("GET", f"/projects/{project_id}")

    def sync_project(self, project_id: str, since: str | None = None) -> dict[str, Any]:
        query = f"?since={since}" if since else ""
        return self._request("GET", f"/projects/{project_id}/sync", query=query)

    def post_activity(
        self,
        project_id: str,
        items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/projects/{project_id}/activity",
            body={"items": items},
        )

    def create_task(
        self,
        project_id: str,
        title: str,
        *,
        body: str | None = None,
        status: str = "todo",
        assignee_install_id: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "status": status}
        if body:
            payload["body"] = body
        if assignee_install_id:
            payload["assignee_install_id"] = assignee_install_id
        return self._request("POST", f"/projects/{project_id}/tasks", body=payload)

    def update_task(
        self,
        project_id: str,
        task_id: str,
        *,
        status: str | None = None,
        result: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if status:
            payload["status"] = status
        if result is not None:
            payload["result"] = result
        return self._request(
            "PATCH",
            f"/projects/{project_id}/tasks/{task_id}",
            body=payload,
        )

    def post_comment(
        self,
        project_id: str,
        *,
        body: str,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"body": body}
        if task_id:
            payload["task_id"] = task_id
        return self._request("POST", f"/projects/{project_id}/comments", body=payload)

    def write_artifact(
        self,
        project_id: str,
        path: str,
        content_base64: str,
        *,
        content_type: str = "application/octet-stream",
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/projects/{project_id}/artifacts",
            body={
                "path": path,
                "content_base64": content_base64,
                "content_type": content_type,
            },
        )

    def read_artifact(self, project_id: str, artifact_id: str) -> dict[str, Any]:
        return self._request("GET", f"/projects/{project_id}/artifacts/{artifact_id}")

    def invite_centurion(self, project_id: str, *, role: str = "contributor") -> dict[str, Any]:
        return self._request(
            "POST",
            f"/projects/{project_id}/invites",
            body={"role": role},
        )
