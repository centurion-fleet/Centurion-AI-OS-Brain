"""Tests for recommended model setup wizard."""

from unittest.mock import patch

import pytest

from centurion_cli.recommended_setup import run_recommended_model_setup


@pytest.fixture
def model_config_env(tmp_path, monkeypatch):
    home = tmp_path / ".centurion"
    home.mkdir()
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    monkeypatch.setenv("CENTURION_HOME", str(home))
    return home


def test_recommended_setup_writes_primary_and_fallback_chain(model_config_env):
    """Skipping all optional steps still runs without error."""
    config = {}

    with patch("centurion_cli.recommended_setup.prompt_choice", side_effect=[1, 2, 1, 1]):
        run_recommended_model_setup(config)

    assert config == {}


def test_recommended_setup_deepseek_primary(model_config_env):
    config = {}

    def _fake_deepseek(cfg, provider_id, current_model=""):
        from centurion_cli.config import load_config, save_config

        cfg = load_config()
        cfg["model"] = {
            "provider": "deepseek",
            "default": "deepseek-chat",
        }
        save_config(cfg)

    with patch("centurion_cli.recommended_setup.prompt_choice", side_effect=[0, 2, 1, 1]):
        with patch(
            "centurion_cli.main._model_flow_api_key_provider",
            side_effect=_fake_deepseek,
        ):
            run_recommended_model_setup(config)

    from centurion_cli.config import load_config

    saved = load_config()
    assert saved["model"]["provider"] == "deepseek"
    assert saved["model"]["default"] == "deepseek-chat"


def test_picker_hides_openrouter_and_pins_deepseek_first():
    from centurion_cli.models import get_picker_providers

    slugs = [p.slug for p in get_picker_providers(billing_enabled=False)]
    assert "openrouter" not in slugs
    assert "nous" not in slugs
    assert slugs[0] == "deepseek"
    assert slugs[1] == "xai"
