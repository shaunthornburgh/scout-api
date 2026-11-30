# Scout API - Project Overview

<!-- blueprint:source-hash 38c07a227201f592caf5935cb0a6a1bade9228de71acb6facd95e7f802b1b356 -->

> FastAPI + PostgreSQL shared-state backend for AI property scout agents sweeping UK portals, auctions, and receiver lists.

## Problem

Multiple AI scout agents (Grok) sweep UK property sources for deals. Without shared
state they re-report the same listings, lose track of which were sent or killed,
and each carry their own copy of sources and target outcodes. Scout API is their
single shared memory.

## Users

- **AI scout agents** - primary API clients: check a URL before reporting, upsert seen listings, read sources and outcodes.
- **Owner (single operator)** - reviews scout output and maintains sources and outcodes.

## Usage model

- Single operator plus their scout agents; internal, low volume.
- Internet-facing API protected by one shared API key (`X-API-Key`).
- Non-requirements: multi-tenancy, per-user accounts, a human-facing UI.

## Features

Shipped (1-8), next (9):

1. **Health check** - `GET /health`, unauthenticated.
2. **API-key auth** - `X-API-Key` required on every data route (401 otherwise).
3. **Outcodes API** - list (`?active`), create (409 on duplicate outcode), get, patch.
4. **Sources API** - list (`?active&type&category`, ordered by priority then name), create, get, patch.
5. **Seen listings API** (headline) - check by URL, upsert by URL, list with filters and paging, patch.
6. **Source seeding** - idempotent load of portals, auctions, receivers from `seed_data/*.csv`.
7. **Local Docker stack** - Compose with Postgres 16; entrypoint waits for DB, migrates, seeds, serves.
8. **AWS deploy** - push to `main` deploys to ECS Express Mode via GitHub Actions.
9. **Test suite** - pytest with tests for URL upsert/dedupe, API-key auth, and filters. _(next)_

### Routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service status (no auth) |
| GET / POST | `/outcodes` | List / create |
| GET / PATCH | `/outcodes/{outcode_id}` | Get / partial update |
| GET / POST | `/sources` | List / create |
| GET / PATCH | `/sources/{source_id}` | Get / partial update |
| GET | `/seen/check?url=` | Existing record for URL, or `null` |
| POST | `/seen` | Upsert by URL; bumps `last_seen` |
| GET | `/seen` | List, `?status&postcode&source_name` (ilike), `limit` (default 100, max 1000), `offset`; newest `last_seen` first |
| PATCH | `/seen/{seen_id}` | Partial update; sets `last_seen` to now unless supplied |

No delete endpoints; deactivate (`active`) or re-status instead.

## Data model

All timestamps are naive UTC (`datetime.utcnow`). Every table has `id` (int PK),
`created_at`, `updated_at`.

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
- composite index `ix_seen_url_status` (`url`, `status`)

> Locked: URL uniqueness on `seen_listings` is the contract scouts depend on for dedupe.

## Tech stack

- **Python 3.12 / FastAPI 0.115 / Uvicorn** - async JSON API with auto docs at `/docs`
- **SQLAlchemy 2.0 async (asyncpg)** - typed `Mapped[]` models
- **Alembic** - migrations, run at container start via a sync psycopg engine
- **Pydantic 2 / pydantic-settings** - request/response schemas; config from env or `.env`
- **PostgreSQL 16** - Docker locally, managed Postgres in AWS
- **Docker** - `python:3.12-slim` image

## Monetization

Not applicable; internal tooling.

## UI/UX

No UI. Interface is the JSON API and FastAPI's `/docs`.

## Deployment

- **Host:** AWS ECS Express Mode, `us-west-2`; image in ECR repo `scout-api`.
- **Pipeline:** `.github/workflows/deploy.yml` builds and deploys on push to `main` (GitHub OIDC role). No PR checks.
- **Start:** `entrypoint.sh` - wait for Postgres, `alembic upgrade head`, seed sources (non-fatal), `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- **Env vars:** `DATABASE_URL`, `API_KEY`, `ENV`, `DB_HOST`, `DB_USER`, `DB_NAME`.
- **Health check:** `GET /health`.

## Open questions

> - `AWS.md` documents App Runner + RDS (`eu-west-2`) and is stale; ECS Express is current.
> - Production database host is not recorded in the repo.
