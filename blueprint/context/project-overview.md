# Scout API - Project Overview

<!-- blueprint:source-hash 557f7aa402f219abfeb9eff89fa6fad5ed0c23595c8431bf1d42634077575c3f -->

> FastAPI + PostgreSQL shared-state backend for AI property scout and analyst agents sweeping UK portals, auctions, and receiver lists, plus a read-only candidates dashboard for the owner.

## Problem

Multiple AI scout agents (Grok) sweep UK property sources for deals. Without shared
state they re-report the same listings, lose track of which were sent or killed,
and each carry their own copy of sources and target outcodes. Scout API is their
single shared memory, and it hands promoted candidates on to analyst agents.

## Users

- **AI scout agents** - primary API clients: check a URL before reporting, upsert seen listings, read sources and outcodes, promote listings to candidates.
- **AI analyst agents** - pick up candidates, write an analysis, set status.
- **Owner (single operator)** - reviews scout output, maintains sources and outcodes, and is the only dashboard user.

## Usage model

- Single operator plus their agents; internal, low volume.
- Internet-facing API protected by one shared API key (`X-API-Key`).
- Dashboard: owner-only and read-only. `API_KEY` must never reach the browser;
  only the dashboard's server routes hold it.
- A hosted dashboard must itself be access-protected, because its proxy can read
  every candidate. Until that exists the dashboard runs locally only (see Open questions).
- Non-requirements: multi-tenancy, per-user accounts, dashboard write actions.

## Features

Shipped (1-12), next (13, then 14):

1. **Health check** - `GET /health`, unauthenticated.
2. **API-key auth** - `X-API-Key` on every data route: a wrong key returns 401, and a missing header currently fails validation with 422.
3. **Outcodes API** - list (`?active`), create (409 on duplicate outcode), get, patch.
4. **Sources API** - list (`?active&type&category`, ordered by priority then name), create, get, patch.
5. **Seen listings API** (headline) - check by URL, upsert by URL, list with filters and paging, patch.
6. **Source seeding** - idempotent load of portals, auctions, receivers from `seed_data/*.csv`.
7. **Local Docker stack** - Compose with Postgres 16; entrypoint waits for DB, migrates, seeds, serves.
8. **AWS deploy** - push to `main` deploys to ECS Express Mode via GitHub Actions.
9. **Candidates / deals API** - promote a seen listing to a UUID candidate, list by status/property type, write analysis, patch status; flows scouts -> analysts -> marketplace.
10. **Test suite** - pytest (60 tests) against a separate `scout_test` DB: auth, seen upsert/dedupe, filters, outcodes, sources, candidates.
11. **Candidates dashboard** - Nuxt 3 app in `frontend/`: status counts overview, filterable candidates list, detail page with analysis; read-only, via a server-side proxy to `/candidates`. Status counts are computed by paging `GET /candidates`; there is no counts endpoint.
12. **Restructure monorepo** - the FastAPI backend now lives in `backend/`, with its Dockerfile, entrypoint, Alembic, scripts, seed data, and tests. Compose and the deploy workflow build from `backend/`, and imports are unchanged (`from app...`). `frontend/` stays where it is.
13. **Upgrade dashboard to Nuxt 4** - move `frontend/` from Nuxt 3.21 to the current Nuxt 4 release and its `app/` directory layout, with no behaviour change to pages or server routes. _(next)_
14. **Dashboard styling** - add the `@nuxt/ui` v4 module and restyle the overview, list, and detail pages with Nuxt UI components (cards, tables, badges, buttons) so they look like a proper internal tool. Builds on feature 13: Nuxt UI v4 requires Nuxt 4.1 or later.

### API routes

