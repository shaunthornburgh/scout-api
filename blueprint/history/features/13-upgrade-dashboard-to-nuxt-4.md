# Feature: Upgrade dashboard to Nuxt 4

**From build-plan:** feature 13
**Build attempt:** 1
**Branch:** feature/upgrade-dashboard-to-nuxt-4

## Goal

Move the candidates dashboard in `frontend/` from Nuxt 3.21 to the current Nuxt 4
release (4.7.1 at spec time), using the Nuxt 4 `app/` directory layout. The
dashboard must behave exactly as it does today, so feature 14 (Nuxt UI v4, which
needs Nuxt 4.1 or later) can build on it.

## In scope

- Pin `nuxt` to the exact current 4.x release, with `vue` and `vue-router`
  versions that release accepts, and regenerate `package-lock.json`
- Raise the frontend's Node requirement to what that release declares
  (`^22.22.3 || ^24.15.0 || >=26.0.0` for 4.7.1), in `package.json` `engines`,
  `AGENTS.md`, and a new `frontend/.node-version` (`22`) so fnm picks it up
- `git mv` the app source into `app/`: `app.vue`, `layouts/`, `pages/`, `utils/`.
  `server/` stays at the `frontend/` root, as Nuxt 4 expects.
- `tsconfig.json`: switch to the Nuxt 4 project-references form
- Any source change the upgrade forces, kept to the minimum (see Notes)
- Update the Frontend layout paths in `coding-standards.md` and the frontend commands in `AGENTS.md`

## Out of scope

- Nuxt UI, Tailwind, or any styling (feature 14)
- Behaviour changes to pages or server routes, including **F-02** (empty
  `NUXT_SCOUT_API_BASE`), which stays a separate `/fix`
- The Nuxt migration codemod (`npx codemod ...`). It downloads and runs remote
  code, and this app is small enough to move by hand.
- The backend, Docker, and CI. The dashboard isn't built or deployed anywhere.
- Hosting and access protection

## Build loop

- Step review: `feature` - build all steps, then review the whole feature once.
- Checkpoint commits: disabled. `/complete` creates the single feature commit.
- All npm and build commands run inside `frontend/` under Node 22
  (`fnm exec --using=22 -- <cmd>`, or `fnm use 22` first).
- Runtime checks (curl against server routes, browser page states) need the API
  and `npm run dev` running under Node 22. Per project rules the builder doesn't
  start dev servers, so `/implement` asks you to start them.

## Build steps

- [x] **1. Node 22 and the Nuxt 4 dependency**
  - Re-check the target with `npm view nuxt@4 version engines` and use the newest
    4.x release. If its Node range doesn't include the installed fnm 22.x, stop
    and report.
  - Add `frontend/.node-version` containing `22`.
  - Under Node 22, run `npx npm@11 install nuxt@<exact> --save-exact` (npm 10.x
    crashes on this tree, per `AGENTS.md`). Update `vue` and `vue-router` only if
    npm reports a peer conflict, keeping the current specifier style.
  - Set `engines.node` in `package.json` to that release's Node range.
  - Don't move files yet: Nuxt 4 still builds the old layout.
  - Done when: under Node 22, `npm ci && npm run build` succeed; `npm ls nuxt vue
    vue-router` shows one version of each with no `invalid` or `UNMET`; and
    `node_modules/nuxt/package.json` reports the pinned 4.x version.

- [x] **2. Move to the `app/` layout and update tsconfig**
  - `git mv app.vue layouts pages utils app/`. In Nuxt 4, `~` resolves to `app/`,
    so `~/utils/candidate` imports keep working unchanged.
  - Leave `server/`, `nuxt.config.ts`, `package*.json`, `.env*`, and `.gitignore` at the `frontend/` root.
  - `tsconfig.json`: `{ "files": [], "references": [...] }` pointing at the
    `.nuxt/tsconfig.app.json`, `tsconfig.server.json`, `tsconfig.shared.json`, and
    `tsconfig.node.json` files that `nuxt prepare` generates for the pinned
    version. Confirm the file names in `.nuxt/` after the build.
  - Done when: `npm run build` passes; `git status` shows renames (`R`) for the
    moved files; and `.output/server/chunks/routes/api/` still holds the three
    candidate routes.

- [x] **3. Runtime regression check**
  - Check the Nuxt 4 data-fetching defaults against the pages: `useFetch` `data`
    and `error` now default to `undefined` rather than `null`, and `data` is
    shallow. The pages test `!data`, `error`, and `error.value?.statusCode`,
    which should still hold. Change a page only if a check below fails.
  - With the API and `npm run dev` running under Node 22, re-run feature 11's checks:
    - curl `/api/candidates/counts`, `?limit=1`, `?limit=0` (400),
      `/api/candidates/<real id>`, `/api/candidates/not-a-uuid` (404), and an
      unknown UUID (404). No response contains `X-API-Key` or the key.
    - In Chrome:
      - the overview shows the counts, and a status link filters the list
      - filters survive a reload
      - Next and Previous page through the list
      - the detail page shows the analysis, or "No analysis yet"
      - "Candidate not found" appears for an unknown UUID
      - the `javascript:` fixture URL renders as plain text
      - the console shows no hydration warnings
  - Done when: every check above matches feature 11's results.

