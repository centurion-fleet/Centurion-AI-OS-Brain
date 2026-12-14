# RELEASE 7.2.2 — STATE

**Status: BUILT, SIGNED, UPLOADED to GitHub. Site entry committed; deploy in flight.**
Prepared 14 December 2026.

## Subject

Plexus — the Brain's opening tab is now one canvas page of the whole nervous map
(brain/web-dashboard/public/plexus.html + brain/linux/centurion-desktop/src/plexus_page.rs),
plus the venv/interpreter pinning that 7.2.1 had built but never shipped.

## Artefact

| field | value |
|---|---|
| file | `centurion-brain-7.2.2-1.fc45.x86_64.rpm` |
| size | 73,603,518 bytes |
| sha256 | `786948625dbf15953fafae7e55a6d404c6e894968fe7655444238db87a5b7064` |
| built on | Fedora 45, Python 3.15.2 |
| signed | YES — release key 25CB4090…8FA41F8F, `rpm -K` says digests signatures OK |
| build tree | `~/builds/7.2.2` (branch `release/7.2.2`, from `release/7.2.1` + Plexus) |
| github | release `brain-7.2.2`, RPM + .sha256, verified by anonymous download |

## Packaging verification (run on the artefact)

```
rpm -qpi                Name: centurion-brain  7.2.2-1.fc45  x86_64
rpm -qp --requires      python3.15
rpm -K                   digests signatures OK
rpm -qpl | wc -l        20,703   (7.2.1: 20,697; 7.2.0 fc44: 17,934)
rpm -qpl | grep -c rpmbuild   0
plexus.html in package  /usr/share/centurion/mission-deck/dist/plexus.html (md5 == source)
binary strings          '7.2.2' present; 'Plexus' present
type diff vs installed 7.2.0   TYPE CHANGES: 0 (5,953 common paths)
packaged venv          python 3.15.2 | cffi 2.1.1 | crypto 49.0.0 | centurion_cli 7.2.2 | agent.vault OK
venv/lib64              lrwxrwxrwx -> lib
```

## Channel decision

**The channel (`/api/v1/releases/latest`) still serves 7.2.0 fc44 and was NOT moved.**
`brain_installer` is a single published row; pointing it at a `Requires: python3.15` build
would offer it to every Fedora 44 Brain, which dnf refuses. 7.2.2 is therefore a
**variant** release: `lib/releases/build-variants.ts` (newest first) carries fc45 7.2.2
above fc44 7.2.0, and the download page names the Fedora and Python on the card.

Surface 1 of `verify-release-surfaces.sh` reporting FAIL (channel 7.2.0 ≠ 7.2.2) is
**expected and correct for this release**. Do not "fix" it by repointing the channel.

## Still outstanding

- [ ] Commit and push `release/7.2.2` in Centurion-AI-OS (branch is local only).
- [ ] A Fedora 44 build of 7.2.2, if the fleet is to get Plexus without a distro move.
- [ ] `brain_installer` has no `python_minor` column, so the in-app updater cannot
      pick the right variant. Until it does, a Fedora 45 Brain is told "up to date"
      at 7.2.0 and must install this package by hand.
