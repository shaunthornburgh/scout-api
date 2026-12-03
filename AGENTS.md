# AGENTS.md

Instructions for AI coding agents working in this project. This is the cross-tool
entry point. Codex, Google Antigravity, and OpenCode read `AGENTS.md`. Other
compatible tools do too. Claude Code reads `CLAUDE.md`, which imports this file,
so there is a single source of truth.

Claude Code, Codex, and every other AI tool must not add AI attribution to
commits or pull requests, including AI `Co-Authored-By` trailers or generated-by
signatures. Preserve genuine human attribution. See
[Commit and PR attribution](blueprint/context/ai-interaction.md#commit-and-pr-attribution)
for optional tool settings.

## What this is

Scout API is a FastAPI + PostgreSQL backend that gives AI property scout agents
shared state: which UK property listings have been seen (deduplicated by URL)
and their status, which sources (portals, auctions, receivers) to sweep, and
which outcodes are in scope. Internal, single-operator use behind an API key.

This project is built with the **AI Blueprint**, a workflow layer, not an
app skeleton. To start a new project, scaffold the app first in an empty folder
(create-next-app, Vite, etc.), then overlay these files on top. Never run a
framework scaffolder inside a directory that already holds the blueprint files
(`AGENTS.md`, `CLAUDE.md`, `.agents/`, `.claude/`, `blueprint/`); it fails
because the directory isn't empty.

The workflow is defined by the local skills and context files below.

## Proportional engineering

Build for established requirements, not hypothetical scale, threats, or future
flexibility. Reuse existing code, the standard library, native platform features,
and installed dependencies before adding machinery.

- Unknown scale or extensibility defaults to the smaller reversible design. Do
  not infer enterprise, multi-tenant, hostile-user, or compliance requirements.
- Derive trust and data-integrity boundaries from actual reachability: untrusted
  input, auth/session/ownership, shared persisted data, destructive operations,
  payments, secrets, and sensitive data.
- Ask only when an unknown materially changes behavior, architecture, persisted
  data, interoperability, a real security boundary, or cost. Otherwise choose the
  simplest repository-native implementation.
- Add an abstraction, dependency, service, configuration surface, compatibility
  layer, or security mechanism only for a current requirement.
- Simplicity never removes real trust-boundary validation, data-loss prevention,
  accessibility, explicit security requirements, configured tests, or project rules.
- Stack-specific template standards apply only when the project uses that stack.

## Read these when relevant

- `blueprint/config.json` - deterministic project workflow settings
- `blueprint/workflow.md` - workflow reference for configuration, skills, dashboard activity, and checks
- `blueprint/context/project-overview.md` - the project's source of truth
- `blueprint/context/coding-standards.md` - read before changing code
- `blueprint/context/ai-interaction.md` - read when running the Blueprint workflow
- `blueprint/context/current-feature.md` - the one feature or fix being built in this checkout

Reuse relevant context already loaded in the session. Claude Code imports only
this file; its Blueprint skills load the other files on demand.

## Workflow

Build one feature or fix at a time, behind review gates. The feature
loop is `/feature` -> `/implement` -> `/check` -> `/audit current` ->
`/complete`; approve the Feature spec before Implement. Each command is a local
skill at `.agents/skills/<skill>/SKILL.md` or `.claude/skills/<skill>/SKILL.md`
that carries its own instructions. Claude Code and Google Antigravity use slash
commands such as `/feature`, Codex uses `$feature`, and other tools can follow
the matching `SKILL.md` when asked.

Skills: `adopt`, `audit`, `blueprint-doctor`, `blueprint-status`, `brief`,
`check`, `ci`, `complete`, `debug`, `discovery`, `explore`, `feature`, `fix`,
`implement`, `onboard`, `overview`, `prototype`, and `tests`, plus the
explicit-only `autopilot` and `continuous`.

- Keep one active work item per checkout. Parallel work needs its own clone or
  Git worktree and branch; never replace another worker's active spec.
- `blueprint/config.json` can make review or verification stricter and tune
  local workflow settings. It never grants permission to commit, merge, push,
  deploy, publish, send, delete data, waive a failing check, or accept a finding.
- Never create or edit `blueprint/.state/run.json` directly. Tracked skills
  record dashboard activity through the managed helper.

## Commands

Python 3.12 / FastAPI, in `backend/`. Dependencies via pip from `backend/requirements.txt`.
Docker commands run from the repo root; host-run commands run inside `backend/`.

- Dev (full stack in Docker): `docker compose up --build` (http://localhost:8000, docs at `/docs`)
- Dev (API on host): `docker compose up -d db`, then `cd backend && uvicorn app.main:app --reload --port 8000`
  (reads `backend/.env`; copy `backend/.env.example`)
- Install: `cd backend && pip install -r requirements.txt`
- Migrate: `cd backend && alembic upgrade head`
- New migration: `cd backend && alembic revision -m "<message>"` (file goes in `backend/alembic/versions/`)
- Seed sources: `cd backend && python -m scripts.seed_sources`
- Build image: `docker build -t scout-api backend`
- Lint: none configured
- Test: `docker compose run --rm -e PYTHONDONTWRITEBYTECODE=1 api sh -c "pip install -q -r requirements-dev.txt && pytest"`
  (runs in the 3.12 container against a separate `scout_test` database; tests live in `backend/tests/`)

Candidates dashboard (`frontend/`, Nuxt 4, Node `^22.22.3 || ^24.15.0 || >=26.0.0`). Run these inside `frontend/`,
under Node 22 (`fnm use`, which reads `frontend/.node-version`):

- Frontend install: `npm ci`
- Frontend dev: `npm run dev` (http://localhost:3000; needs the API running)
- Frontend build: `npm run build`
- Frontend env (server-side only, in `frontend/.env`): `NUXT_SCOUT_API_BASE`, `NUXT_SCOUT_API_KEY`
- Changing frontend dependencies: `npx npm@11 install <pkg>`. npm 10.8.x crashes
  resolving this dependency tree (`edgesOut`); `npm ci` from the lockfile works on 10.8.
- The dashboard is local-only until hosting and access protection are added.

Browser testing is also opt-in. Run `/tests browser` or `$tests browser` to add
or normalize a browser harness and document its exact command as `Browser
tests`. Check and Continuous Mode can then reuse it without installing tooling
mid-feature.
