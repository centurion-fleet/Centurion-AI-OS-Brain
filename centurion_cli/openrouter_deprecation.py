"""Deprecation helpers for legacy OpenRouter configurations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

_SESSION_WARNED = False


def _model_provider(config: Dict[str, Any]) -> str:
    model_cfg = config.get("model")
    if isinstance(model_cfg, dict):
        return str(model_cfg.get("provider") or "").strip().lower()
    return ""


def openrouter_deprecation_active(config: Optional[Dict[str, Any]] = None) -> bool:
    """Return True when the user still has an active OpenRouter configuration."""
    if config is None:
        from centurion_cli.config import load_config

        config = load_config() or {}
    if _model_provider(config) == "openrouter":
        return True
    try:
        from centurion_cli.config import get_env_value

        if str(get_env_value("OPENROUTER_API_KEY") or "").strip():
            return True
    except Exception:
        pass
    return False


def openrouter_deprecation_messages() -> List[str]:
    return [
        "OpenRouter is deprecated and no longer offered to new users.",
        "Migrate with: centurion setup model --recommended",
        "Or pick another provider: centurion model",
    ]


def maybe_warn_openrouter_deprecated(config: Optional[Dict[str, Any]] = None) -> None:
    """Print a one-per-process deprecation notice for legacy OpenRouter users."""
    global _SESSION_WARNED
    if _SESSION_WARNED or not openrouter_deprecation_active(config):
        return
    _SESSION_WARNED = True
    print()
    print("⚠  OpenRouter is deprecated — migrate your provider configuration:")
    for line in openrouter_deprecation_messages():
        print(f"   {line}")
    print()
