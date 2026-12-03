# Feature: Candidates dashboard

**From build-plan:** feature 11
**Build attempt:** 1
**Branch:** feature/candidates-dashboard

## Goal

Give the owner a read-only web view of candidates: counts per status, a
filterable list, and a detail page with the analysis. It is a Nuxt 3 app in
`frontend/` whose server routes call the existing `/candidates` API with the
shared key, so `API_KEY` never reaches the browser.

## In scope

- A Nuxt 3 app in `frontend/` (npm, hand-written `package.json`, no UI library)
- Nuxt server routes that proxy three read-only calls to the Scout API:
  candidate list, candidate detail, and status counts
- Three pages: overview (`/`), list (`/candidates`), detail (`/candidates/[id]`),
  each with loading, empty, not-found (detail), and error states
- A root `.dockerignore` so the API image stops copying `frontend/` (and other
  non-runtime files) into the production container
- `AGENTS.md` Commands for the frontend, plus a short Frontend section in `coding-standards.md`

## Out of scope

- **Hosting/deploying the dashboard and its access protection.** Both are still
  open in the project plan. This build runs locally only and **must not be
  exposed publicly** until a later feature adds access protection (see Open questions).
- Any write action (create, edit, status change, analysis)
- Changes to the Python API (`app/`, `alembic/`, `tests/`), including a counts endpoint
- A frontend test runner (see Open questions), CI, and Docker images for the frontend

## Build loop

- Step review: `feature` - build all steps, then review the whole feature once.
- Checkpoint commits: disabled. `/complete` creates the single feature commit.
- Per-step checks: `npm run build` in `frontend/` must pass. Runtime done-whens
  (curl against server routes, page states) need a running dashboard plus API.
  Per project rules the builder doesn't start dev servers, so `/implement` asks
  you to start them and then runs the curl checks.

## Build steps

- [x] **1. App skeleton and image hygiene**
  - Add `frontend/package.json` (scripts `dev`, `build`, `preview`; `nuxt` pinned
    to a 3.x release that installs on Node 20) and `package-lock.json` from
    `npm install`. Also add `nuxt.config.ts`, `app.vue`, `tsconfig.json`,
    `frontend/.gitignore` (`node_modules`, `.nuxt`, `.output`, `.env`), and
    `frontend/.env.example`.
  - `nuxt.config.ts` `runtimeConfig` has private `scoutApiBase` and `scoutApiKey`
    (set via `NUXT_SCOUT_API_BASE` / `NUXT_SCOUT_API_KEY`) and no `public` keys.
  - Add a root `.dockerignore` excluding `frontend/`, `blueprint/`, `.agents/`,
    `.claude/`, `.git/`, `tests/`, `**/__pycache__/`, `.env`, `*.md`.
  - Done when: `npm ci && npm run build` in `frontend/` succeeds, and
    `docker build -t scout-api:check .` succeeds and its image has no
    `/app/frontend`, `/app/tests`, or `/app/.env`, while
    `/app/app/main.py`, `/app/alembic/`, `/app/seed_data/`, `/app/scripts/`,
    and `/app/entrypoint.sh` are present.

- [x] **2. Server proxy routes**
  - `frontend/server/utils/scoutApi.ts`: one `$fetch` wrapper that adds
    `X-API-Key` from runtime config and maps upstream failures (contract below).
  - `server/api/candidates/index.get.ts`, `[id].get.ts`, `counts.get.ts`.
  - Done when: `npm run build` passes, and against a running API with data,
    curl shows each row of the server-route contract table. That includes: an
    unknown and a malformed id return 404; with a wrong `NUXT_SCOUT_API_KEY` the
    routes return 502 with the generic message; and `X-API-Key` and the key value
    appear in no response body or header (`curl -i`).

- [x] **3. Pages**
  - `pages/index.vue` (overview), `pages/candidates/index.vue` (list),
    `pages/candidates/[id].vue` (detail), and a small shared layout with nav
    links Overview / Candidates.
  - Done when: `npm run build` passes, and in a browser against a running API:
    - the overview shows the total and per-status counts, each linking to the
      filtered list
    - the list filters by status and property type, the filters survive a reload
      (URL query), and next/previous paging works
    - detail shows the candidate, listing, and analysis, and shows "No analysis
      yet" when `analysis` is null
    - with zero candidates, the overview and list show their empty messages
    - an unknown id shows "Candidate not found"
    - with the API stopped, every page shows its error message instead of crashing

- [x] **4. Docs**
  - `AGENTS.md` Commands: `Frontend install`, `Frontend dev`, `Frontend build`, and
    the two env vars.
  - `coding-standards.md`: a short Frontend section covering layout, the
    server-proxy-only rule, no `v-html`, and safe links.
  - Done when: the documented `Frontend build` command passes from a clean
    install (`rm -rf node_modules .nuxt .output && npm ci && npm run build`).

## Files / areas