- [x] **4. Error path and docs**
  - With the API stopped (you stop it on request): the routes return 502
    `Scout API unavailable`, and each page shows its alert and Retry.
  - `AGENTS.md`: change the frontend Node line to the new range, and note
    `fnm use` or `.node-version`.
  - `coding-standards.md` Frontend section: the heading says Nuxt 4, and the
    layout paths become `app/pages/`, `app/layouts/default.vue`, and
    `app/utils/candidate.ts`; `server/` is unchanged.
  - Done when: the API-down checks pass; the clean install and build pass under
    Node 22 (`rm -rf node_modules .nuxt .output && npm ci && npm run build`); the
    key grep of `.output/public` finds nothing; and `grep -n "pages/\|layouts/\|utils/candidate"`
    in `coding-standards.md` shows only `app/` paths.

## Files / areas

- `frontend/package.json`, `frontend/package-lock.json`: `nuxt` 4.x exact, `vue` and `vue-router` if required, `engines.node`
- `frontend/.node-version` (new)
- Moved (renames): `frontend/app.vue`, `frontend/layouts/default.vue`, the
  three files in `frontend/pages/`, and `frontend/utils/candidate.ts`, all into `frontend/app/`
- `frontend/tsconfig.json`; `frontend/nuxt.config.ts` only if the build requires it
- `AGENTS.md` (frontend commands), `blueprint/context/coding-standards.md` (Frontend section)
- Untouched: `frontend/server/**` (unless the build requires a change),
  `frontend/.env*`, `frontend/.gitignore`, `backend/`

## Data / contracts

All of feature 11's contracts stay as they are:
- the three server routes, their query allow-list, the UUID check, and the
  400, 404, and 502 mappings
- the server-only `runtimeConfig` (`NUXT_SCOUT_API_BASE`, `NUXT_SCOUT_API_KEY`;
  no `public` keys)
- page copy, loading, empty, not-found, and error states, and `role="alert"`
- the URL query filters and 50 per page
- UTC formatting, no `v-html`, and links only for `http(s)` URLs

Development requirement changes from Node `^20.19.0 || >=22.12.0` to the pinned
Nuxt's range (`^22.22.3 || ^24.15.0 || >=26.0.0` for 4.7.1).

## Testing

- No frontend test runner, and adding one is out of scope. Checks are the
  per-step builds, the clean install, `npm ls`, and the key grep.
- Runtime regression: curl and Chrome checks against your running API with its
  58 candidates (step 3), plus the API-down check (step 4).
- `nuxt build` doesn't type-check, and `vue-tsc` isn't installed, so the new
  tsconfig references are only checked by `nuxt prepare` and the build succeeding.
- Not checked: the "No candidates yet" overview state, which needs an empty database.

## Notes for the AI

- Read the installed Nuxt 4 upgrade notes or types for anything unclear; don't
  rely on memory for config keys. Known Nuxt 4 defaults that matter here:
  - `srcDir` is `app/`
  - `~` and `@` point to `app/`; `~~` points to the root
  - `useFetch`'s `data` and `error` default to `undefined`
  - `useFetch` calls with the same key share state. The counts call on the
    overview and list pages already uses the same URL.
- Keep `compatibilityDate` as it is unless the build asks for a change.
- Don't install `@nuxt/ui`, Tailwind, or anything else not listed here.
- fnm is installed, and `fnm list` shows `v22.23.2`. Homebrew's Node 25 is
  outside the new range, so don't use it.
- After a Node switch, delete `node_modules` before `npm ci` so native bindings
  match the new Node version.
- Never print `frontend/.env`.

## Open questions

Choices I made that you can override. None blocks the build:

- **Node 22 for the dashboard.** Current Nuxt (4.5 and later) dropped Node 20,
  which is end-of-life anyway, so this raises the dev requirement to Node 22,
  which you already have through fnm. The alternative is pinning Nuxt 4.3.x,
  the last release that supports Node 20.19. That would satisfy Nuxt UI v4's
  `>=4.1` but start out of date.
- **`.node-version` file.** fnm picks it up automatically if `--use-on-cd` is
  enabled. Otherwise run `fnm use` in `frontend/`.
- **Uncommitted plan edits.** `build-plan.md` (the 13 and 14 renumbering) and
  `project-overview.md` are uncommitted on `main`. They'll go into this
  feature's branch and commit unless you commit them first.


