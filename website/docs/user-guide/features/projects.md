---
sidebar_position: 13
title: "Projects"
description: "Shared projects across Centurion profiles with Kanban boards and profile invites"
---

# Projects — Shared Collaboration

Projects are a home-anchored collaboration layer shared across all Centurion profiles on one machine. Each project gets its own Kanban board for task execution, a readiness checklist (from the 8Guardians Target-System model), and profile-to-profile invites.

## Quick start

```bash
centurion project init
centurion project create "My App" --purpose "Ship v1 together"
centurion project invite my-app --profile coder --role contributor
# Share the printed token with the coder profile:
centurion -p coder project accept <TOKEN>
```

Open the dashboard — a **Projects** tab appears before Kanban:

```bash
centurion dashboard
```

## Concepts

| Concept | Description |
|---------|-------------|
| **Project** | Bounded collaboration envelope with title, purpose, checklist, members |
| **Kanban board** | Auto-created per project; same slug as the project |
| **Member** | A Centurion profile (`default`, `coder`, …) with a role |
| **Invite** | One-time token; target profile must run `project accept` |

## Roles

| Role | Can view | Can edit checklist | Can invite | Can revoke |
|------|----------|-------------------|------------|------------|
| owner | yes | yes | yes | yes |
| contributor | yes | yes | no | no |
| viewer | yes | no | no | no |

## CLI reference

```bash
centurion project list
centurion project show <slug>
centurion project members <slug>
centurion project revoke <slug> --profile <name>
centurion project profiles    # list profiles available to invite
```

## Kanban integration

Every project creates a Kanban board with the same slug. Open it from the Projects tab (**Open Kanban board**) or:

```bash
centurion kanban boards switch <slug>
```

Spawn a Kanban swarm scoped to the project tenant:

```bash
centurion kanban swarm --tenant <slug> ...
```

## Storage

- Database: `~/.centurion/projects.db`
- Shared across profiles (same anchor as Kanban)
- No cloud dependency

## See also

- [Kanban](./kanban.md) — task board and dispatcher
- [Profiles](../user-guide/profiles.md) — multi-profile isolation
- Design RFC: `docs/design/projects-dashboard.md`
