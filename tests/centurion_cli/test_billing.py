"""Tests for Centurion billing gate (Phase 0 — BYOK until portal is live)."""

from centurion_cli.billing import is_billing_enabled
from centurion_cli.models import CANONICAL_PROVIDERS, get_picker_providers


def test_billing_disabled_by_default():
    assert is_billing_enabled({"billing": {"enabled": False}}) is False
    assert is_billing_enabled({}) is False
    assert is_billing_enabled({"billing": {}}) is False


def test_default_config_keeps_billing_disabled_until_portal_live():
    from centurion_cli.config import DEFAULT_CONFIG

    assert is_billing_enabled(DEFAULT_CONFIG) is False


def test_billing_enabled_when_config_true():
    assert is_billing_enabled({"billing": {"enabled": True}}) is True
    assert is_billing_enabled({"billing": {"enabled": "true"}}) is True


def test_picker_hides_nous_and_openrouter_when_billing_disabled():
    slugs = [p.slug for p in get_picker_providers(billing_enabled=False)]
    assert "nous" not in slugs
    assert "openrouter" not in slugs
    assert slugs[0] == "deepseek"
    assert "anthropic" in slugs[:6]


def test_picker_includes_nous_when_billing_enabled():
    slugs = [p.slug for p in get_picker_providers(billing_enabled=True)]
    assert "nous" in slugs
    assert "openrouter" not in slugs


def test_openrouter_still_in_canonical_list_for_runtime():
    assert CANONICAL_PROVIDERS[0].slug == "openrouter"
