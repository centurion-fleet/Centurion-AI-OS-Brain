# RELEASE 7.2.6 — STATE

**Status: BUILT, SIGNED, UPLOADED to GitHub, SITE DEPLOYED and VERIFIED; running on the Brain.**
Prepared 14 December 2026.

## Subject

Plexus — the dark bed under each topic cell (an ellipse drawn at 1.16x) and the rim hairline are
removed; the glow of each cloud is raised (centre opacity 0.20 → 0.48, +0.26 while read; lobes
0.11 → 0.18; outer halo 0.055 → 0.14) with a tighter falloff (bright to 28% of radius, nearly dark
by 78%) so the clouds stay separate. Carries 7.2.5 (fitted cells, neuron lattice, ring and tool
strip removed).
One file changed: `brain/web-dashboard/public/plexus.html` (md5 `f304e8abfd8bbf2ca83e0b7e1b3f6d36`).

## Artefact

| field | value |
|---|---|
| file | `centurion-brain-7.2.6-1.fc45.x86_64.rpm` |
| size | 73,622,450 bytes (7.2.5: 73,620,599) |
| sha256 | `2ce40ff9b6293c6ff022600b4a16e4a9623b1bc9a8817af3d28a2145b6426cf7` |
| built on | Fedora 45, Python 3.15.2 |
| signed | YES — release key 25CB4090…8FA41F8F, `rpm -K` → digests signatures OK |
| build tree | `~/builds/7.2.6` (branch `release/7.2.6`, from `release/7.2.5`) |
| github | release `brain-7.2.6`, RPM + .sha256, anonymous download hash matches |

## Verification

```
rpm -K                  digests signatures OK
rpm -qpl | wc -l        20,707   (7.2.5: 20,706)
plexus.html in package  md5 == source (f304e8ab…)
rpm-file-type-diff      0 type changes vs 7.2.5
surfaces                2-6 PASS; raw keys clean; /en: no '7.2.5'; channel FAIL (7.2.0, expected)
                        ?python=3.15 → 7.2.6; /en/download names 7.2.6
```

## Channel decision

Variant release: channel stays 7.2.0 fc44; `BUILD_VARIANTS[0]` = 7.2.6 fc45.

## Local machine

- `brain-desktop.service` (transient, user) runs `~/builds/7.2.6/brain/target/release/centurion-desktop`
  with `CENTURION_PLEXUS_URL=http://127.0.0.1:9321/plexus.html`.
- Installed `/usr/bin/centurion-desktop` is still the old package until the owner runs
  `sudo dnf install ~/builds/7.2.6/brain/linux/dist/centurion-brain-7.2.6-1.fc45.x86_64.rpm`.
