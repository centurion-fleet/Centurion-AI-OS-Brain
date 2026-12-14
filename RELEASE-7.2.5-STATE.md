# RELEASE 7.2.5 — STATE

**Status: BUILT, SIGNED, UPLOADED to GitHub, SITE DEPLOYED and VERIFIED; running on the Brain.**
Prepared 14 December 2026.

## Subject

Plexus — each topic drawn as a cell fitted to its own members (ellipse from the mean and
covariance of its nodes), a light neuron lattice inside (613 links), the ring of abbreviated dots
and the bottom row of squares removed. Also carries the 7.2.4 trail and reaching legs.
One file changed: `brain/web-dashboard/public/plexus.html`
(md5 `7c08c55215d96550700579b1b8871bac`).

## Artefact

| field | value |
|---|---|
| file | `centurion-brain-7.2.5-1.fc45.x86_64.rpm` |
| size | 73,620,599 bytes (7.2.4: 73,614,351) |
| sha256 | `51ea6b87b4a5fe5769583c62f2b5a02b6ee2b7ca42e6f2902659485c96144af4` |
| built on | Fedora 45, Python 3.15.2 |
| signed | YES — release key 25CB4090…8FA41F8F, `rpm -K` → digests signatures OK |
| build tree | `~/builds/7.2.5` (branch `release/7.2.5`, from `release/7.2.4`) |
| github | release `brain-7.2.5`, RPM + .sha256, anonymous download hash matches |

## Verification

```
rpm -K                  digests signatures OK
rpm -qpl | wc -l        20,706   (7.2.4: 20,705)
plexus.html in package  md5 == source (7c08c552…)
surfaces                2-6 PASS; raw keys clean; channel FAIL (7.2.0, expected)
                        ?python=3.15 → 7.2.5; /en/download names 7.2.5
live page               ring + toolstrip display:none; 43 hubs; 613 lattice links; 0 errors
```

## Channel decision

Variant release: channel stays 7.2.0 fc44; `BUILD_VARIANTS[0]` = 7.2.5 fc45.

## Local machine

- `brain-desktop.service` (transient, user) runs `~/builds/7.2.5/brain/target/release/centurion-desktop`
  with `CENTURION_PLEXUS_URL=http://127.0.0.1:9321/plexus.html`.
- The owner opened the installed 7.2.0 app at 14:30; it was stopped and replaced by the 7.2.5
  development build so the screen shows the new Plexus.
- Installed `/usr/bin/centurion-desktop` is still 7.2.0 until the owner runs
  `sudo dnf install ~/builds/7.2.5/brain/linux/dist/centurion-brain-7.2.5-1.fc45.x86_64.rpm`.
