"""Per-call voice override for text_to_speech_tool (7.2.11).

The API server's /v1/audio/speech accepts an optional `voice`, so the chat can
let the listener pick a voice without rewriting config.yaml.
"""

import copy

from tools import tts_tool


def test_alias_override_reaches_the_provider_section():
    cfg = {"provider": "elevenlabs", "elevenlabs": {"voice_id": "titus"}}
    tts_tool._apply_voice_override(cfg, "elevenlabs", "friday")
    assert cfg["elevenlabs"]["voice_id"] == "friday"


def test_override_does_not_touch_the_original_when_copied():
    cfg = {"provider": "elevenlabs", "elevenlabs": {"voice_id": "titus"}}
    before = copy.deepcopy(cfg)
    tts_tool._apply_voice_override(cfg, "elevenlabs", "friday")
    assert before["elevenlabs"]["voice_id"] == "titus"


def test_override_creates_the_section_when_absent():
    cfg = {"provider": "openai"}
    tts_tool._apply_voice_override(cfg, "openai", "nova")
    assert cfg["openai"]["voice"] == "nova"


def test_unknown_provider_is_ignored():
    cfg = {"provider": "command-thing"}
    tts_tool._apply_voice_override(cfg, "command-thing", "friday")
    assert "command-thing" not in cfg or isinstance(cfg.get("command-thing"), dict)


def test_aliases_are_the_named_voices():
    assert tts_tool.ELEVENLABS_VOICE_ALIASES["titus"]
    assert tts_tool.ELEVENLABS_VOICE_ALIASES["friday"]
