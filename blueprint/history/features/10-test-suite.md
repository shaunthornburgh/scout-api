# Feature: Test suite

**From build-plan:** feature 10
**Build attempt:** 1
**Branch:** feature/test-suite
**Status:** verified

## Goal

Add a pytest suite that runs against a real Postgres test database and covers
the behaviour scouts and analysts depend on: seen-listing upsert/dedupe by URL,
API-key auth, list filters, and the candidates endpoints. Declaring a `Test`
command in `AGENTS.md` makes tests a gate for later logic changes.

## In scope

- `requirements-dev.txt` (`-r requirements.txt` plus pinned `pytest` and `pytest-asyncio`)
- pytest config, `tests/conftest.py`, and test modules under `tests/`
- A dedicated test database that is created if missing and reset between tests
- Tests for: API-key auth, seen upsert/dedupe/check/list filters/patch, outcode
  and source list filters, candidates (all five routes, errors, validation, and
  concurrent duplicate create)
- `AGENTS.md` Commands gains `Test`; the Testing section in `coding-standards.md`
  records the real command and layout

## Out of scope

- Changing any app behaviour. Tests pin what the code does today. Bugs found go
  under Open questions or into a later `/fix`, not into this branch.
- CI and PR checks (`/ci` owns them), a `Verify` command, coverage tooling, linting
- Seed-script tests and deploy-pipeline tests
- Feature 11 (Candidates dashboard)

## Build loop

- Step review: `feature` - build all steps, then review the whole feature once.
- Checkpoint commits: disabled. `/complete` creates the single feature commit.
- Each step is checked by running the test command below. It must pass before
  the step's box is checked.

## Build steps

- [x] **1. Test harness**
  - Add `requirements-dev.txt`, `pytest.ini`, `tests/__init__.py`, and `tests/conftest.py`.
  - conftest derives the test DB URL by swapping the database name in
    `DATABASE_URL` for `scout_test`. It sets that URL in the environment before
    `app` is imported, creates the database if it is missing, runs
    `alembic upgrade head` once per session, and truncates all tables before
    each test.
  - **Guard:** stop the session with a clear error unless the target database
    name ends in `_test`, so the suite can never truncate dev or prod data.
  - Provide an `httpx.AsyncClient` fixture on `ASGITransport(app=app)`, and an
    authed-headers fixture using a fixed test `API_KEY`.
  - Add one smoke test: `GET /health` returns `{"status": "ok", "service": "scout-api"}`.
  - Done when: the test command runs 1 test and it passes, `\l` in psql shows
    `scout_test`, and the dev `scout` database's row counts are unchanged.
    Forcing the guard to see a non-`_test` name makes the session exit with the
    guard's error before touching any database.

- [x] **2. Auth and seen listings**
  - `tests/test_auth.py`: a wrong key returns 401 `Invalid API key` on a route
    from each router. A missing key returns 422 (current behaviour, see Open
    questions). `/health` needs no key.
  - `tests/test_seen.py`:
    - check on an unknown URL returns `null`
    - a first POST creates the listing with `first_seen == last_seen`
    - a second POST with the same URL updates the given fields, keeps `id` and
      `first_seen`, and bumps `last_seen`; there is still one row
    - check on a known URL returns that record
    - list filters: `status` exact, `postcode` and `source_name` partial
      case-insensitive, `limit`/`offset`, newest `last_seen` first, `limit=1001`
      returns 422
    - PATCH updates fields and bumps `last_seen` unless it was supplied;
      unknown id returns 404
  - Done when: the suite passes with these tests included.

- [x] **3. Outcodes and sources**
  - `tests/test_outcodes.py`: create, duplicate returns 409, `active` filter,
    ordered by outcode, get/PATCH, 404.
  - `tests/test_sources.py`: `active`/`type`/`category` filters, ordered by
    priority then name, get/PATCH, 404.
  - Done when: the suite passes.

- [x] **4. Candidates**
  - `tests/test_candidates.py`:
    - create returns a UUID `id`, `status` `new`, and the embedded `listing`
    - a duplicate create returns 409; an unknown `seen_listing_id` returns 404
    - two concurrent creates for the same listing (`asyncio.gather`) return
      exactly one 200 and one 409, and leave one row
    - get works; an unknown UUID returns 404 and a malformed one 422
    - list filters by `status` and `property_type`, oldest first, with `limit`/`offset`
    - PUT analysis stores the fields, sets `analysed_at`, leaves `status`
      unchanged, and a second PUT replaces the values
    - PATCH changes only the given fields and bumps `updated_at`
    - every unknown id returns 404
    - regressions for review F-01/F-02, each returning 422: `status: null`,
      over-length `property_type`/`status`/`scout_name`/`analyst_name`,
      `limit=0`, `offset=-1`
  - Done when: the full suite passes, and the concurrent-create test passes in
    5 consecutive runs of `pytest -k concurrent`.