All routes except `/health` require `X-API-Key`. There are no delete endpoints;
records are deactivated (`active`) or re-statused instead.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service status (no auth) |
| GET / POST | `/outcodes` | List / create |
| GET / PATCH | `/outcodes/{outcode_id}` | Get / partial update |
| GET / POST | `/sources` | List / create |
| GET / PATCH | `/sources/{source_id}` | Get / partial update |
| GET | `/seen/check?url=` | Existing record for URL, or `null` |
| POST | `/seen` | Upsert by URL; bumps `last_seen` |
| GET | `/seen` | List, `?status` (exact) `&postcode&source_name` (ilike), `limit` (default 100, max 1000), `offset`; newest `last_seen` first |
| PATCH | `/seen/{seen_id}` | Partial update; sets `last_seen` to now unless supplied |
| POST | `/candidates` | Create from `seen_listing_id`; 404 unknown listing, 409 if one exists |
| GET | `/candidates` | List, `?status&property_type` (exact), `limit` 1-1000 (default 100), `offset` >= 0; oldest `created_at` first |
| GET | `/candidates/{candidate_id}` | Get one (UUID); 404 unknown, 422 malformed |
| PUT | `/candidates/{candidate_id}/analysis` | Replace analysis fields, set `analysed_at`; status unchanged |
| PATCH | `/candidates/{candidate_id}` | Partial update of `status`, `property_type`, `notes`; `status` can't be null |

Every candidate response embeds its seen listing as `listing`.

### Dashboard server routes (`frontend/server/api`)

| Route | Upstream | Errors |
|---|---|---|
| `GET /api/candidates?status&property_type&limit&offset` | `GET /candidates` (only these params; `limit` defaults to 50) | 422 -> 400 |
| `GET /api/candidates/:id` | `GET /candidates/{id}`, called only for a canonical UUID | non-UUID or 404 -> 404 |
| `GET /api/candidates/counts` | pages `GET /candidates` 1000 at a time | - |

On every route, any other upstream failure (401, 5xx, network, timeout) returns
502 `Scout API unavailable`.

## Data model

All timestamps are naive UTC (`datetime.utcnow`). Every table has `created_at`
and `updated_at`; ids are int PKs except `candidates.id` (UUID).

### Outcode (`outcodes`)

- `outcode` (str 10, unique, indexed) - UK postcode outcode
- `region` (str 100, nullable)
- `min_psf` (int, nullable) - minimum price per sq ft
- `priority` (bool, default true)
- `notes` (text, nullable)
- `active` (bool, default true)

### Source (`sources`)

- `name` (str 200, indexed)
- `type` (str 50, indexed) - `portal | auction | receiver`
- `category` (str 100, nullable, indexed) - e.g. Aggregator, Commercial portal, IP property list
- `priority` (int, default 3, indexed) - 1 is highest
- `url_or_search` (text, nullable)
- `region_filter` (str 200, nullable)
- `notes` (text, nullable)
- `active` (bool, default true)
- has many `SeenListing`
- Seed natural key: (`name`, `type`)

### SeenListing (`seen_listings`)

- `url` (text, unique, indexed) - dedupe key; upserts match on it
- `listing_id` (str 200, nullable, indexed)
- `address` (text, nullable)
- `postcode` (str 20, nullable, indexed)
- `source_id` (FK `sources.id`, nullable) and `source_name` (str 200, denormalized)
- `first_seen`, `last_seen` (datetime)
- `status` (str 50, default `seen`, indexed) - `seen | sent | killed | ...`
- `last_price` (str 100, nullable) - free text
- `notes` (text, nullable)
- `scout_name` (str 100, nullable)
- has at most one `Candidate`
- composite index `ix_seen_url_status` (`url`, `status`)

### Candidate (`candidates`)

- `id` (UUID PK, generated in Python)
- `seen_listing_id` (int FK `seen_listings.id`, NOT NULL, **unique**) - one candidate per listing
- `property_type` (str 50, nullable, indexed, free text) - e.g. residential, commercial, land, mixed
- `status` (str 50, NOT NULL, default `new`, indexed, free text)
- `scout_name` (str 100, nullable), `notes` (text, nullable)
- `analysis` (JSONB object, nullable), `analysis_summary` (text, nullable)
- `analyst_name` (str 100, nullable), `analysed_at` (datetime, nullable)

