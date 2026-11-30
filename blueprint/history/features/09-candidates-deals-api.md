# Feature: Candidates / deals API

**From build-plan:** feature 9
**Build attempt:** 1
**Branch:** feature/candidates-deals-api
**Status:** verified

## Goal

Let a scout promote a seen listing to a candidate deal, and let analyst agents
find candidates by status and property type, write an analysis, and move the
status on. Work then flows scouts -> analysts -> marketplace through the API
with no manual handoff.

## In scope

- `candidates` table and Alembic migration `002_candidates`
- `POST /candidates` - create from an existing seen listing
- `GET /candidates` - list, filter by `status` and `property_type`, paged
- `GET /candidates/{candidate_id}` - get one, with its seen listing embedded
- `PUT /candidates/{candidate_id}/analysis` - write (replace) the analysis
- `PATCH /candidates/{candidate_id}` - partial update of status, property type, notes
- API-key auth on every route, the same as the other routers

## Out of scope

- Any marketplace integration, webhook, or push notification
- Enforcing status transitions or a fixed status list (status is free text)
- Delete endpoints (consistent with the rest of the API)
- Automated tests (feature 10 adds pytest and covers these endpoints)
- Changes to existing outcodes, sources, or seen endpoints

## Build loop

- Step review: `feature` - build all steps, then review the whole feature once.
- Checkpoint commits: disabled. `/complete` creates the single feature commit.
- No test command is declared, so each step is verified by running the API
  (`docker compose up --build`) and calling it with curl or `/docs`.

## Build steps

- [x] **1. Model, schemas, migration**
  - Add `Candidate` to `app/models.py` and a `candidates` relationship on
    `SeenListing` (`back_populates`).
  - Add `CandidateCreate`, `CandidateUpdate`, `AnalysisWrite`, and `CandidateOut`
    to `app/schemas.py` (see Data / contracts).
  - Add `alembic/versions/002_candidates.py` (`down_revision = "001_initial"`)
    creating the table, indexes, FK, and unique constraint; `downgrade` drops it.
  - Done when: `alembic upgrade head` succeeds on the local DB, the `candidates`
    table exists with the columns and constraints below (`\d candidates` in
    psql), and `alembic downgrade -1` then `upgrade head` round-trips cleanly.

- [x] **2. Create, get, list**
  - Add `app/routers/candidates.py` with `POST ""`, `GET ""`, and
    `GET "/{candidate_id}"`; register it in `app/main.py`.
  - Done when: with a valid key, creating a candidate for an existing seen listing
    returns 200 with a UUID `id`, `status: "new"`, and the embedded `listing`. A
    second create for the same listing returns 409. An unknown
    `seen_listing_id` returns 404. Get by id returns the record; an unknown or
    malformed UUID returns 404 or 422. `GET /candidates?status=new&property_type=commercial`
    filters correctly. A missing or wrong key returns 401.

- [x] **3. Write analysis, patch status**
  - Add `PUT "/{candidate_id}/analysis"` and `PATCH "/{candidate_id}"`.
  - Done when: PUT analysis stores `analysis`, `analysis_summary`, and
    `analyst_name`, sets `analysed_at` to now, and leaves `status` unchanged.
    A second PUT replaces the earlier values. PATCH `{"status": "approved"}`
    changes only status and bumps `updated_at`. Both return 404 for an unknown id.
    Shown end to end with curl: create, then list `status=new`, then write
    analysis, then patch to `approved`, then list `status=approved`.

- [x] **4. Repair independent-review findings (review of `ff60bde`)**
  - F-01: candidate schemas reject what the table would reject. `CandidateUpdate`
    refuses an explicit null `status`, and string fields get `max_length` to match
    their columns (50 for `status` / `property_type`, 100 for `scout_name` /
    `analyst_name`).
  - F-02: `GET /candidates` takes `limit` with `ge=1, le=1000` and `offset` with `ge=0`.
  - F-03: the new code uses `X | None` instead of `Optional[...]`, and the schemas
    follow `CandidateBase` / `CandidateCreate(Base)` / `CandidateOut(Base)`.
  - Done when: every input that used to return 500 now returns 422, and every
    step 1-3 flow behaves the same as before.

## Files / areas

- `app/models.py` - new `Candidate`, relationship on `SeenListing`
- `app/schemas.py` - candidate schemas
- `app/routers/candidates.py` - new router
- `app/main.py` - `include_router(candidates.router)`
- `alembic/versions/002_candidates.py` - new migration

## Data / contracts

### Table `candidates`

