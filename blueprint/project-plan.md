# Project Plan

> Seeded by `/adopt` from the existing codebase plus a short interview. Edit
> freely; when it reads right, run `/overview`.

## 1. Problem - What problem are we solving?

Several AI scout agents (Grok) sweep UK property sources (portals, auctions,
insolvency/receiver property lists) looking for deals. Without shared state they
re-report the same listings, lose track of which listings were already sent or
killed, and each carry their own copy of the source list and target outcodes.

Scout API is the single shared memory for those scouts: which listings have been
seen (deduplicated by URL), what happened to them, which sources to sweep, and
which outcodes are in scope.

## 2. Users - Who is this for?

- **AI scout agents** - the primary API clients. They check URLs before
  reporting, upsert seen listings, and read the source and outcode lists.
- **AI analyst agents** - pick up candidates, write an analysis, and set their status.
- **The owner (single operator)** - reviews what the scouts found and maintains
  sources and outcodes. Will also be the only user of the candidates dashboard.

> TODO (confirm): the "marketplace" that approved candidates flow to is a
> downstream consumer outside this API; it is not defined yet.

Internal use only; no public users.

## 3. Features - What does the MVP need?

Already shipped:

- Health check endpoint (`GET /health`)
- API-key auth on every data route (`X-API-Key` header)
- Outcodes: list (filter by active), create (409 on duplicate), get, patch
- Sources: list (filter by active, type, category; ordered by priority, name), create, get, patch
- Seen listings: check by URL, upsert by URL (bumps `last_seen`), list with filters and paging, patch
- Idempotent seeding of sources from three CSVs (portals, auctions, receivers)
- Docker Compose local stack and container entrypoint (wait for DB, migrate, seed, serve)
- Push-to-main deploy to AWS ECS Express Mode via GitHub Actions
- Candidates (deals): a scout promotes a seen listing to a candidate; analysts
  list candidates by status and property type, write an analysis, and patch the
  status, so work flows scouts -> analysts -> marketplace without manual handoff
- pytest suite run in the API container against a separate `scout_test` database

Next:

- Candidates dashboard: a read-only web frontend for the owner showing status
  counts, a filterable candidates list, and a candidate detail page with its
  analysis, backed by the existing `/candidates` API

## 4. Data - What are we storing?

PostgreSQL tables:

- **outcodes** - UK postcode outcode, region, minimum price per sq ft (`min_psf`), priority flag, notes, active
- **sources** - name, type (`portal | auction | receiver`), category, priority (1 is highest), URL or search string, region filter, notes, active
- **seen_listings** - unique URL, listing id, address, postcode, source (FK plus denormalized name), first/last seen, status (`seen | sent | killed | ...`), last price (free text), notes, scout name
- **candidates** - UUID id, required link to one seen listing, property
  type (free text, e.g. residential, commercial, land, mixed), status (free text,
  default `new`), scout name, notes, analysis (JSON) plus analysis summary,
  analyst name, analysed-at time

No deletes are exposed; records are deactivated or re-statused instead.

## 5. Tech - What stack are we using?

- Python 3.12, FastAPI 0.115, Uvicorn
- SQLAlchemy 2.0 async (asyncpg) with typed `Mapped[]` models
- Alembic migrations (run with a sync psycopg engine)
- Pydantic 2 schemas, pydantic-settings for config from env / `.env`
- PostgreSQL 16 (Docker locally, managed Postgres in AWS)
- Docker image built from `python:3.12-slim`
- pytest + pytest-asyncio (dev only, `requirements-dev.txt`)
- **Frontend (next):** Nuxt 3 app in `frontend/`. Its server routes proxy
  `/candidates` calls to the API with `X-API-Key` taken from server-side env.

> TODO (confirm): Node version, package manager, and UI/styling library for `frontend/`.

## 6. Monetize - How will this make money?

Not applicable; internal tooling for the owner's own property deal sourcing.

## 7. UI/UX - How should this look and feel?

The API has no UI of its own; scouts and analysts use the JSON API and
FastAPI's docs at `/docs`.

The candidates dashboard (next) is a **read-only** owner view:

- Overview: candidate counts per status
- Candidates list: filterable by status and property type
- Candidate detail: the candidate, its seen listing, and its analysis
  (summary, analyst, analysed-at, and the JSON analysis)

No create, edit, or status changes from the dashboard.

## 8. Deployment - Where and how will this ship?

- **Host:** AWS ECS Express Mode, region `us-west-2`, image in ECR repo `scout-api`.
- **Pipeline:** `.github/workflows/deploy.yml` builds and deploys on every push to
  `main` (GitHub OIDC role). There are no PR checks.
- **Start:** `entrypoint.sh` waits for Postgres, runs `alembic upgrade head`, seeds
  sources (non-fatal), then `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- **Env vars:** `DATABASE_URL`, `API_KEY`, `ENV`, `DB_HOST`, `DB_USER`, `DB_NAME`.
- **Health check:** `GET /health`.

- **Dashboard:** to be hosted for the owner. Needs the API base URL and
  `API_KEY` as server-side env only.

> TODO (confirm): where and how the dashboard is hosted.

> TODO (confirm): `AWS.md` still documents App Runner + RDS (eu-west-2) and is
> stale. ECS Express is current; the database host for production is not in the repo.

## 9. Usage model and constraints (optional)

- Single operator plus their AI scout agents; internal, low volume.
- Internet-facing API protected by one shared API key.
- The candidates dashboard is used only by the owner and is read-only.
- The shared `API_KEY` must never reach the browser; only the dashboard's
  server routes hold it.
- A hosted dashboard's proxy can read every candidate, so the hosted dashboard
  itself must be access-protected.

> TODO (confirm): the access-protection mechanism for the hosted dashboard
> (for example host-level auth or a single-user login).

- Explicit non-requirements: multi-tenancy, per-user accounts, dashboard write actions.
