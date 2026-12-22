"""Tests for the stable-datum block in the system prompt.

``~/.centurion/state/stable-datum.md`` is the one datum a Centurion aligns
everything else to. It must be injected when the owner has written one, not
injected while it is still the shipped template, and never escape its cap.
"""

import agent.prompt_builder as pb
from centurion_cli.default_stable_datum import DEFAULT_STABLE_DATUM_MD


def _home(tmp_path, monkeypatch):
    monkeypatch.setattr(pb, "get_centurion_home", lambda: tmp_path)
    monkeypatch.setattr("centurion_cli.config.ensure_centurion_home", lambda: None)
    return tmp_path


def test_no_file_returns_empty(tmp_path, monkeypatch):
    _home(tmp_path, monkeypatch)
    assert pb.build_stable_datum_prompt() == ""


def test_empty_file_returns_empty(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch)
    (home / "state").mkdir()
    (home / "state" / "stable-datum.md").write_text("   \n", encoding="utf-8")
    assert pb.build_stable_datum_prompt() == ""


def test_untouched_template_is_not_injected(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch)
    (home / "state").mkdir()
    (home / "state" / "stable-datum.md").write_text(DEFAULT_STABLE_DATUM_MD, encoding="utf-8")
    assert pb.build_stable_datum_prompt() == ""


def test_owner_datum_is_injected_first(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch)
    (home / "state").mkdir()
    (home / "state" / "stable-datum.md").write_text(
        "1. **Owner** — Adrian.\n3. **Mission** — build 1association1ai.com.\n",
        encoding="utf-8",
    )
    block = pb.build_stable_datum_prompt()
    assert block.startswith("# STABLE DATUM")
    assert "build 1association1ai.com" in block
    assert "align by the hierarchy" in block


def test_long_datum_is_truncated(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch)
    (home / "state").mkdir()
    (home / "state" / "stable-datum.md").write_text("x" * 20000, encoding="utf-8")
    block = pb.build_stable_datum_prompt()
    assert "[...truncated]" in block
    assert len(block) < pb.STABLE_DATUM_MAX_CHARS + 1000


def test_template_seeded_on_ensure_home(tmp_path, monkeypatch):
    from centurion_cli import config

    monkeypatch.setattr(config, "get_centurion_home", lambda: tmp_path)
    monkeypatch.setattr(config, "is_managed", lambda: False)
    config.ensure_centurion_home()
    seeded = tmp_path / "state" / "stable-datum.md"
    assert seeded.exists()
    assert seeded.read_text(encoding="utf-8") == DEFAULT_STABLE_DATUM_MD
    # An owner edit is never overwritten by a later ensure_centurion_home().
    seeded.write_text("1. **Owner** — Adrian.\n", encoding="utf-8")
    config.ensure_centurion_home()
    assert seeded.read_text(encoding="utf-8") == "1. **Owner** — Adrian.\n"
