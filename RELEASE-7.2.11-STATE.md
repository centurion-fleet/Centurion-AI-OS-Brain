# Release 7.2.11 — "Pick the voice" (variant, Fedora 45 / Python 3.15)

Built 22 Dec 2026 from `release/7.2.11` (worktree `~/builds/7.2.11`, off `release/7.2.10`).

## Artefact

- `centurion-brain-7.2.11-1.fc45.x86_64.rpm` — 73,739,028 bytes
- sha256 `e037d28c7199bcbb57de9f7fd3a9baecf468697dadfeecaafcaf277768634ea8`
- Signed 25CB4090…8FA41F8F — `rpm -K` → digests signatures OK
- File count 20,715 (previous 20,714); rpm-file-type-diff → 0 type changes

## Commits

- `cd29d2538` tts: per-request voice override — /v1/audio/speech accepts `voice`
  (titus|friday), `text_to_speech_tool(text, voice=…)` applies it for one call
  without touching config (tools/tts_tool.py, gateway/platforms/api_server.py,
  tests/tools/test_tts_voice_override.py — 5 tests pass)
- `2e60dec04` bump 7.2.11 (five files + Cargo.lock)

## Hub side (v5-prod, 2e4ed64)

- Voice picker (Titus / Friday) in HostedChat and TitusChat; per-browser
  localStorage; sent as `voice` on every /api/chat/*/tts call (whitelisted).

## Published

- GitHub Release `brain-7.2.11` — RPM + .sha256 (73,739,028 / 107)
- Site registry, BUILD_VARIANTS[0], ticker (15 locales), update sheet PDF, deploy, push `9b750ae`
- Variant API `?python=3.15` → 7.2.11, sha256 e037d28c…

## Verification

- Surface 1 FAIL (channel stays 7.2.0 fc44 — expected for a variant), 2–6 PASS
- /en carries no 7.2.10; 7.2.10 kept in the register

## Open

- The hosted fleet is v7.1.0 — no /v1/audio/speech there, so the picker on hosted
  falls back to the browser voice until those boxes are updated (unmanaged; awaiting
  the owner's word).