| Column | Type | Rules |
|---|---|---|
| `id` | UUID | PK, generated in Python with `uuid.uuid4` (`sa.Uuid`) |
| `seen_listing_id` | int | FK `seen_listings.id`, NOT NULL, **unique** |
| `property_type` | str(50) | nullable, indexed, free text (e.g. residential, commercial, land, mixed) |
| `status` | str(50) | NOT NULL, default `new` (server default too), indexed, free text |
| `scout_name` | str(100) | nullable |
| `notes` | text | nullable |
| `analysis` | JSONB | nullable; any JSON object |
| `analysis_summary` | text | nullable |
| `analyst_name` | str(100) | nullable |
| `analysed_at` | datetime | nullable; naive UTC |
| `created_at`, `updated_at` | datetime | naive UTC, `datetime.utcnow`, same as other tables |

### Schemas

- `CandidateCreate`: `seen_listing_id: int` (required), `property_type`,
  `scout_name`, `notes` (optional), `status: str = "new"`.
- `CandidateUpdate`: optional `status`, `property_type`, `notes`.
- `AnalysisWrite`: `analysis: dict[str, Any]` (required), `analysis_summary`,
  `analyst_name` (optional).
- `CandidateOut`: every column, plus `listing: SeenOut` (embedded seen listing),
  with `from_attributes=True`. `id` serializes as a UUID string.

### Routes (all require `X-API-Key`)

| Method | Path | Success | Errors |
|---|---|---|---|
| POST | `/candidates` | 200 `CandidateOut` | 404 `"Seen listing not found"`, 409 `"Candidate already exists for this listing"` |
| GET | `/candidates` | 200 `list[CandidateOut]` | - |
| GET | `/candidates/{candidate_id}` | 200 `CandidateOut` | 404 `"Not found"`, 422 bad UUID |
| PUT | `/candidates/{candidate_id}/analysis` | 200 `CandidateOut` | 404 |
| PATCH | `/candidates/{candidate_id}` | 200 `CandidateOut` | 404 |

- List query params: `status`, `property_type` (exact match), `limit`
  (default 100, `le=1000`), `offset` (default 0). Order: `created_at` ascending,
  so analysts work oldest first.
- Duplicate create: check first and return 409. Also catch `IntegrityError` on
  commit (roll back, return 409) so two scouts racing on the same listing can't
  produce a 500.
- Success codes are 200, matching the existing create routes.

## Testing

No test command is declared (testing is opt-in; feature 10 adds pytest). Verify
each step's done-when by running the stack and calling the API with curl or
`/docs`, and record the observed responses. Feature 10 must cover candidate
create/duplicate/404, filters, analysis write, and patch.

## Verification evidence

Run 2026-11-29 against a throwaway `postgres:16-alpine` container plus the
project image, with an in-process `httpx.ASGITransport` client (no server started):

- `alembic upgrade head` ran 001 then 002; `\d candidates` shows every column,
  the `'new'` default, the unique `seen_listing_id`, the FK, and both indexes.
- `alembic downgrade -1 && alembic upgrade head` round-tripped; `002_candidates (head)`.
- Create 200 (UUID id, `status: new`, embedded listing); duplicate 409; unknown
  listing 404; get 200; unknown id 404; malformed UUID 422; list oldest first;
  `status=new&property_type=commercial` filter correct.
- Analysis PUT stored all three fields, set `analysed_at`, left status `new`;
  a second PUT replaced them; unknown id 404.
- PATCH `approved` changed only status, bumped `updated_at`, kept analysis;
  unknown id 404; `status=approved` then `status=new` lists correct.
- Wrong key 401. **Missing key is 422, not 401.** That is existing
  `verify_api_key` behavior (`Header(...)`), shared by every router, so it was
  not changed here.
- Step 4 rerun (2026-11-30, fresh image and DB): every step 1-3 result above
  is unchanged. These now return 422: PATCH `status: null`, `property_type` of
  51 characters, `scout_name` of 101, PATCH `status` of 51, `analyst_name` of 101,
  `limit=-1`, `limit=0`, `offset=-1`. A PATCH without `status` still works.
- Not exercised: the `IntegrityError` race path (needs concurrent inserts;
  feature 10 can cover it).

## Notes for the AI

- Follow `app/routers/sources.py` / `seen.py` conventions: router-level
  `dependencies=[Depends(verify_api_key)]`, `response_model` on every route,
  PATCH via `model_dump(exclude_unset=True)`.
- Async SQLAlchemy can't lazy-load `listing` during serialization. Load it with
  `selectinload(Candidate.listing)` on reads, and after a commit re-select the row
  with `selectinload` (or `await db.refresh(obj, attribute_names=["listing"])`)
  before returning.
- Use `sqlalchemy.dialects.postgresql.JSONB` for `analysis`, `sa.Uuid` for `id`.
- Set `updated_at` explicitly in the analysis and patch handlers, as `seen.py` does.
- Don't add `Query`/`Depends` imports you don't use.

