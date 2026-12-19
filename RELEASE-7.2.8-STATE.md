# RELEASE 7.2.8 — STATE

**Status: BUILT, SIGNED, UPLOADED to GitHub, SITE DEPLOYED and VERIFIED.**
Prepared 19 December 2026.

## Subject

Voice choice in Settings (no Plexus change):

- `tools/tts_tool.py` — `ELEVENLABS_VOICE_ALIASES` = {`titus`: `WzmlX931X1K9JlyMCDRq` (John Shaw — male,
  default), `friday`: `wJA0WSM3SFoaAlEfLkf2` (Centurion Friday — female)}; `_generate_elevenlabs`
  resolves a named voice to its ID (a raw ID still works).
- `centurion_cli/web_server.py` — `_SCHEMA_OVERRIDES["tts.elevenlabs.voice_id"]` is now a select with
  options `["titus", "friday"]` (was a free-text field).
- `centurion_cli/config.py` — DEFAULT_CONFIG `tts.elevenlabs.voice_id = "titus"`.

## Artefact

| field | value |
|---|---|
| file | `centurion-brain-7.2.8-1.fc45.x86_64.rpm` |
| size | 73,718,686 bytes (7.2.7: 73,628,795) |
| sha256 | `56896ea63510ac72a3f0f4e243393d1fd0057305ec3ac3f285c808ed3883084a` |
| built on | Fedora 45, Python 3.15.2 |
| signed | YES — release key 25CB4090…8FA41F8F, `rpm -K` → digests signatures OK |
| build tree | `~/builds/7.2.8` (branch `release/7.2.8`, from `release/7.2.7`) |
| github | release `brain-7.2.8`, RPM + .sha256 |

## Verification

```
rpm -K                  digests signatures OK
rpm -qpl | wc -l        20,709   (7.2.7: 20,708 — +RELEASE-7.2.7-STATE.md swept in)
rpm-file-type-diff      0 type changes vs 7.2.7
payload                 tts_tool.py carries WzmlX931… and "titus"; web_server.py carries the select
surfaces                2-6 PASS; raw keys clean; /en: no '7.2.7'; channel FAIL (7.2.0, expected)
?python=3.15 → 7.2.8
```

Note: the bundle's pip step picked up newer patch versions of jiter (0.19→0.21), markdown_it_py
(4.3.0→4.4.0), tqdm (4.70.1→4.70.2), urllib3 (2.8.0→2.8.1) — that accounts for most of the
+90 KB.

## Channel decision

Variant release: channel stays 7.2.0 fc44; `BUILD_VARIANTS[0]` = 7.2.8 fc45.