> Locked: URL uniqueness on `seen_listings` and one candidate per listing are
> contracts the agents depend on. Feature 12 moved code only; the schema and
> migration history are unchanged.

## Tech stack

- **Python 3.12 / FastAPI 0.115 / Uvicorn** - async JSON API with auto docs at `/docs`
- **SQLAlchemy 2.0 async (asyncpg)** - typed `Mapped[]` models
- **Alembic** - migrations, run at container start via a sync psycopg engine
- **Pydantic 2 / pydantic-settings** - request/response schemas; config from env or `.env`
- **PostgreSQL 16** - Docker locally, managed Postgres in AWS
- **Docker** - `python:3.12-slim` image
- **pytest + pytest-asyncio** - dev only (`requirements-dev.txt`), in-process `httpx` client
- **Nuxt 3.21 (Nuxt 4 after feature 13)** - dashboard in `frontend/`. Its server routes proxy `/candidates` with `X-API-Key` from server-side env (`NUXT_SCOUT_API_BASE`, `NUXT_SCOUT_API_KEY`).

- **Nuxt UI v4 (feature 14)** - `@nuxt/ui` component library for the dashboard; requires Nuxt 4.1 or later.

Layout: backend in `backend/` (`app/`, `alembic/`, `scripts/`, `seed_data/`, `tests/`,
`Dockerfile`, `entrypoint.sh`), dashboard in `frontend/`, and `docker-compose.yml` at the root.
Host-run backend commands run inside `backend/` and read `backend/.env`.

> TODO: the project plan still lists Node version, package manager, and UI
> library as undecided. Feature 11 shipped with npm, Node `^20.19.0 || >=22.12.0`
> (see `AGENTS.md`), and plain scoped CSS; the build plan now picks Nuxt 4 (feature 13) and Nuxt UI v4 (feature 14).

## Monetization

Not applicable; internal tooling.

## UI/UX

The API has no UI of its own; agents use the JSON API and `/docs`.

Candidates dashboard (read-only):

- `/` - overview: total and candidate counts per status, each linking to the filtered list
- `/candidates` - list filterable by status and property type, via the URL query, 50 per page
- `/candidates/[id]` - the candidate, its seen listing, and its analysis
  (summary, analyst, analysed-at, JSON analysis)

No create, edit, or status changes from the dashboard. Feature 14 restyles these
pages with Nuxt UI components; it does not add pages or actions.

## Deployment

- **API host:** AWS ECS Express Mode, `us-west-2`; image in ECR repo `scout-api`.
- **Pipeline:** `.github/workflows/deploy.yml` builds the image from `backend/` and deploys on every push to `main`, including frontend-only changes (GitHub OIDC role). No PR checks.
- **Start:** `entrypoint.sh` - wait for Postgres, `alembic upgrade head`, seed sources (non-fatal), `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- **Image contents:** the build context is `backend/`; `backend/.dockerignore` keeps `tests/`, caches, `.env`, and docs out. The container layout is `/app` = `backend/`.
- **API env vars:** `DATABASE_URL`, `API_KEY`, `ENV`, `DB_HOST`, `DB_USER`, `DB_NAME`.
- **Health check:** `GET /health`.
- **Dashboard:** local only today; to be hosted for the owner later. It needs the API base URL and `API_KEY` as server-side env only.

> The first deploy that builds from `backend/` runs on the next push of `main`;
> confirm that GitHub Actions run and `GET /health` on the service.

> TODO: dashboard host and deployment method.

## Open questions

> - Hosted dashboard access protection (host-level auth or a single-user login) is undecided; no build-plan item covers hosting yet.
> - The project plan doesn't mention features 12, 13, or 14 yet. It still lists the dashboard as "next" with an undecided Node version, package manager, and UI library, while the build plan has picked Nuxt 4 and Nuxt UI v4.
> - `AWS.md` documents App Runner + RDS (`eu-west-2`) and is stale; ECS Express is current.
> - Production database host is not recorded in the repo.
> - The marketplace that approved candidates flow to is undefined and outside this API.