- `frontend/` (new): `package.json`, `package-lock.json`, `nuxt.config.ts`,
  `tsconfig.json`, `app.vue`, `layouts/default.vue`, `pages/index.vue`,
  `pages/candidates/index.vue`, `pages/candidates/[id].vue`,
  `server/utils/scoutApi.ts`, `server/api/candidates/index.get.ts`,
  `server/api/candidates/[id].get.ts`, `server/api/candidates/counts.get.ts`,
  `.gitignore`, `.env.example`
- `.dockerignore` (new, repo root)
- `AGENTS.md` (Commands), `blueprint/context/coding-standards.md` (Frontend)
- Untouched: `app/`, `alembic/`, `tests/`, `Dockerfile`, `docker-compose.yml`, `.github/`

## Data / contracts

### Environment (server-side only)

| Variable | Example | Use |
|---|---|---|
| `NUXT_SCOUT_API_BASE` | `http://localhost:8000` | Scout API base URL, no trailing slash |
| `NUXT_SCOUT_API_KEY` | (the API's `API_KEY`) | Sent as `X-API-Key` by server routes only |

Neither value may appear in `runtimeConfig.public`, client bundles, responses, or logs.

### Server-route contract (browser -> Nuxt)

| Route | Upstream call | Success | Errors |
|---|---|---|---|
| `GET /api/candidates?status&property_type&limit&offset` | `GET /candidates` with **only** those four params; `limit` defaults to 50 | 200, the upstream array unchanged (`CandidateOut[]`) | upstream 422 -> 400 `{ message: "Invalid filter or paging value" }` |
| `GET /api/candidates/:id` | `GET /candidates/{id}` only when `id` matches the canonical UUID pattern; otherwise no upstream call | 200, upstream `CandidateOut` unchanged | non-UUID or upstream 404 -> 404 `{ message: "Candidate not found" }` |
| `GET /api/candidates/counts` | pages `GET /candidates?limit=1000&offset=n` until a page returns fewer than 1000 rows | 200 `{ total: number, byStatus: Record<string, number> }`, statuses sorted by count descending | as below |

For every route: an upstream 401, any 5xx, a network failure, or a timeout
returns **502 `{ message: "Scout API unavailable" }`**. The server log records
the route and upstream status, never the key. Unknown query params are dropped,
not forwarded.

The routes have no auth of their own. That's acceptable only because this
feature runs locally (see Out of scope).

### Rendering rules

- Render all API text (notes, address, analysis summary, names, statuses)
  through normal `{{ }}` interpolation. **No `v-html` anywhere.**
- `analysis` is shown as `<pre>{{ JSON.stringify(analysis, null, 2) }}</pre>`.
- The listing `url` is a link only when it starts with `http://` or `https://`
  (`target="_blank" rel="noopener noreferrer"`); otherwise it's plain text.
- Timestamps are naive UTC from the API. Display them as `YYYY-MM-DD HH:MM UTC`
  without local-timezone conversion.

### Page behaviour

| Page | Content | Loading | Empty | Error |
|---|---|---|---|---|
| `/` | total; table of status -> count, each linking to `/candidates?status=<status>` | "Loading..." | "No candidates yet" | "Couldn't load candidates" + retry |
| `/candidates` | filters (status select from counts plus "All"; property type text input with a label), a table (created, status, property type, address/postcode, scout, analysed yes/no) linking to detail, prev/next with 50 per page | "Loading..." | "No candidates match these filters" | same as above |
| `/candidates/[id]` | candidate fields, listing (address, postcode, url, source, status), analysis summary / analyst / analysed-at / JSON | "Loading..." | "No analysis yet" for a null analysis | 404 -> "Candidate not found" + link back; other -> error + retry |

- Filters are inputs with visible `<label>`s and are applied via the URL query,
  so reload and back keep them. Error messages use `role="alert"`.
- Tables have `<th scope="col">` headers.

## Testing

The project's `Test` command is pytest-only and doesn't cover `frontend/`, and
this feature doesn't change the Python API. Frontend verification:

- `npm run build` per step. Note: `nuxt build` does **not** type-check; that would
  need `vue-tsc`, which isn't installed, so build success proves only bundling.
- Runtime checks, once you've started the API and dashboard: curl for every
  server-route contract row, and the browser page-state checks from step 3
- The `docker build` image-content check for `.dockerignore`
- The Python `Test` command still passes, to show the API is unchanged

These runtime checks are not unit tests.

## Notes for the AI

- Nuxt routes `server/api/candidates/counts.get.ts` before `[id].get.ts`
  (static beats dynamic), but confirm it with a curl.
- Use `$fetch` from server routes with `baseURL` and `headers` from
  `useRuntimeConfig(event)`, and a timeout (about 10s). Wrap upstream errors with
  `createError({ statusCode, statusMessage, data: { message } })`.
- UUID check: `/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i`.
- Pages fetch with `useFetch('/api/...')` and use its `pending` / `error` / `data`
  for the states. The list page derives its query from `useRoute().query` and
  updates it with `navigateTo({ query })`.
- Keep styling to plain scoped CSS in the components. Don't add a UI library or extra deps.
- When `nuxi`/Nuxt prompts for telemetry, disable it (`NUXT_TELEMETRY_DISABLED=1`).
- Run all npm commands inside `frontend/`, never in the repo root.

## Open questions

Choices I made that you can override. None blocks the build:

- **Not deployable yet.** Hosting and access protection are open in the project
  plan, so this build is local-only. The server routes are unauthenticated, so a
  public deploy would expose every candidate. A follow-up feature should cover
  "host dashboard + protect it". Add it to the build plan when you decide the host.
- **No UI library and no frontend test runner.** Plain CSS and build-plus-runtime
  checks only. Say if you want, say, Tailwind or Vitest for the server-route
  logic; each is a separate decision.
- **Counts by paging through `GET /candidates`** (1000 per page) rather than a new
  API endpoint. That's fine at the current low volume; revisit if candidates grow
  into the tens of thousands.
- **The uncommitted plan and overview edits** from the last `/overview` will go
  into this feature's branch and commit unless you commit them first.


<!-- blueprint:completion {"schemaVersion":2,"specBytes":11070,"specSha256":"c30d99b338159f8084277901a4e4b0232f5d57aae076f3443f1186184d463ff0","branch":"refs/heads/feature/candidates-dashboard","head":"a6e3f7ea75bdee06f73981ca9461e2a266283a8f","baseRef":"refs/heads/main","baseCommit":"4e2e9d6be27232b9fb3eeeb6feb1029693a7bfd6","sourceTree":"cfda08162571f5bb66ca210e59f55471983ee37d","landing":"local-merge","absentOptional":[]} -->

## Independent review

**Status:** passed
**Target commit:** a6e3f7ea75bdee06f73981ca9461e2a266283a8f
**Base commit:** 4e2e9d6be27232b9fb3eeeb6feb1029693a7bfd6
**Base ref:** main
**Spec hash:** c30d99b338159f8084277901a4e4b0232f5d57aae076f3443f1186184d463ff0
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-03T19:04:44Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-03T19:06:30Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `4e2e9d6be27232b9fb3eeeb6feb1029693a7bfd6..a6e3f7ea75bdee06f73981ca9461e2a266283a8f` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD`, `git merge-base main HEAD`, `shasum -a 256 blueprint/context/current-feature.md`, `git status --porcelain --untracked-files=all`: pass (freshness matched the request; only review.md differed)
- `NUXT_TELEMETRY_DISABLED=1 npm run build` (in `frontend/`): pass
- `grep -rl "scoutApiKey|X-API-Key" frontend/.output/public`: pass (no matches in the client bundle)
- `grep -rn "v-html" frontend/pages frontend/layouts frontend/app.vue`: pass (no matches)
- Test command (`docker compose run ... pytest`): unavailable (the reviewer may not start containers)

### Evidence

- Reviewed the full 4e2e9d6..a6e3f7e delta: .dockerignore, frontend/ sources (package.json, nuxt.config.ts, server/utils/scoutApi.ts, the 3 server routes, utils/candidate.ts, layout, the 3 pages), AGENTS.md, coding-standards.md, project-overview.md, and project-plan.md. package-lock.json is generated, so it was not read line by line.
- Checked the server routes against the spec contract and app/routers/candidates.py (limit cap 1000, UUID path param, 401 on a wrong key). All four params are allow-listed, non-UUID ids return 404 without an upstream call, and 404/422 are mapped while everything else returns a generic 502. Logs contain the path and status only.
- The runtime config has no `public` keys. Rendering uses interpolation only, and the URL becomes a link only for http(s) with noopener noreferrer.
- Confirmed the Nitro `localFetch` behaviour behind F-02 in frontend/node_modules/nitropack/dist/runtime/internal/app.mjs:101-115.

### Findings

- F-02 [P2] open: an empty NUXT_SCOUT_API_BASE makes the proxy call the dashboard itself (frontend/server/utils/scoutApi.ts:27)
- F-01 [P3] open (carried forward and not re-examined; blueprint/build-plan.md is not in this delta)

### Remaining risk

- The Python Test command was not run (it needs Docker containers), so this review does not show the API is unchanged. The delta does not touch app/, alembic/, or tests/.
- The `docker build` image-content check for .dockerignore was not run.
- Runtime curl checks of the server-route contract and the browser page-state checks were not run (no servers started). F-02 was found by reading the code and has not been reproduced.
- `nuxt build` does not type-check (vue-tsc is not installed), and there is no frontend test runner (out of scope per the spec).
- No dependency vulnerability scan was run (it would need network access).
- Counts loads by paging through every candidate on each overview and list page load. The spec accepts this at current volume; revisit as volume grows.

## Try it now

Run or do:

With the API and `npm run dev` running, open http://localhost:3000/ and click the **approved** status link.

Expected:

The overview shows "58 candidates in total." with rows for new (57) and approved (1). The click opens `/candidates?status=approved` with one row, and the Status filter shows "approved".

This proves:

The counts route and overview page work end to end, and status links open the list already filtered through the URL.
