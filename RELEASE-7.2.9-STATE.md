# Release 7.2.9 — "Hear it speak" (variant, Fedora 45 / Python 3.15)

Built 19 Dec 2026 from `release/7.2.9` (worktree `~/builds/7.2.9`, off `release/7.2.8`).

## Artefact

- `centurion-brain-7.2.9-1.fc45.x86_64.rpm` — 73,728,913 bytes
- sha256 `b1b40a1a3a64a45fe41d475243b4ebfec41cff39e888a3d57cf4f6c931fc10b0`
- Signed with 25CB40901F8344D3704F9A4AC9E747578FA41F8F — `rpm -K` → digests signatures OK
- File count 20,710 (previous 20,709); `rpm-file-type-diff.py` → 0 type changes
- Payload check: `gateway/platforms/api_server.py` contains `_handle_audio_speech`;
  `web/src/pages/ChatPage.tsx` contains `play voice`

## Commits in this release

- `8f51da688` dashboard chat: play-voice button (POST /api/tts in web_server.py, api.speakText,
  ChatPage speaker button + /api/events message.complete capture)
- `49dd4b417` api_server: POST /v1/audio/speech — the Brain's own voice over the API
  (also carries the desk same-origin CORS fix `_origin_allowed(origin, own_origin)`
  from the working tree)
- `62dc73e4c` bump 7.2.9 (five files + Cargo.lock)

## Published

- GitHub Release `brain-7.2.9` (centurion-fleet/Centurion-AI-OS-Brain) — RPM + .sha256
- Site: registry entry, BUILD_VARIANTS[0], ticker (15 locales), update sheet PDF
  (`/releases/centurion-brain-7.2.9-update-instructions.pdf`), deploy e53... → aliased 1human1ai.com
- Variant API `?python=3.15` → 7.2.9, sha256 matches

## Verification (verify-release-surfaces.sh 7.2.9 https://www.1human1ai.com 7.2.8)

- Surface 1 update channel: FAIL — channel stays 7.2.0 fc44 (expected: variant release)
- Surfaces 2–6 PASS; history preserved; /en has no 7.2.8

## Not done

- Portal (chat.1human1ai.com / 1human1ai.com chat) LISTEN + MIC changes were deployed
  separately the same evening (v5-prod commits 6271152 / 0836ea4).
- Dashboard play-voice button reaches an installed Brain only after `dnf install` of this RPM.
