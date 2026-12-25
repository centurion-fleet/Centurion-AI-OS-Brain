"""Guided model setup: DeepSeek primary + Grok/Claude/Gemini fallbacks."""

from __future__ import annotations

import copy
from typing import Any, Callable, Dict, Optional

from centurion_cli.cli_output import print_header, print_info, print_success, print_warning
from centurion_cli.fallback_cmd import (
    _extract_fallback_from_model_cfg,
    _format_entry,
    _read_chain,
    _write_chain,
)
from centurion_cli.setup import prompt_choice


def _append_fallback_entry(config: Dict[str, Any], entry: Dict[str, Any]) -> None:
    chain = _read_chain(config)
    chain.append(entry)
    _write_chain(config, chain)


def _capture_fallback_from_flow(
    config: Dict[str, Any],
    flow_callable: Callable[[], None],
) -> Optional[Dict[str, Any]]:
    """Run a provider flow, capture its model entry, restore the primary model."""
    from centurion_cli.config import load_config, save_config

    primary_snapshot = copy.deepcopy(config.get("model"))
    flow_callable()
    refreshed = load_config()
    entry = _extract_fallback_from_model_cfg(refreshed.get("model"))
    config.clear()
    config.update(refreshed)
    if primary_snapshot is not None:
        config["model"] = copy.deepcopy(primary_snapshot)
    else:
        config.pop("model", None)
    save_config(config)
    return entry


def _print_fallback_chain(config: Dict[str, Any]) -> None:
    model_cfg = config.get("model")
    if isinstance(model_cfg, dict):
        provider = model_cfg.get("provider", "?")
        model = model_cfg.get("default", "?")
        print_success(f"Primary: {model} (via {provider})")
    chain = _read_chain(config)
    if chain:
        print_info("Fallback chain:")
        for idx, entry in enumerate(chain, start=1):
            print_info(f"  {idx}. {_format_entry(entry)}")


def run_recommended_model_setup(config: Dict[str, Any], *, args=None) -> None:
    """Configure DeepSeek primary + Grok/Claude/Gemini fallback chain."""
    from centurion_cli.config import load_config
    from centurion_cli.main import (
        _model_flow_anthropic,
        _model_flow_api_key_provider,
        _model_flow_xai_oauth,
    )

    print_header("Recommended Model Setup")
    print_info("Primary: DeepSeek")
    print_info("Fallbacks: Grok → Claude → Gemini")
    print()

    # Step 1 — DeepSeek primary
    print_header("Step 1/4 — Primary: DeepSeek")
    try:
        primary_idx = prompt_choice(
            "Configure DeepSeek as your primary model?",
            ["Yes — set up DeepSeek now", "Skip — configure later"],
            0,
        )
    except (KeyboardInterrupt, EOFError):
        print()
        return

    if primary_idx == 0:
        _model_flow_api_key_provider(config, "deepseek", "")
        config.update(load_config())

    # Step 2 — Grok secondary fallback
    print()
    print_header("Step 2/4 — Secondary fallback: Grok")
    try:
        grok_idx = prompt_choice(
            "Add Grok to your fallback chain?",
            [
                "xAI API key (api.x.ai)",
                "Grok OAuth (SuperGrok / Premium+)",
                "Skip — configure later",
            ],
            0,
        )
    except (KeyboardInterrupt, EOFError):
        print()
        return

    if grok_idx == 0:
        entry = _capture_fallback_from_flow(
            config,
            lambda: _model_flow_api_key_provider(config, "xai", ""),
        )
        if entry:
            _append_fallback_entry(config, entry)
            print_success(f"Added fallback: {_format_entry(entry)}")
    elif grok_idx == 1:
        entry = _capture_fallback_from_flow(
            config,
            lambda: _model_flow_xai_oauth(config, "", args=args),
        )
        if entry:
            _append_fallback_entry(config, entry)
            print_success(f"Added fallback: {_format_entry(entry)}")

    # Step 3 — Claude tertiary fallback
    print()
    print_header("Step 3/4 — Tertiary fallback: Claude (Anthropic)")
    try:
        claude_idx = prompt_choice(
            "Add Claude to your fallback chain?",
            ["Yes — set up Anthropic API key", "Skip — configure later"],
            0,
        )
    except (KeyboardInterrupt, EOFError):
        print()
        return

    if claude_idx == 0:
        entry = _capture_fallback_from_flow(
            config,
            lambda: _model_flow_anthropic(config, ""),
        )
        if entry:
            _append_fallback_entry(config, entry)
            print_success(f"Added fallback: {_format_entry(entry)}")

    # Step 4 — Gemini tertiary fallback
    print()
    print_header("Step 4/4 — Tertiary fallback: Gemini (Google AI Studio)")
    try:
        gemini_idx = prompt_choice(
            "Add Gemini to your fallback chain?",
            ["Yes — set up Google AI Studio API key", "Skip — configure later"],
            0,
        )
    except (KeyboardInterrupt, EOFError):
        print()
        return

    if gemini_idx == 0:
        entry = _capture_fallback_from_flow(
            config,
            lambda: _model_flow_api_key_provider(config, "gemini", ""),
        )
        if entry:
            _append_fallback_entry(config, entry)
            print_success(f"Added fallback: {_format_entry(entry)}")

    print()
    print_header("Recommended setup summary")
    _print_fallback_chain(config)
    if not _read_chain(config) and not (
        isinstance(config.get("model"), dict) and config["model"].get("provider")
    ):
        print_warning("No models configured yet — run 'centurion model' when ready.")