- [x] **5. Wire up the command and standards**
  - Add `Test` to the Commands section of `AGENTS.md`, replacing the "Testing is
    opt-in" placeholder paragraph.
  - Update the Testing section in `blueprint/context/coding-standards.md`: the
    runner is configured, tests live in `tests/test_<area>.py`, they use the
    `scout_test` DB, and the gate now applies.
  - Done when: the exact documented `Test` command passes the whole suite.

## Files / areas

- `requirements-dev.txt` (new)
- `pytest.ini` (new)
- `tests/__init__.py`, `tests/conftest.py`, `tests/test_auth.py`,
  `tests/test_seen.py`, `tests/test_outcodes.py`, `tests/test_sources.py`,
  `tests/test_candidates.py` (new)
- `AGENTS.md` (Commands), `blueprint/context/coding-standards.md` (Testing)
- No changes under `app/`, `alembic/`, `scripts/`, the `Dockerfile`, or deploy files

## Data / contracts

- **Test command** (Docker, because the host Python is 3.9 and the project needs 3.12):

  ```bash
  docker compose run --rm -e PYTHONDONTWRITEBYTECODE=1 api sh -c "pip install -q -r requirements-dev.txt && pytest"
  ```

  This reuses the Compose `db` service and the source mount.
- **Test database:** `scout_test` on the same server as `DATABASE_URL`. It is
  created on demand and never dropped automatically. Tables are truncated
  before each test.
- **Test API key:** a fixed value set in conftest before `app.config.settings`
  is imported. Never read the real `.env` key.
- An empty suite must fail. pytest exits 5 when no tests are collected, so keep
  that default and don't add `--suppress-no-tests-collected` or similar.

## Testing

This feature is the test runner. Every step is verified by the test command
above, and the final step proves the documented command end to end. No app code
changes, so no behaviour evidence is needed beyond the suite.

## Verification evidence

All runs used the project image (`python:3.12-slim` + `requirements-dev.txt`)
against a throwaway `postgres:16-alpine` on a private Docker network, with the
repo mounted at `/app` and `PYTHONDONTWRITEBYTECODE=1`. The command inside the
container is the documented one: `pip install -q -r requirements-dev.txt && pytest`.

- Step 1: 3 passed (health check plus two guard cases). `pg_database` shows
  `scout` and `scout_test`, and the dev `scout` DB has 0 tables (untouched).
  The guard rejects `.../scout` and `.../scout_testing`.
- Steps 2-4: 59 passed, then 60 after adding the forced-race test.
  `-k concurrent` passed 5 consecutive runs.