## Open questions

Choices made for your review (none blocks the build):

- **One candidate per seen listing** (unique FK, 409 on a duplicate). Say if a
  listing should be able to become a candidate more than once.
- **Writing an analysis doesn't change status.** The analyst sets status with a
  separate PATCH. Say if PUT analysis should also set something like `analysed`.
- **List order is oldest first** (`created_at` ascending).


<!-- blueprint:completion {"schemaVersion":2,"specBytes":9565,"specSha256":"787ddc358308492f0885d5187a7fa7fc8e94f361f3e8d95ff195fdddc5d9c4de","branch":"refs/heads/feature/candidates-deals-api","head":"81028572d03c8262b15e7b9a48593b3874b4d28a","baseRef":"refs/heads/main","baseCommit":"7b2fc4ee4de3ccff55bd5ab758f75fc4aa50366f","sourceTree":"e0156067f07f87e8d8f238ce5166655d551675e6","landing":"local-merge","absentOptional":[]} -->

## Independent review

**Status:** passed
**Target commit:** 81028572d03c8262b15e7b9a48593b3874b4d28a
**Base commit:** 7b2fc4ee4de3ccff55bd5ab758f75fc4aa50366f
**Base ref:** main
**Spec hash:** 787ddc358308492f0885d5187a7fa7fc8e94f361f3e8d95ff195fdddc5d9c4de
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** runtime default (exact model not known until reviewer starts)
**Requested execution:** automatic
**Requested at:** 2026-11-30T15:03:18Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh session
**Actual execution:** manual
**Reviewed at:** 2026-11-30T15:40:09Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required


## Commands

- `git merge-base main HEAD`: pass (matches Base commit)
- `shasum -a 256 blueprint/context/current-feature.md`: pass (matches Spec hash)
- `python3 -m py_compile` on the changed app and migration files: pass
- `python3 -c "import app.main"`: unavailable (host has no project dependencies installed)
- test command: unavailable (none declared; testing is opt-in, feature 10 adds pytest)
- lint command: unavailable (none configured)

## Evidence

- Reviewed the full `7b2fc4e..8102857` delta: `alembic/versions/002_candidates.py`, `app/models.py`, `app/schemas.py`, `app/routers/candidates.py`, `app/main.py`, plus spec, overview, and plan doc changes.
- Router follows project conventions: router-level `verify_api_key`, `response_model` on every route, PATCH via `exclude_unset`, explicit `updated_at`.
- Schema limits match column lengths; explicit null `status` on PATCH rejected; list `limit`/`offset` bounded; `expire_on_commit=False` makes the post-commit `_load` re-select safe.
- Migration matches the model (columns, server default, unique FK, both indexes) and downgrade reverses it.

## Findings

- None

## Remaining risk

- No test command declared; candidate endpoints have no automated coverage until feature 10.
- Reviewer did not run the API or database; runtime behavior relies on the builder's recorded verification evidence.
- `IntegrityError` race path on duplicate create was not exercised.
- App import check unavailable on host (dependencies not installed); lint unavailable (none configured).

## Try it now

Run or do (start the stack yourself, then use your `API_KEY` from `.env`):

```bash
docker compose up --build
K="X-API-Key: <your API_KEY>"
LID=$(curl -s -H "$K" -H "Content-Type: application/json" -X POST localhost:8000/seen -d "{\"url\":\"https://example.test/try-it\"}" | python3 -c "import sys,json;print(json.load(sys.stdin)[\"id\"])")
CID=$(curl -s -H "$K" -H "Content-Type: application/json" -X POST localhost:8000/candidates -d "{\"seen_listing_id\":$LID,\"property_type\":\"commercial\"}" | python3 -c "import sys,json;print(json.load(sys.stdin)[\"id\"])")
curl -s -H "$K" -H "Content-Type: application/json" -X PUT localhost:8000/candidates/$CID/analysis -d "{\"analysis\":{\"score\":7},\"analyst_name\":\"me\"}"
curl -s -H "$K" -H "Content-Type: application/json" -X PATCH localhost:8000/candidates/$CID -d "{\"status\":\"approved\"}"
curl -s -H "$K" "localhost:8000/candidates?status=approved"
```

Expected:

- Creating the candidate returns a UUID `id`, `"status":"new"`, and the embedded `listing` with `url` `https://example.test/try-it`.
- The PUT returns `"analysis":{"score":7}`, `"analyst_name":"me"`, a non-null `analysed_at`, and status still `new`.
- The PATCH returns `"status":"approved"`, and the final list contains that candidate.
- Running the POST /candidates line again for the same listing returns 409 `Candidate already exists for this listing`.

This proves: a seen listing can be promoted to a candidate, analysed, approved, and found by status through the live API.