<!-- blueprint:completion {"schemaVersion":2,"specBytes":9143,"specSha256":"4d2a17ea5e99c96dd6864b11039decce20cf43fa0f256ef1cb07e19a77313da5","branch":"refs/heads/feature/upgrade-dashboard-to-nuxt-4","head":"e6566fdc6743154b46ce56df8b0ad4fb8496f65e","baseRef":"refs/heads/main","baseCommit":"25677fea213fb7391776098068bca8895530d589","sourceTree":"5630827a0be656c5d95e26f977085ac7c7d501d6","landing":"local-merge","absentOptional":[]} -->

## Independent review

**Status:** passed
**Target commit:** e6566fdc6743154b46ce56df8b0ad4fb8496f65e
**Base commit:** 25677fea213fb7391776098068bca8895530d589
**Base ref:** main
**Spec hash:** 4d2a17ea5e99c96dd6864b11039decce20cf43fa0f256ef1cb07e19a77313da5
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-03T19:55:12Z
**Workflow:** regular
**Check required:** no

**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-03T19:56:34Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `25677fea213fb7391776098068bca8895530d589..e6566fdc6743154b46ce56df8b0ad4fb8496f65e` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD` / `git merge-base main HEAD` / `shasum -a 256 blueprint/context/current-feature.md` / `git status --porcelain`: pass (target, base, and spec hash match; only review.md differs)
- `git diff -M --name-status 25677fe..e6566fd`: pass (six R100 pure renames into `frontend/app/`)
- `fnm exec --using=22 -- npm ls nuxt vue vue-router` (frontend/): pass (nuxt 4.7.1, vue 3.5.47, vue-router 5.6.1, one copy each)
- `fnm exec --using=22 -- npm ls --all` (frontend/): pass (no invalid or extraneous; only UNMET OPTIONAL peers)
- `fnm exec --using=22 -- npm run build` (frontend/, NUXT_TELEMETRY_DISABLED=1): pass (two upstream `css.devSourcemap` deprecation warnings from @nuxt/vite-builder, not project config)
- Lockfile inspection via node script: pass (544 packages, all from registry.npmjs.org with integrity; install scripts only esbuild and fsevents)
- `npm audit`: unavailable (network-backed; not run without approval)
- Runtime curl and browser checks: unavailable (need the API and `npm run dev`; reviewer does not start servers)

### Evidence

- `node_modules/nuxt/package.json` reports 4.7.1; lockfile `nuxt` engines `^22.22.3 || ^24.15.0 || >=26.0.0` matches `package.json` engines, `AGENTS.md`, and `frontend/.node-version` (`22`)
- `vue-router` moved `^4.6.4` -> `^5.6.1`: nuxt 4.7.1 depends on `vue-router ^5.5.3` directly, so keeping ^4 would install two copies and break step 1's "one version of each" check; within the spec's allowance
- Build output keeps the three candidate routes under `.output/server/chunks/routes/api/` (`index.get`, `candidates/counts.get`, `candidates/_id_.get`); `.nuxt/` holds the four tsconfig files referenced by `frontend/tsconfig.json`
- `frontend/server/**`, `nuxt.config.ts`, `.gitignore` unchanged; `runtimeConfig` still server-only; grep of `.output/public` for the runtime-config key names found nothing
- Pages read unchanged against Nuxt 4 defaults: `!data`/`!rows` and `error` checks hold for `undefined`; counts `useFetch` calls on two pages share URL and options; `error.value?.statusCode` comes from ofetch's FetchError
- `coding-standards.md` layout grep shows only `app/` paths; `AGENTS.md` frontend line updated

### Findings

- F-04 [P3] open (new): lockfile root engines stale
- F-01, F-02, F-03 carried forward unchanged as context (F-02 out of scope per spec)

### Remaining risk

- Runtime regression (spec steps 3 and 4: curl routes, Chrome page states, hydration warnings, API-down 502 and Retry) not re-run by the reviewer; relies on the builder's recorded checks
- `npm audit` not run (network-backed), so no current vulnerability scan of the new dependency tree
- No frontend type-check (`vue-tsc` not installed); the tsconfig project references are only exercised by `nuxt prepare` and the build
- Key-value grep of `.output/public` not repeated, since that needs reading `frontend/.env`; only key names were grepped
- No frontend test runner (out of scope per spec)

## Try it now

Run or do:

```bash
cd frontend && fnm use 22 && npm run dev
```

Then open http://localhost:3000/.

Expected:

The terminal banner shows Nuxt 4.7.1 on Node 22. The overview shows "58 candidates in total." with rows for new (57) and approved (1).

This proves:

The dashboard runs on Nuxt 4 from the new `app/` layout under Node 22, and still loads data through its server-side proxy.
