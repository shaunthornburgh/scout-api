# Feature: Restructure monorepo

**From build-plan:** feature 12
**Build attempt:** 1
**Branch:** feature/restructure-monorepo

## Goal

Move the FastAPI backend from the repo root into `backend/`, so the repo has
`backend/` and `frontend/` side by side. Everything that builds, runs, tests,
migrates, seeds, or deploys the API keeps working from its new location. The
production container must be **byte-for-byte the same layout** as today
(`/app/app/main.py`, `/app/alembic/`, ...), so the ECS service, entrypoint, and
start command don't change in behaviour.

## In scope

- `git mv` the backend into `backend/`: `app/`, `alembic/`, `alembic.ini`,
  `scripts/`, `seed_data/`, `tests/`, `pytest.ini`, `requirements.txt`,
  `requirements-dev.txt`, `Dockerfile`, `entrypoint.sh`, `.dockerignore`,
  `.env.example`
- Stop tracking the `app/__pycache__/*.pyc` and `app/routers/__pycache__/*.pyc`
  files (`git rm --cached`) instead of moving them. They're build output, and
  `.gitignore` already ignores `__pycache__/`.
- `docker-compose.yml` (stays at the root): build and mount `./backend`
- `.github/workflows/deploy.yml`: build the image from `backend/`
- `backend/.dockerignore`: trim to the entries that still apply inside `backend/`
- Docs that name backend paths or commands: `AGENTS.md` Commands, `README.md`,
  and the path references in `blueprint/context/coding-standards.md`

## Out of scope

- Any Python code, import, schema, migration, or behaviour change. Imports stay
  `from app...` because `backend/` becomes the backend's working root, exactly
  as the repo root was.
