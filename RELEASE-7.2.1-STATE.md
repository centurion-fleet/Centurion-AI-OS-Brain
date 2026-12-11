# RELEASE 7.2.1 — STATE

**Status: BUILT and VERIFIED. NOT SIGNED. NOT PUBLISHED.**
Prepared 11 Dec 2026. Nothing on this page has reached an owner.

## Artefact

| field | value |
|---|---|
| file | `brain/linux/dist/centurion-brain-7.2.1-1.fc45.x86_64.rpm` |
| size | 73,572,568 bytes |
| sha256 | `2aa9b255c857270c07ed3dea873273b06a398e328066295a3f40c2f0a41216c2` |
| built on | Fedora 45, Python 3.15.2 (this host) |
| signed | **NO** — `CENTURION_RPM_SIGN` not set, no release key configured |
| build tree | `~/builds/7.2.1` (git worktree of branch `release/7.2.1`) |

**Superseded, do not upload:** `/tmp/7.2.1-superseded-lib64dir.rpm`
(73,450,150 bytes, sha256 `d04a601d32ac07a3f4a010b44947de6272ddf6de8d016b44cf93f7a9000b5e9a`).
It shipped `venv/lib64` as a directory. Replaced before anything was published.

## What this release fixes

1. **The bundled venv no longer drifts off the host Python.**
   `python3 -m venv` writes `bin/python3 -> /usr/bin/python3` — a generic link.
   A distro bump (F44→F45, 3.14→3.15) re-points it while `lib/python3.14/`
   site-packages and every `cpython-314` C extension stay put. Pure-Python still
   imports, so nothing looks broken; `cffi`/`cryptography` fail, which kills
   vault autounlock and makes the licence report *unactivated*.
   Now pinned to the versioned `/usr/bin/python3.X` at build time, build fails
   loudly if that binary is absent, and `PYTHON_PIN` records the requirement.

2. **`Requires: python3.<build minor>`** (was bare `python3`), so dnf cannot
   hand a 3.14 venv to a 3.15 host. Verified satisfiable:
   `rpm -q --whatprovides python3.15` → `python3-3.15.2-1.fc45`.

3. **`venv/lib64` stays a symlink to `lib`.** Fedora 45 makes it a real
   directory; rpm refuses to swap a directory for a symlink and aborts before
   any scriptlet runs. Normalised before `pip install`, recreated in
   `%posttrans`.

4. **`fix-venv-python-drift.sh`** ships in the tree — idempotent detect/repair
   for boxes already affected, with a pyvenv.cfg backup and recorded symlink
   targets.

5. Completes the 7.2.1 lockstep bump the branch had left half-done.
   `centurion_cli/__init__.py`, `pyproject.toml` and `acp_registry/agent.json`
   were still 7.2.0 — and the packager reads `__version__` first, so the build
   would have carried the live version number and been invisible to every Brain.

## Verification actually run (all on the built artefact)

```
rpm -qpi                     Name: centurion-brain  7.2.1-1.fc45  x86_64
rpm -qp --requires           python3.15
rpm -qpl | wc -l             20,697      (7.1.6: 20,700-ish; 7.2.0 fc44: 17,934)
rpm -qpl | grep -c rpmbuild  0           (nested build trees absent)
PYTHON_PIN shipped           1
cp315 C extensions           78
lib64 as shipped             lrwxrwxrwx  lib64 -> lib
venv/bin/python{,3,3.15}     -> /usr/bin/python3.15   (was the generic link in 7.1.6)
```

Import test from the **packaged** venv, extracted from the RPM, not from the host:

```
python 3.15.2 | cffi 2.1.1 | crypto 49.0.0 | agent.vault OK | centurion_cli 7.2.1
```

Upgrade safety — file **type** changes are what make rpm abort:

| comparison | common paths | type changes |
|---|---|---|
| published 7.1.6 fc45 → 7.2.1 | 17,860 | **0** |
| installed 7.2.0 fc44 → 7.2.1 | 5,953 | **0** |

`lib64` is `link → link` in both; in 7.1.6 it is absent entirely, so it is an
addition, not a swap.

## Still outstanding before this can be called a release

- [ ] **Sign it** (`CENTURION_RPM_SIGN`), then recompute the sha256 — signing
      changes the bytes.
- [ ] **Decide which build the channel serves.** `brain_installer` is a single
      published row. It currently serves **7.2.0 fc44**. Publishing a
      `Requires: python3.15` build there offers it to Fedora 44 Brains, which
      dnf will refuse. Either repoint the channel at fc45 (F44 owners keep
      7.2.0) or keep the channel on fc44 and add 7.2.1 to
      `lib/releases/build-variants.ts` as the fc45 variant, as 7.1.6 was.
- [ ] GitHub Release on `centurion-fleet/Centurion-AI-OS-Brain` with the RPM
      **and** a `.sha256` beside it.
- [ ] Registry entry (`lib/releases/registry.ts`), ticker in all 15 locales,
      release page, update-instructions PDF, release register (automatic).
- [ ] `scripts/verify-release-surfaces.sh 7.2.1` must exit clean before the
      words "published" or "live" are used.
- [ ] Branch `release/7.2.1` is **local only** — not pushed.

## Notes for whoever picks this up

- Build with `bash brain/linux/scripts/package-brain-rpm.sh` from the worktree
  root. Do not use `brain/linux/packaging/fedora/build-rpm.sh` — that builds
  the different `centurion-desktop` package.
- The 7.1.6 fc45 artefact (`53a0ba8e…`) still carries the generic
  `bin/python3 -> /usr/bin/python3`, i.e. it has the drift fault this release
  fixes. It works today only because its venv and the host agree on 3.15.
