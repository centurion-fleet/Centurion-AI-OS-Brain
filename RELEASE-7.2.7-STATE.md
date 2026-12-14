# RELEASE 7.2.7 — STATE

**Status: BUILT, SIGNED, UPLOADED to GitHub, SITE DEPLOYED and VERIFIED.**
Prepared 14 December 2026.

## Subject

Plexus (one file, `brain/web-dashboard/public/plexus.html`, md5 `d6d8e1003a905c827fe6557aa5e94081`):

- The spider is driven by the thought's own `mission_id` (and `target_id` when present) → the
  mission node on the map. Word-matching cluster names is only the fallback; no match = no move.
- The dwell timer no longer picks a random topic — removed. Starts at the centre, waits.
- Ribbon names what is being read: `<MISSION> · <thought>`.
- Glow: cell radius 1.75→1.95 (+12px), gradient stops 0.52/0.36/0.20/0.08, halo 0.14→0.18.
- Opens instantly: last good snapshot in localStorage (`plexus.snapshot.v1`, lean copy 1.49 MB of
  data, ~2.97 MB in WebKit's utf-16 store) is drawn on the first frame, live data replaces it.
- Last thought from the SSE replay is applied in `layoutDone()` once nodes exist.

Desktop default tab confirmed `plexus` (`stack.set_visible_child_name("plexus")`), `open_focus_tab`
is `#[allow(dead_code)]` so nothing steals focus at launch.

## Artefact

| field | value |
|---|---|
| file | `centurion-brain-7.2.7-1.fc45.x86_64.rpm` |
| size | 73,628,795 bytes (7.2.6: 73,622,450) |
| sha256 | `00ff3c51e4b16d01a51882eab301db1904cccd4b70cc1113b0c00c7435d1d1f9` |
| built on | Fedora 45, Python 3.15.2 |
| signed | YES — release key 25CB4090…8FA41F8F, `rpm -K` → digests signatures OK |
| build tree | `~/builds/7.2.7` (branch `release/7.2.7`, from `release/7.2.6`) |
| github | release `brain-7.2.7`, RPM + .sha256, anonymous download hash matches |

## Verification

```
rpm -K                  digests signatures OK
rpm -qpl | wc -l        20,708   (7.2.6: 20,707)
plexus.html in package  md5 == source (d6d8e100…)
rpm-file-type-diff      0 type changes vs 7.2.6
surfaces                2-6 PASS; raw keys clean; /en: no '7.2.6'; channel FAIL (7.2.0, expected)
                        ?python=3.15 → 7.2.7
live page               cached render on load; ribbon names the mission; spider targets mission node
```

## Channel decision

Variant release: channel stays 7.2.0 fc44; `BUILD_VARIANTS[0]` = 7.2.7 fc45.
