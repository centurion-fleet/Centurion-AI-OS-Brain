# Release 7.2.10 — "The stable datum" (variant, Fedora 45 / Python 3.15)

Built 22 Dec 2026 from `release/7.2.10` (worktree `~/builds/7.2.10`, off `release/7.2.9`).

## Artefact

- `centurion-brain-7.2.10-1.fc45.x86_64.rpm` — 73,738,886 bytes
- sha256 `6fe0af9065c07b346403526d5b62f878d603d3e9db67253c2b0ddad8ac94735b`
- Signed with 25CB40901F8344D3704F9A4AC9E747578FA41F8F — `rpm -K` → digests signatures OK
- File count 20,714 (previous 20,710); `rpm-file-type-diff.py` → 0 type changes
- Payload check: `agent/prompt_builder.py` carries `build_stable_datum_prompt`;
  `centurion_cli/default_stable_datum.py` present

## Commits in this release

- `dfc3e3ec2` stable datum: ~/.centurion/state/stable-datum.md is read first in the
  system prompt (agent/prompt_builder.py, agent/system_prompt.py, run_agent.py,
  centurion_cli/config.py, centurion_cli/default_stable_datum.py,
  tests/agent/test_stable_datum_prompt.py — 6 tests pass)
- `19d7f9ecc` bump 7.2.10 (five files + Cargo.lock)

## What it does

- `build_stable_datum_prompt()` loads `~/.centurion/state/stable-datum.md` (capped at
  6000 chars) and the system prompt puts it ahead of project context.
- Seeded as a template on first run by `ensure_centurion_home()`; an untouched
  template is NOT injected.
- Outside MEMORY.md, so the memory curator cannot demoate or evict it.

Deliberately NOT in the RPM (owner ruling, 22 Dec 2026): the `centurion-doctrine`
skill, the 58-axiom reading and the confusion working — training material, not
product; they quote LRH text and the RPM is a public download.

## Published

- GitHub Release `brain-7.2.10` — RPM + `.sha256` (73,738,886 / 107 bytes)
- Site: registry entry, BUILD_VARIANTS[0], ticker (15 locales), update sheet PDF
  (`/releases/centurion-brain-7.2.10-update-instructions.pdf`), deploy → aliased
  1human1ai.com; pushed to origin/main `061e3ee`
- Variant API `?python=3.15` → 7.2.10, sha256 matches

## Verification (verify-release-surfaces.sh 7.2.10 https://www.1human1ai.com 7.2.9)

- Surface 1 update channel: FAIL — channel stays 7.2.0 fc44 (expected: variant release)
- Surfaces 2–6 PASS; history preserved; /en has no 7.2.9
