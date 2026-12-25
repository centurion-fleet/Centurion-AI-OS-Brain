# Projects Dashboard — Design RFC

Home-anchored shared projects for multi-profile Centurion collaboration.
Ports concepts from the 8Guardians Target-System (`Program → Project → checklist`)
without Supabase/Prisma.

## Storage

- `~/.centurion/projects.db` — SQLite (WAL), shared across profiles
- Each project binds 1:1 to a Kanban board slug under `~/.centurion/kanban/boards/<slug>/`

## Authorization

- `project_members` table: `member_type=profile`, `member_id=<profile name>`
- Invite tokens: 8-char, 7-day TTL, single-use accept
- Roles: `owner`, `contributor`, `viewer`

## Surfaces

- CLI: `centurion project …`
- Dashboard: `plugins/projects/dashboard/` tab at `/projects`
- Kanban: execution layer via "Open board" → `/kanban?board=<slug>`

## Deferred

- Fleet peer invites (v2)
- Artifact vault / blockchain anchor (issue #13 phase 2)
- Battle plans, debug module from Target-System
