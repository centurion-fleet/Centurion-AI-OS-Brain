# RELEASE 7.2.4 — STATE

**Status: BUILT, SIGNED, UPLOADED to GitHub, SITE DEPLOYED and VERIFIED; running on the Brain.**
Prepared 14 December 2026.

## Subject

Plexus — a dissipating trail behind the eye (40 s, several jumps deep) and sixteen legs whose
fan is centred on the bearing to the target, gripping and pulling the body. One file changed:
`brain/web-dashboard/public/plexus.html` (md5 `e4d79a95d2054cc348cc9c84089b0261`).

## Artefact

| field | value |
|---|---|
| file | `centurion-brain-7.2.4-1.fc45.x86_64.rpm` |
| size | 73,614,351 bytes (7.2.3: 73,610,918) |
| sha256 | `a65564508c1d6dbc550654b75f4bbd490915da7ca457e7e2c623110a4d90fa19` |
| built on | Fedora 45, Python 3.15.2 |
| signed | YES — release key 25CB4090…8FA41F8F, `rpm -K` → digests signatures OK |
| build tree | `~/builds/7.2.4` (branch `release/7.2.4`, from `release/7.2.3`) |
| github | release `brain-7.2.4`, RPM + .sha256, anonymous download hash matches |

## Verification

```
rpm -qpi                Name: centurion-brain  7.2.4-1.fc45  x86_64
rpm -qp --requires      python3.15
rpm -K                  digests signatures OK
rpm -qpl | wc -l        20,705   (7.2.3: 20,704)
plexus.html in package  md5 == source (e4d79a95…)
type diff vs 7.2.3      TYPE CHANGES: 0
surfaces                channel FAIL (7.2.0 — expected); 2-6 PASS; raw keys clean
```

## Channel decision

Variant release: channel stays 7.2.0 fc44; `BUILD_VARIANTS[0]` = 7.2.4 fc45.

## Local machine

- `brain-desktop.service` (transient, user) runs `~/builds/7.2.4/brain/target/release/centurion-desktop`
  with `CENTURION_PLEXUS_URL=http://127.0.0.1:9321/plexus.html` (live deck server from the checkout).
- Installed `/usr/bin/centurion-desktop` is still 7.2.0 until the owner runs
  `sudo dnf install ~/builds/7.2.4/brain/linux/dist/centurion-brain-7.2.4-1.fc45.x86_64.rpm`.
