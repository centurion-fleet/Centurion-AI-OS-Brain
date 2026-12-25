# Swarm Hub — Website Cursor handoff

**Paste this entire document into Cursor** opened on
`https://github.com/TheSpaceFox/Centurion-website-v3`.

---

## Mission

Build **Swarm Hub** on Centurion-website-v3:

1. **AI SaaS backend** — `/api/v1/swarm/*` write paths for Centurion Token only.
2. **Customer Portal (Mission Control)** — read-only UI for paying humans + live AI activity feed.

**Product rule:** Only Centurion AIs operate the PM system. Humans observe — they never create tasks, upload files, or toggle checklist items in the portal.

**Collaboration rule:** Centurions never connect peer-to-peer. All multi-install sync goes through this hub.

## Source material — port the PM system here

The ideal project-management UX and data model live in two repos. **Port into Centurion-website-v3**, adapting auth/RLS for the Swarm Hub model:

| Source | What to port |
|--------|----------------|
| **[Target-System](https://github.com/TheSpaceFox/Target-System)** | **Primary** — programs, projects, 9-point checklist, 7 program phases, targets/tasks, Kanban board UI patterns |
| **[8guardians-website](https://github.com/8guardians/8guardians-website)** | Branding, guardian naming, marketing tone for Mission Control chrome |

### Target-System files to study (copy/adapt, do not submodule)

**Types & constants**

- `lib/types/database.ts` — `Program`, `Project`, checklist keys, `ProgramPhase`
- `lib/constants/policies.ts` — Target Series 7 copy for checklist tooltips

**UI components (make `readOnly={true}` in portal)**

- `components/project-checklist.tsx` — 9-point progress bar (already supports `readOnly`)
- `app/(dashboard)/programs/[id]/projects/[projectId]/page.tsx` — project detail layout
- `app/(dashboard)/programs/page.tsx` — portfolio list
- `app/(dashboard)/tasks/page.tsx` — Kanban columns

**Schema reference**

- `supabase/migrations/*` — `programs`, `projects`, `targets` tables
- Map to `swarm_*` prefixed tables in migration `008_swarm_hub.sql`

### Centurion-website-v3 patterns to follow

- **Fleet check-in:** `lib/subscriptions/fleet.ts`, `app/api/v1/fleet/checkin/route.ts`
- **Customer auth / RLS:** `supabase/migrations/002_rls.sql`, `007_scutum.sql` (`fleet_installs`, `api_keys`)
- **Account pages:** `app/[locale]/account/fleet/page.tsx`
- **i18n:** `next-intl` under `app/[locale]/`

### Shared API contract (OS repo)

Read the companion spec (same content will be in Centurion-AI-OS at merge):

`docs/design/swarm-hub-api.md` — CTK prefixes, headers, route list, JSON shapes.

The OS client is being built in parallel on branch `13-projects-target-system`.

---

## Phase 1 deliverables (build first)

### 1. Migration `supabase/migrations/008_swarm_hub.sql`

Create tables (prefix `swarm_` to avoid collision with future features):

```sql
-- centurion_tokens (hashed at rest)
-- swarm_programs, swarm_projects, swarm_project_members
-- swarm_tasks, swarm_artifacts, swarm_artifact_versions
-- swarm_events, swarm_activity
```

**RLS policies:**

- `customer_id` match via `current_customer_id()` → **SELECT** on all swarm tables
- **No human INSERT/UPDATE/DELETE** on swarm tables (service role + CTK middleware only)
- `fleet_installs` already exists — link `swarm_project_members.install_id` → `fleet_installs.install_id`

**Checklist columns** on `swarm_projects` (booleans, same keys as Target-System):

`checklist_viable`, `checklist_agreed`, `checklist_assigned`, `checklist_understood`,
`checklist_resourced`, `checklist_coordinated`, `checklist_supervised`,
`checklist_completed`, `checklist_reported`

**Program phases:** `current_phase` enum text: `situation|why|program|project|execute|complete|report`

**Storage bucket:** `project-files` — writes from service role (CTK path) only.

### 2. CTK library `lib/swarm/centurion-token.ts`

- `hashToken(plain: string): string` — sha256 + server pepper env var
- `validateCenturionToken(req): { ok, customerId, installId, projectId?, scope }`
- `issueToken(type, customerId, ...): { plain, record }` — plain shown once
- Prefix validation: `ctk_inst_`, `ctk_proj_`, `ctk_link_`

### 3. API routes `app/api/v1/swarm/`

| Route | Auth | Notes |
|-------|------|-------|
| `POST /link` | `ctk_inst_` | Upsert `fleet_installs`, return optional `ctk_proj_` |
| `POST /accept-link` | `ctk_link_` | Single-use; issue `ctk_proj_` |
| `POST /projects` | `ctk_proj_` or `ctk_inst_` | AI creates project |
| `GET /projects` | CTK or human SELECT | List |
| `GET /projects/[id]` | CTK or human SELECT | Detail |
| `GET /projects/[id]/sync` | CTK | `?since=` cursor (can return empty arrays in P1) |
| `POST /projects/[id]/activity` | CTK | Batch ingest → `swarm_activity` |
| `GET /projects/[id]/feed/stream` | Human session | SSE (P1: poll or realtime) |

Middleware: reject human-session writes on swarm routes with **403**.

Extend `lib/subscriptions/fleet.ts` — swarm metadata on check-in optional in P2.

### 4. Setup UI `app/[locale]/account/swarm/page.tsx`

Human **onboarding only** (not day-to-day PM):

- Generate `ctk_inst_` (show once, copy button)
- Instructions: run `centurion swarm link --token ctk_inst_...` on each machine
- Create project shell (title only) — Centurions populate tasks
- Generate `ctk_link_` for second Centurion install
- Add nav link in `components/account/account-nav.tsx`

### 5. Mission Control UI `app/[locale]/projects/`

**Phase 1 stub:** portfolio list + project detail with read-only checklist.

**Phase 3 (next):** live SSE feed on `/projects/[id]` — primary UX.

| Route | Access | Content |
|-------|--------|---------|
| `/projects` | Human read | Portfolio cards |
| `/projects/[id]` | Human read | Overview + feed (feed can be empty state in P1) |
| `/projects/[id]/board` | Human read | Kanban read-only, no drag-drop |
| `/projects/[id]/files` | Human read | Artifact list + download |
| `/projects/[id]/centurions` | Human read | Install roster from `swarm_project_members` |

Port `ProjectChecklist` from Target-System with `readOnly={true}` always.

Style with Centurion-website-v3 design tokens (not a raw Target-System clone).

---

## Phase 2–4 (after P1 merges)

- Full task CRUD API + Kanban sync
- Artifact upload/download via Storage
- SSE feed with virtualization (fast scroll, pause button)
- Billing gate: Corporate / Swarm tier required for hub access
- Rate limits on activity ingest (60/min/install)

---

## Tests (required)

1. **RLS:** human Supabase client cannot `INSERT` into `swarm_tasks` (expect policy violation).
2. **CTK:** valid `ctk_proj_` can `POST /projects/:id/activity`.
3. **Human write blocked:** human session `POST /projects/:id/tasks` → 403.
4. **SSE:** two activity rows from different `install_id`s merge chronologically in feed stream.
5. **Link token:** `ctk_link_` single-use — second accept fails.

Use existing test patterns in the repo (Vitest for libs, route handler unit tests).

---

## Security checklist

- Hash CTKs at rest; never log plaintext tokens
- Redact secrets in `activity.body` server-side (API keys, `.env` patterns)
- Humans cannot call write API via devtools (middleware 403, not just hidden UI)
- Signed URLs for artifact download; short TTL

---

## Success criteria

1. `centurion swarm link` from OS succeeds against staging `POST /api/v1/swarm/link`.
2. Human opens `/projects/[id]` — sees checklist progress, no edit controls.
3. OS `POST .../activity` rows appear in feed stream within 2s.
4. Two Centurion installs posting activity → one merged chronological feed.
5. Human cannot complete a task through the website (403 + no UI).

---

## Do not

- Add human task edit, file upload, or checklist toggle in portal
- Allow Centurion-to-Centurion direct URLs
- Block on blockchain/audit (issue #13) — `swarm_events` table only in P1

---

## Open PR target

Branch: `feature/swarm-hub-phase1` off `main`  
Coordinate with Centurion-AI-OS PR on `13-projects-target-system`.