- Frontend changes (`frontend/` doesn't reference backend paths)
- Deploy path filters, such as only deploying on `backend/**` changes, or new CI checks
- Fixing the stale `AWS.md` (App Runner / RDS); it names no moved paths
- Editing `blueprint/context/project-overview.md` by hand. It's generated, so
  re-run `/overview` after this feature lands (see Notes).

## Build loop

- Step review: `feature` - build all steps, then review the whole feature once.
- Checkpoint commits: disabled. `/complete` creates the single feature commit.
- Docker checks (`docker build`, `docker compose run`) are one-off commands, not
  dev servers, so `/implement` runs them. Restarting the long-running
  `docker compose up` stack is left to you: the running `api` container still
  mounts the old root layout and must be rebuilt after step 2.

## Build steps

- [x] **1. Record the image baseline**
  - Before moving anything, build the current image
    (`docker build --platform linux/amd64 -t scout-api:before .`) and save its
    file list:
    `docker run --rm --entrypoint sh scout-api:before -c "cd /app && find . -path '*/__pycache__' -prune -o -print | sort"`
    to a scratch file outside the repo.
  - Done when: the build succeeds and the baseline listing exists (it should
    contain `./app/main.py`, `./alembic/versions/002_candidates.py`,
    `./seed_data/`, `./scripts/seed_sources.py`, `./entrypoint.sh`, and no
    `./tests` or `./frontend`).

- [x] **2. Move the backend and repoint Docker**
  - `git mv` every In-scope path into `backend/`, and `git rm --cached` the tracked `.pyc` files.
  - `docker-compose.yml`: `api.build: ./backend` and volume `./backend:/app`.
    Compose stays at the root and still reads the root `.env` for `${API_KEY}`
    and friends.
  - `backend/.dockerignore`: keep `tests/`, `**/__pycache__/`, `.env`, `*.md`,
    `.pytest_cache/`. Drop entries that no longer exist inside `backend/`
    (`frontend/`, `blueprint/`, `.agents/`, `.claude/`, `.git/`, `.github/`).
  - Done when:
    - `docker build --platform linux/amd64 -t scout-api:after backend` succeeds
    - the same `find` listing from `scout-api:after` matches the step-1
      baseline for every runtime path. The only allowed differences are
      non-runtime files the old root context leaked into the image:
      `docker-compose.yml`, the root `.gitignore`, `.DS_Store` files, and
      `.pytest_cache/`. These may disappear; nothing may be added.
    - `git status` shows renames (`R`) for the moved files, not delete/add pairs
    - nothing backend-related is left at the root except `docker-compose.yml`
      (`ls` shows `backend/`, `frontend/`, `blueprint/`, docs, and compose only)

- [x] **3. Tests and migrations from the new layout**
  - No code changes expected. `tests/conftest.py` resolves `ROOT` as
    `Path(__file__).parent.parent`, which becomes `backend/`, where `alembic.ini`
    now lives. `alembic.ini` uses `script_location = alembic` and
    `prepend_sys_path = .`, both relative to `backend/`.
  - Done when: the unchanged `Test` command
    (`docker compose run --rm -e PYTHONDONTWRITEBYTECODE=1 api sh -c "pip install -q -r requirements-dev.txt && pytest"`)
    passes from the repo root with the same count as before (60), and
    `docker compose run --rm api alembic current` reports head `002`.

- [x] **4. Deploy workflow**
  - `.github/workflows/deploy.yml`: change the build to
    `docker build --platform linux/amd64 -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG backend`.
    Nothing else in the workflow changes: same trigger, roles, service, and port 8000.
  - Done when: the exact build command from the workflow, run locally with a
    local tag, succeeds, and `git diff` of the workflow is that one line.
    The real proof is the first GitHub Actions run after you push `main`, which
    this feature can't run (see Testing).

- [x] **5. Docs**
  - `AGENTS.md` Commands: host-run commands run inside `backend/`
    (`cd backend` before `pip install`, `alembic upgrade head`,
    `alembic revision`, `python -m scripts.seed_sources`, and
    `uvicorn app.main:app --reload --port 8000`). Also `New migration` now writes
    to `backend/alembic/versions/`, `Build image` becomes
    `docker build -t scout-api backend`, and tests live in `backend/tests/`.
    The `Dev` (Docker) and `Test` commands are unchanged.
  - `README.md`: the same path and `cd backend` updates for its local-run steps.
  - `coding-standards.md`: prefix the backend layout paths (`app/`, `scripts/`,
    `alembic/versions/`, `tests/`, `tests/conftest.py`, `requirements*.txt`)
    with `backend/`. Update any `.dockerignore` mention to `backend/.dockerignore`.
  - Done when: `grep -n` across `AGENTS.md`, `README.md`, and
    `coding-standards.md` finds no root-relative reference to a moved path, and
    the documented `Build image` command succeeds.

## Files / areas

- Moved into `backend/` (renames only): `app/**` (minus tracked `.pyc`),
  `alembic/**`, `alembic.ini`, `scripts/**`, `seed_data/**`, `tests/**`,
  `pytest.ini`, `requirements.txt`, `requirements-dev.txt`, `Dockerfile`,
  `entrypoint.sh`, `.dockerignore`, `.env.example`
- Edited: `docker-compose.yml`, `.github/workflows/deploy.yml`,
  `backend/.dockerignore`, `AGENTS.md`, `README.md`,
  `blueprint/context/coding-standards.md`
- Untracked (deleted from the index only): `app/__pycache__/*.pyc`, `app/routers/__pycache__/*.pyc`
- Untouched: everything inside the moved Python files, `frontend/`, `AWS.md`,
  `.gitignore` (its patterns are unanchored, so they still match under `backend/`)

## Data / contracts

| Contract | Before | After |
|---|---|---|
| Image working dir and layout | `/app` = repo root minus `.dockerignore` | `/app` = `backend/` minus `backend/.dockerignore`; **identical file list** |
| Container start | `sh entrypoint.sh` -> `uvicorn app.main:app` on 8000 | unchanged |
| Docker build context | `.` | `backend` |
| Compose `api` build / mount | `.` / `.:/app` | `./backend` / `./backend:/app` |
| Compose variable source | root `.env` | root `.env` (unchanged) |
| Python import root | repo root | `backend/` (imports unchanged) |
| Host-run working dir | repo root | `backend/` |
| Host-run `.env` (pydantic-settings, cwd-relative) | root `.env` | `backend/.env` (see Open questions) |
| DB schema / Alembic history | `001`, `002` | unchanged |

## Testing

- Existing pytest suite through the unchanged `Test` command; it must stay at 60 passing.
- Image equivalence: a `diff` of before and after `find` listings, which is the
  key safety check for the ECS deploy.
- The deploy workflow's build command run locally. **Not testable here:** the
  ECR push and ECS deploy. They only run on GitHub after a push to `main`, which
  needs your separate approval in `/complete`. Watch that Actions run and
  `GET /health` on the service afterwards.
- No new tests: no logic changes.

## Notes for the AI

- Use `git mv` so history follows the files. Move directories whole, then
  `git rm --cached` the `.pyc` files. Don't delete the user's working-tree
  `.pyc` files; they're ignored and harmless.
- There's a user stash (`stash@{0}`) holding old `.pyc` edits. Leave it alone;
  it's the user's to drop.
- Don't touch `frontend/` or its `.env`; `NUXT_SCOUT_API_BASE` still points at `http://localhost:8000`.
- The root `.env` holds real secrets. Never print it, move it, or commit it.
  It stays at the root for compose.
- Remove the scratch images afterwards (`docker rmi scout-api:before scout-api:after`, plus any local deploy-check tag).
- After step 2 the user's running `docker compose up` stack is on the old mount.
  Ask them to run `docker compose up -d --build api` before any check that needs
  the live API, such as the dashboard.
- After this lands, the overview's "Layout today" and Deployment lines are stale.
  Tell the user to re-run `/overview`; don't hand-edit it.

## Open questions

Choices I made that you can override. None blocks the build:

- **Two `.env` files for host-run dev.** pydantic-settings reads `.env` from the
  current directory, and host-run commands now run from `backend/`. So running
  the API outside Docker needs a `backend/.env` (copied from
  `backend/.env.example`), while compose keeps using the root `.env`. The
  alternative is pointing `Settings.env_file` at both locations, but that's a
  code change I've kept out of scope. Docker-based dev and tests are unaffected.
- **Deploys still fire on every push to `main`**, including frontend-only
  changes, which rebuild and redeploy an identical API image. A
  `paths: [backend/**, .github/workflows/deploy.yml]` filter would stop that,
  but it's a deploy-behaviour change, so it's not in this feature.
- **Uncommitted plan edits.** `blueprint/build-plan.md` (features 12–13) and the
  regenerated `project-overview.md` are uncommitted on `main`. They'll go into
  this feature's branch and commit unless you commit them first.


<!-- blueprint:completion {"schemaVersion":2,"specBytes":10527,"specSha256":"92e2ba925a0ef21c93576e3e24324b41809565bdf1063e4aa11f2242921ae056","branch":"refs/heads/feature/restructure-monorepo","head":"3a210880b9d8f011b176e3af0cdd1aa981546989","baseRef":"refs/heads/main","baseCommit":"de4faf0bfa05cfb377d454fd246182c364a3e03b","sourceTree":"6c6015b189b2e02da97233ac57a408955e414b5a","landing":"local-merge","absentOptional":[]} -->

## Independent review

**Status:** passed
**Target commit:** 3a210880b9d8f011b176e3af0cdd1aa981546989
**Base commit:** de4faf0bfa05cfb377d454fd246182c364a3e03b
**Base ref:** main
**Spec hash:** 92e2ba925a0ef21c93576e3e24324b41809565bdf1063e4aa11f2242921ae056
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-03T19:27:10Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-03T19:29:46Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `de4faf0bfa05cfb377d454fd246182c364a3e03b..3a210880b9d8f011b176e3af0cdd1aa981546989` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD`, `git merge-base main HEAD`, `shasum -a 256 blueprint/context/current-feature.md`, `git status --porcelain --untracked-files=all`: pass (HEAD, merge base, and spec hash match the request; only review.md differs)
- `git diff -M --stat` / `git diff -M100% --name-status de4faf0..3a21088`: pass (36 pure R100 renames, 12 tracked .pyc deletions, .dockerignore the only rename with content change)
- `docker build --platform linux/amd64` of the base tree (`git archive de4faf0`, directory context) and of `backend/` at the target, then the spec's `find /app` listing on each: pass (after = before minus `./.gitignore` and `./docker-compose.yml`, both allowed; nothing added; CMD `sh entrypoint.sh`, WORKDIR `/app`, port 8000 unchanged). Temporary `scout-review:*` tags removed.
- `docker compose run --rm -e PYTHONDONTWRITEBYTECODE=1 api sh -c "pip install -q -r requirements-dev.txt && pytest"`: pass (60 passed)
- `docker compose run --rm api alembic current`: pass (`002_candidates (head)`)
- GitHub Actions ECR push / ECS deploy: unavailable (runs only on push to `main`)

### Evidence

- Python, migrations, seed data, tests, Dockerfile and entrypoint are byte-identical renames; imports unchanged as the spec requires.
- `docker-compose.yml`: only `build: ./backend` and `./backend:/app` changed; compose still interpolates from the root `.env`, and the app's three settings (`DATABASE_URL`, `API_KEY`, `ENV`) are passed through `environment:`, so losing the old `/app/.env` mount does not change container config.
- `deploy.yml`: one-line build-context change, as specified.
- `backend/.dockerignore` excludes `tests/`, `.pytest_cache/`, `**/__pycache__/`, `.env`, `*.md`; no `backend/.env` exists; root `.gitignore` patterns are unanchored and still cover `backend/`.
- `AGENTS.md` and `README.md` host-run commands now run from `backend/`; Docker and Test commands unchanged.

### Findings

- F-03 [P3] open: coding-standards keeps root-relative backend paths behind a section note instead of prefixing them
- F-01 and F-02 come from earlier features and were not re-examined; unchanged.

### Remaining risk

- GitHub Actions ECR push and ECS deploy not runnable here; reviewed by reading only. The first push to `main` must be watched, and `GET /health` checked on the service afterwards.
- The already-running local `docker compose` `api` container predates the move and still has the old mount until `docker compose up -d --build api`.
- `blueprint/context/project-overview.md` ("Layout today", root `.dockerignore` line) is stale after this move; re-run `/overview` as the spec plans.
- Host-run dev now needs a separate `backend/.env` (spec Open question); Docker dev and tests are unaffected.
- No lint command configured.

## Try it now

Run or do:

```bash
docker compose up -d --build api && curl -s http://localhost:8000/health
```

Expected:

```
{"status":"ok","service":"scout-api"}
```

This proves:

Compose builds the API from `backend/`, and the container starts and serves the API from the new layout.
