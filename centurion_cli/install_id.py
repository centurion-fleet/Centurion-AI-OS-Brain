"""Stable install identifier for Swarm Hub / fleet check-in.

The install id is home-anchored at ``{get_default_centurion_root()}/install_id``
so all profiles on the same machine share one fleet identity.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from centurion_constants import get_default_centurion_root

_INSTALL_FILE = "install_id"


def install_id_path() -> Path:
    return get_default_centurion_root() / _INSTALL_FILE


def get_install_id() -> str:
    """Return a persistent UUID for this Centurion installation."""
    path = install_id_path()
    if path.is_file():
        value = path.read_text(encoding="utf-8").strip()
        if value:
            return value

    path.parent.mkdir(parents=True, exist_ok=True)
    value = str(uuid.uuid4())
    path.write_text(value + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return value
