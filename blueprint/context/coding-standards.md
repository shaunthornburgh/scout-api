# Coding Standards

> Seeded by `/adopt` from the code as it exists. These describe what the project
> does today; change them deliberately, not silently.

## Python

- Python 3.12. Use modern type syntax (`str | None`, `list[X]`); existing code
  mixes in `Optional[...]`, which is fine to leave but not to spread.
- Async all the way: route handlers and DB access are `async def`.
- Dependencies are pinned in `backend/requirements.txt` (pip, no lockfile). Pin new ones.

## Project Layout

The API lives in `backend/`; every path in this section and in Testing below is
relative to `backend/`. `docker-compose.yml` stays at the repo root.

- `app/main.py` - FastAPI app, middleware, router registration, `/health`
- `app/config.py` - one `Settings` (pydantic-settings) instance; read config only from here
- `app/database.py` - async engine, `AsyncSessionLocal`, `Base`, `get_db` dependency
- `app/dependencies.py` - shared FastAPI dependencies (API-key check)
- `app/models.py` - all SQLAlchemy models
- `app/schemas.py` - all Pydantic schemas
- `app/routers/<resource>.py` - one router per resource
- `scripts/` - run as modules (`python -m scripts.<name>`)
- `seed_data/` - CSV seed inputs
- `alembic/versions/` - migrations, numbered prefix (`001_initial.py`)

## API (FastAPI)

- One `APIRouter` per resource with `prefix`, `tags`, and
  `dependencies=[Depends(verify_api_key)]`. Every data route requires the API key;
  only `/health` is open.
- Collection routes use an empty path (`""`), item routes `/{<resource>_id}`.
- Declare `response_model` on every route.
- Partial updates use `PATCH` with an `*Update` schema of all-optional fields,
  applied via `model_dump(exclude_unset=True)` and `setattr`.
- No delete endpoints; use `active` flags or `status` instead.
- Errors: raise `HTTPException` (404 `"Not found"`, 409 on duplicates, 401 for a bad key).
- List filters are optional query params; text filters on listings use `ilike`.
  Cap page size with `Query(..., le=...)`.

## Schemas (Pydantic 2)

- Per resource: `<X>Base`, `<X>Create(Base)`, `<X>Update` (all optional),
  `<X>Out(Base)` with `ConfigDict(from_attributes=True)` plus `id` and timestamps.

## Database

- SQLAlchemy 2.0 typed models (`Mapped[...]`, `mapped_column`) on the shared `Base`.
- Sessions come from the `get_db` dependency; commit and `refresh` in the handler.
- Timestamps: `created_at` / `updated_at` with `datetime.utcnow` defaults (naive UTC).
- Every schema change ships an Alembic migration in `backend/alembic/versions/`; never
  rely on `create_all`. Migrations run automatically at container start.
- Seen listings are deduplicated by `url` (unique); upserts key on it.
- Seed scripts must stay idempotent (match on natural keys, update in place).

## Naming

- Modules and functions: snake_case. Classes: PascalCase.
- Table names: plural snake_case. Router modules: the resource name.
- Constants: SCREAMING_SNAKE_CASE.

## Error Handling

- Let FastAPI handle validation errors (422). Raise `HTTPException` for
  not-found, conflict, and auth. No catch-all exception handlers.

## Testing

pytest is configured (feature 10). The `Test` command in `AGENTS.md` runs the
suite inside the Compose `api` container against a separate `scout_test`
database, so the testing gate below applies to every logic-bearing step.

- Layout: `tests/test_<area>.py`, one module per router; shared fixtures live in
  `tests/conftest.py` (`client` = in-process `httpx.AsyncClient`, `auth` = valid key headers).
- Tests go through HTTP and assert status codes and response bodies. Don't import
  router internals.
- conftest refuses any database whose name doesn't end in `_test`, and truncates
  every table before each test. Never point it at real data.