- Race path: a one-off coverage run (`coverage` installed in the throwaway
  container only; it needs `--concurrency=greenlet,thread` because of
  SQLAlchemy's async layer) showed that the plain concurrent test only reaches
  the pre-check 409 path. `test_race_past_the_precheck_is_409` holds both
  requests at commit with an `asyncio.Barrier` and covers
  `app/routers/candidates.py` lines 43-46 (the `IntegrityError` branch) in 5 of 5 runs.
- Final gate (2026-12-03): **60 passed in 1.58s**; `scout,scout_test` present;
  dev `scout` DB still 0 tables; `git status app/` clean.
- **Documented command not proven on this machine (user-accepted):** first host
  port 5432 was held by another project's `ren-db`. Once that was freed, the
  local `scout-api_postgres_data` volume turned out to contain only a `howard`
  login role (no `scout`), so every test errored at connection. That is a local
  volume issue, not test code; the user chose to record the throwaway evidence.
- Side effects handled: test runs had rewritten the tracked `app/__pycache__/*.pyc`
  files, which were reset to `HEAD`. The documented command now passes
  `-e PYTHONDONTWRITEBYTECODE=1`. `pytest.ini` filters the app's
  `datetime.utcnow()` DeprecationWarning (163 lines of noise from app code).

## Notes for the AI

- `app.database.engine` is created at import time, so set `DATABASE_URL` and
  `API_KEY` in `os.environ` at the very top of `conftest.py`, before any `app`
  import.
- asyncpg connections are bound to an event loop. Run the session fixtures and
  tests on one session-scoped loop (pytest-asyncio `loop_scope="session"` /
  `asyncio_default_fixture_loop_scope`). Pin a pytest-asyncio version whose
  options you have confirmed by running the suite. If loop errors still appear,
  dispose the engine between tests rather than adding a new abstraction.
- Run Alembic from conftest via its command API (`alembic.command.upgrade` with
  `Config("alembic.ini")`). `alembic/env.py` already reads `settings.database_url`.
- To create the database, connect to the `postgres` maintenance DB with
  autocommit and run `CREATE DATABASE scout_test` only if `pg_database` lacks it.
- Truncate with one `TRUNCATE candidates, seen_listings, sources, outcodes RESTART IDENTITY CASCADE`.
- `datetime.utcnow` timestamps can tie within a test. Where ordering is
  asserted, set `last_seen` explicitly or compare ids, not wall-clock gaps.
- Keep tests behavioural, through HTTP. Don't import router internals.

## Open questions

Not blocking; the tests pin current behaviour either way:

- **Missing `X-API-Key` returns 422, not 401.** The test asserts 422 today. Say
  if you want it to be 401. That's a small `/fix` to `verify_api_key`, and this
  test would change with it.
- **Item 11 (Candidates dashboard)** brings a Nuxt 3 frontend, but the project
  plan says "No UI" and lists no frontend stack. Update `project-plan.md` and
  re-run `/overview` before `/feature 11`. This doesn't affect feature 10.


<!-- blueprint:completion {"schemaVersion":2,"specBytes":10452,"specSha256":"1da3cc2f2356a87ec333d2c56271c29462de74d27360316e142d0cd26ef678ef","branch":"refs/heads/feature/test-suite","head":"a210b0cacb0bbca74f6ac1b2785068e3107cf7af","baseRef":"refs/heads/main","baseCommit":"3ab0ee97669e31504761bf327ad5fddbedef0e76","sourceTree":"b7b98f59cefbc54a04f220ee8641960fad45882a","landing":"local-merge","absentOptional":[]} -->

## Independent review

**Status:** passed
**Target commit:** a210b0cacb0bbca74f6ac1b2785068e3107cf7af
**Base commit:** 3ab0ee97669e31504761bf327ad5fddbedef0e76
**Base ref:** main
**Spec hash:** 1da3cc2f2356a87ec333d2c56271c29462de74d27360316e142d0cd26ef678ef
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** runtime default (exact model not known until reviewer starts)
**Requested execution:** automatic
**Requested at:** 2026-12-03T14:42:22Z
**Workflow:** regular
**Check required:** no

**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh session
**Actual execution:** manual
**Reviewed at:** 2026-12-03T14:45:05Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

## Commands

- `git merge-base main HEAD` (= recorded base commit): pass
- `shasum -a 256 blueprint/context/current-feature.md` (= recorded spec hash): pass
- `git status --porcelain` (only review.md differs from target): pass
- Documented `Test` command: unavailable (not run; it needs network `pip install` and the spec records the local Postgres volume as unusable)

## Evidence

- Full delta reviewed: AGENTS.md, coding-standards.md, build-plan.md, current-feature.md, pytest.ini, requirements-dev.txt, tests/conftest.py and all six test modules; cross-read against app/routers, app/models.py, app/config.py, app/dependencies.py, alembic/env.py, docker-compose.yml.
- No files under app/, alembic/, scripts/, Dockerfile or deploy config changed in the delta.
- conftest rewrites DATABASE_URL to `scout_test` and sets API_KEY before any app import; env vars take precedence over `.env` in pydantic-settings, and alembic/env.py reads the same settings, so migrations and truncation target only the test DB.
- Test assertions match router behaviour (ordering, ilike vs exact filters, 404/409/422 paths, last_seen bump rules).
- Builder-recorded run: 60 passed against a throwaway Postgres, `-k concurrent` 5/5 (from spec Verification evidence; not re-run here).

## Findings

- F-01 [P3] open - build plan gains feature 11 outside this feature's declared scope

## Remaining risk

- Documented `Test` command not executed in this review or proven end-to-end on the developer machine; pass evidence comes from the builder's throwaway-container run.
- Timestamp ordering assertions (`last_seen`/`updated_at` strictly greater, candidates ordered by `created_at` only) rely on `datetime.utcnow()` microsecond resolution between sequential requests; theoretically tie-prone, not observed.
- `test_race_past_the_precheck_is_409` monkeypatches `AsyncSession.commit` class-wide with a 2-party barrier; any future extra commit in the create path would turn it into a 5 s timeout rather than a clear failure.

## Try it now

Run or do (needs a Compose `db` whose volume has the `scout` login role; the
current local `scout-api_postgres_data` volume does not, see the evidence above):

```bash
docker compose run --rm -e PYTHONDONTWRITEBYTECODE=1 api sh -c "pip install -q -r requirements-dev.txt && pytest"
```

Expected:

- pytest collects 60 items across `tests/test_auth.py`, `test_candidates.py`,
  `test_health.py`, `test_outcodes.py`, `test_seen.py`, `test_sources.py`.
- The last line reads `60 passed`, and the process exits 0.
- A `scout_test` database now exists next to `scout`; `scout`'s data is unchanged.

This proves: the documented Test command runs the whole suite against an isolated test database.
