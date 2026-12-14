# RELEASE 7.2.3 — STATE

**Status: BUILT, SIGNED, UPLOADED to GitHub, SITE DEPLOYED and VERIFIED.**
Prepared 14 December 2026.

## Subject

Plexus refinement — the conceptual eye, optic nerves, a cloud that glows when a leg touches a
topic in it, the spider confined to a circle 30% of the way from screen centre to the edge, and
the clouds turning with the spider / swinging on a topic jump. One file changed:
`brain/web-dashboard/public/plexus.html` (515 nodes, 43 clouds).

## Artefact

| field | value |
|---|---|
| file | `centurion-brain-7.2.3-1.fc45.x86_64.rpm` |
| size | 73,610,918 bytes (7.2.2: 73,603,518) |
| sha256 | `83fec884cd2b19ea32e02295a187eab0a85419c02d9fb64a9b9a497011e9b807` |
| built on | Fedora 45, Python 3.15.2 |
| signed | YES — release key 25CB4090…8FA41F8F, `rpm -K` → digests signatures OK |
| build tree | `~/builds/7.2.3` (branch `release/7.2.3`, from `release/7.2.2` + plexus commit) |
| github | release `brain-7.2.3`, RPM + .sha256, verified by anonymous download (hash matches) |

## Packaging verification

```
rpm -qpi                Name: centurion-brain  7.2.3-1.fc45  x86_64
rpm -qp --requires      python3.15
rpm -K                  digests signatures OK
rpm -qpl | wc -l        20,704   (7.2.2: 20,703)
rpm -qpl | grep -c rpmbuild   0
plexus.html in package  md5 == source (00b3aae9ecf7410b6f7657365883f1db)
binary strings          '7.2.3' present
type diff vs 7.2.2      TYPE CHANGES: 0 (17,926 common paths)
path diff vs 7.2.2      only the dist-info directory moves 7.2.2 → 7.2.3
NOTE                    /usr/lib/centurion/Centurion-AI-OS/RELEASE-7.2.2-STATE.md is swept
                        into the package (doc only, no secrets) — the release state file sat
                        in the release branch root at build time.
```

## Channel decision

Variant release, same as 7.2.2: the channel (`/api/v1/releases/latest`) still serves 7.2.0 fc44
(one published row, `Requires: python3.15` would be refused by every Fedora 44 Brain).
`lib/releases/build-variants.ts` carries fc45 7.2.3 newest; `?python=3.15` resolves to 7.2.3.
Surface 1 of `verify-release-surfaces.sh` FAIL is expected and correct.

## Site surfaces verified (14 Dec 2026)

```
1 channel            FAIL  7.2.0 (expected — variant release)
2 release page       PASS  /en/release/7.2.3 -> 200
3 update sheet       PASS  pdf -> 200
4 homepage ticker    PASS  Sovereign AI Brain 7.2.3 — Plexus: the eye and the clouds
5 footer / JSON-LD   PASS  softwareVersion 7.2.3
6 release register   PASS  top row /en/release/7.2.3; 7.2.2 kept as history
raw-key grep         empty (releaseTicker.badge/cta both present)
/en/download         names centurion-brain-7.2.3-1.fc45.x86_64.rpm
```

## Still outstanding

- [ ] `release/7.2.3` pushed to origin (local branch).
- [ ] Installed Brain on this box is still 7.2.0 — 7.2.3 needs `sudo dnf install` by the owner.
- [ ] `brain_installer` still has no `python_minor` column: the in-app updater cannot pick the
      fc45 variant. Fedora 45 Brains install by hand from the download page.