- New tables must be added to the `TRUNCATE` list in `tests/conftest.py`.
- Dev-only packages go in `requirements-dev.txt`, not `requirements.txt`.

**The opt-in switch is one signal: a `test` command in the Commands section of
`AGENTS.md`.** Declare one and tests become a gate for logic-bearing steps; leave
it out and the loop verifies logic with the evidence it already uses (running the
API, `/docs`, curl output). Adding the runner is itself a deliberate step, never a
silent mid-step install. This is the single definition of the switch.

When `AGENTS.md` declares a `Verify` command, treat it as the umbrella automated
gate, combining only checks the project actually has. `/ci` owns Verify and CI setup.

- **What to test:** logic where a wrong answer is possible - upsert/dedupe by URL,
  `last_seen` handling, filters, the API-key check, seed idempotency.
- **What not to test:** framework wiring and the deploy pipeline.
- **The gate (when a runner is configured):** a step that adds in-scope logic ships
  a passing test in the same diff; the test command must be green before approval,
  checkpoint commits, and `/complete`.
- An empty suite should fail, not pass.
- Stack binding: pytest (with an async test client such as `httpx.AsyncClient`,
  already a dependency).

## Frontend (`frontend/`, Nuxt 4)

- Layout (Nuxt 4 `app/` directory): `app/pages/` for routes, `app/layouts/default.vue`
  for the shell, and `app/utils/candidate.ts` for shared types and formatters.
  `server/api/` (proxy routes) and `server/utils/scoutApi.ts` (the one upstream
  client) stay at the `frontend/` root. `~` resolves to `app/`.
- The browser only calls this app's `/api/*` routes. Only server routes talk to
  the Scout API, through `scoutGet`, and only they hold `NUXT_SCOUT_API_KEY`.
  Never put the key or base URL in `runtimeConfig.public`.
- Server routes forward an explicit allow-list of query params, and validate path
  params (candidate ids must be UUIDs) before building an upstream path.
- Upstream failures other than the mapped 404 and 422 become 502 `Scout API unavailable`.
  Log the route and status, never the key.
- Render API data with `{{ }}` only. No `v-html`. Make a link only from an
  `http(s)://` URL, with `rel="noopener noreferrer"`.
- Every page handles loading, empty, error (with `role="alert"` and retry), and
  not-found where applicable. Form controls have visible labels.
- UI is Nuxt UI v4 components plus Tailwind utility classes; no other UI
  library. Scoped `<style>` only where utilities can't express it.
- `ui.fonts: false` (system fonts). No `UIcon`, no `icon` props, and override
  components that render a default icon (for example `USelect`'s `trailing` and
  `item` slots) with text, because there's no local icon collection and
  `@nuxt/icon` would otherwise fetch from Iconify.
- Status colours come only from `app/components/StatusBadge.vue`.
- The dashboard is read-only.

## Code Quality

- No commented-out code
- No unused imports or variables (several routers currently import unused
  `Query` / `Depends`; clean up when touching them)
- Keep functions under 50 lines when possible

## Comments

Write code that explains itself; comment only what the code cannot say.
Over-commenting is a common AI tell, so resist it.

- Comment the **why**, not the **what**. Delete any comment that restates the code.
- No banner/header blocks, section dividers, or step-by-step narration of obvious
  code. A file does not need a comment announcing each region.
- A comment earns its place only when it captures something the code can't: a
  non-obvious decision, a gotcha or workaround, why a value is what it is, or a
  link to a spec or issue.
- Prefer self-documenting names and small functions over explanatory comments.
- Keep docstrings minimal: a one-line purpose is plenty.
- When in doubt, leave the comment out.

## Writing

- No em dashes (U+2014) in generated content: docs, comments, commit messages,
  READMEs, specs. They read as AI-generated.
- Use a hyphen for `term - description` separators; rephrase prose with commas,
  parentheses, or a colon. Avoid en dashes and the ellipsis character too.
