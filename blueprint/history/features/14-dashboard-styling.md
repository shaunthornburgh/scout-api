# Feature: Dashboard styling

**From build-plan:** feature 14
**Build attempt:** 1
**Branch:** feature/dashboard-styling

## Goal

Make the read-only candidates dashboard look like a proper internal tool by
adding the `@nuxt/ui` v4 module and rebuilding the layout, overview, list, and
detail pages with Nuxt UI components (cards, tables, badges, buttons, form
fields). This is a visual change only. Every route, state, message, data rule,
and security rule from feature 11 stays exactly as it is.

## In scope

- Add `@nuxt/ui` pinned exactly (4.13.1 at spec time; it declares
  `nuxt >=4.1.0`, and the app runs 4.7.1), plus its required wiring: the
  `modules` entry, a CSS entry file, and `<UApp>` in `app/app.vue`
- Restyle `app/layouts/default.vue`, `app/pages/index.vue`,
  `app/pages/candidates/index.vue`, and `app/pages/candidates/[id].vue`
- A shared `StatusBadge` component with a small, fixed colour map (see Data / contracts)
- Update the Frontend section of `coding-standards.md`, which currently says
  "Plain scoped CSS; no UI library"

## Out of scope

- Server routes (`frontend/server/**`), `app/utils/candidate.ts` logic, and the
  backend. **F-02** (empty `NUXT_SCOUT_API_BASE`) stays a separate `/fix`.
- New pages, actions, filters, sorting, search, or columns. The dashboard stays
  read-only with the same data.
- A dark-mode toggle, custom brand theme, icon sets, or web fonts (see Notes)
- Changing the Nuxt, Vue, or Node versions

## Build loop

- Step review: `feature` - build all steps, then review the whole feature once.
- Checkpoint commits: disabled. `/complete` creates the single feature commit.
- Every npm and build command runs inside `frontend/` under Node 22
  (`fnm exec --using=22 -- <cmd>`), with `NUXT_TELEMETRY_DISABLED=1`.
- Per-step check: `npm run build`. Visual and state checks need the API and
  `npm run dev` (Node 22) running. Per project rules the builder doesn't start
  dev servers, so `/implement` asks you to start them, then checks in Chrome.
- Don't delete `node_modules` while your dev server is running. If a step must,
  say so, so you can restart the dev server afterwards.

## Build steps

- [x] **1. Install and wire Nuxt UI**
  - Re-check `npm view @nuxt/ui version` and read that release's
    `dist/module.json` compatibility. Use it if it accepts the installed Nuxt;
    otherwise stop and report.
  - `npx npm@11 install @nuxt/ui@<exact> --save-exact` (npm 10.x crashes on
    this tree). If npm says a peer such as `tailwindcss` is required, add it
    with the same exact pin. If npm 11 blocks an install script that Nuxt UI's
    tooling needs, report it rather than approving scripts blindly.
  - This install rewrites the lockfile root's `engines`, which resolves
    **F-04**. Mark F-04 `fixed` once the lockfile shows the Node 22 range.
  - `nuxt.config.ts`: `modules: ['@nuxt/ui']`, `css: ['~/assets/css/main.css']`,
    and `ui: { fonts: false }` (keep the system font stack and avoid a
    build-time Google Fonts download).
  - `app/assets/css/main.css`: `@import "tailwindcss";` then `@import "@nuxt/ui";`.
  - `app/app.vue`: wrap `<NuxtLayout>` in `<UApp>`.
  - `app/layouts/default.vue`: remove the global plain CSS and restyle the shell
    (header, nav links Overview / Candidates, constrained-width main) with
    Nuxt UI and Tailwind utility classes. Keep `aria-label="Main"` on the nav.
  - Done when:
    - `npm ci && npm run build` pass
    - every page still renders in the new shell
    - `.output/public` contains no key name (`scoutApiKey`, `X-API-Key`) and no
      key value (compare without printing it)
    - the page HTML loads nothing from `fonts.googleapis.com` or `api.iconify.design`

- [x] **2. Status badge and overview page**
  - `app/components/StatusBadge.vue`: a `UBadge` whose label is the raw status
    (interpolated) and whose colour comes from the map in Data / contracts.
  - `app/pages/index.vue`: a `UCard` with the total. Per-status counts as a
    card grid or a `UTable` (builder's choice), each with its badge and count,
    linking to `/candidates?status=<status>`.
  - States: loading as `USkeleton` plus the "Loading..." text (visible or
    screen-reader-only); empty "No candidates yet"; error as `UAlert` with
    `role="alert"`, "Couldn't load candidates", and a Retry `UButton`.
  - Done when: `npm run build` passes, and in the browser the overview shows
    58 total, new 57 and approved 1, and clicking "approved" opens
    `/candidates?status=approved`.

- [x] **3. Candidates list page**
  - Filters: `UFormField` labels "Status" and "Property type". Status is a
    `USelect` with "All" plus the statuses from counts, keeping the current
    value when it isn't in counts. Property type is a `UInput`. Apply is a
    `UButton` (submit); Enter submits too. The filters stay in the URL query.
    Note `USelect` can't use an empty-string value, so map "All" to a sentinel
    or `undefined` and translate it at the query boundary.
  - Table: `UTable` with the same six columns (Created, Status as a badge,
    Property type, Address with postcode, Scout, Analysed yes/no). The Created
    cell links to the detail page through a cell slot with `NuxtLink`.
  - Paging: Previous/Next `UButton`s, "Rows X-Y", 50 per page, the same
    disabled rules, hidden when page one has no rows.
  - States: loading; empty "No candidates match these filters"; error alert with Retry.
  - Done when: `npm run build` passes, and in the browser:
    - Apply and Enter both filter
    - reload and Back keep the filters
    - Next shows "Rows 51-58" with Next disabled, and Previous goes back
    - "All" clears the status filter
    - the table renders `<th>` header cells (add `scope="col"` through the
      header slot or the column `meta` if Nuxt UI doesn't)
    - the status select and property input each have an accessible name from
      their label (check the elements' computed names or their `aria-labelledby`/`for` wiring)

- [x] **4. Detail page**
  - `app/pages/candidates/[id].vue`: back link, a heading (the address, or
    "Candidate"), and three `UCard` sections: Candidate (status badge, property
    type, scout, notes with line breaks kept, created and updated, id), Listing
    (address, postcode, source, listing status, URL), and Analysis (summary,
    analyst, analysed-at, and the `<pre>` JSON).
  - Keep "No analysis yet" when `analysis` is null.
  - Not found: `UAlert` `role="alert"`, "Candidate not found", and a link back.
    Other errors: alert and Retry. Loading as above.
  - Done when: `npm run build` passes, and in the browser:
    - a candidate with analysis shows the JSON
    - one without analysis shows "No analysis yet"
    - `/candidates/00000000-0000-0000-0000-000000000000` shows "Candidate not found"
    - the `javascript:alert(3)` fixture URL renders as plain text, with no `<a>`

- [x] **5. Error states, dark mode, and standards**
  - With the API stopped (you stop it on request), every page shows its alert
    and Retry instead of crashing, and Retry recovers once the API is back.
  - Load each page once with the browser emulating dark mode (or the OS in dark
    mode): text, badges, and the `<pre>` block stay readable, and there are no
    console errors or hydration warnings.
  - `coding-standards.md` Frontend section: replace "Plain scoped CSS; no UI
    library" with the Nuxt UI rules: Nuxt UI components plus Tailwind utility
    classes, no other UI library, `ui.fonts: false`, no `UIcon` or `icon` props
    without a local icon collection, and status colours only through `StatusBadge`.
    Keep every other Frontend rule.
  - Done when: the checks above pass, and a clean install and build pass under
    Node 22 (`rm -rf node_modules .nuxt .output && npm ci && npm run build`).
    Ask before this, so you can restart your dev server afterwards.

## Files / areas

- `frontend/package.json`, `frontend/package-lock.json`: `@nuxt/ui` exact, plus any required peers
- `frontend/nuxt.config.ts`: `modules`, `css`, `ui.fonts`
- `frontend/app/assets/css/main.css` (new)
- `frontend/app/components/StatusBadge.vue` (new)
- `frontend/app/app.vue`, `frontend/app/layouts/default.vue`, `frontend/app/pages/index.vue`,
  `frontend/app/pages/candidates/index.vue`, `frontend/app/pages/candidates/[id].vue`
- `blueprint/context/coding-standards.md` (Frontend section), and
  `blueprint/context/findings.md` (F-04 marked `fixed`)
- Untouched: `frontend/server/**`, `frontend/app/utils/candidate.ts` (formatters
  reused as-is), `frontend/.env*`, `frontend/tsconfig.json`, `backend/`

## Data / contracts

Unchanged from feature 11:
- server routes and their error mapping
- `useFetch` calls and URL query shapes (`status`, `property_type`, `offset`)
- 50 per page
- UTC timestamps via `formatUtc`
- `isHttpUrl` link rule, with `target="_blank" rel="noopener noreferrer"`
- **no `v-html`** (also not via any component prop that renders HTML)
- `analysis` shown as `<pre>{{ JSON.stringify(analysis, null, 2) }}</pre>`

User-visible copy stays exactly as it is:

| State | Text |
|---|---|
| Loading | `Loading...` |
| Overview empty | `No candidates yet` |
| List empty | `No candidates match these filters` |
| Overview and list error | `Couldn't load candidates` + Retry |
| Detail error | `Couldn't load this candidate` + Retry |
| Detail not found | `Candidate not found` + link back to the list |
| Null analysis | `No analysis yet` |

Status badge (status is free text from the API):

| Status | Badge colour |
|---|---|
| `new` | `info` |
| `approved` | `success` |
| anything else | `neutral` |

## Testing

- No frontend test runner exists, and adding one is out of scope. Checks are
  `npm run build` per step, the clean install and build at the end, and the
  key and external-request greps.
- Browser checks in Chrome against your running API with its 58 candidates:
  every Done-when above, including the `javascript:` fixture, accessible names,
  `<th>` headers, console and hydration, and dark mode.
- The API-down and Retry check needs you to stop and start the API.
- `nuxt build` doesn't type-check, and `vue-tsc` isn't installed.
- Not checked: other browsers, narrow or mobile widths, and the "No candidates
  yet" overview state (it needs an empty database; the code path stays reachable).

## Notes for the AI

- Read the installed `@nuxt/ui` (`node_modules/@nuxt/ui/dist/runtime/components/*.vue.d.ts`)
  for props and slots. v4's `UTable` uses TanStack column definitions (`accessorKey`,
  `header`, `cell`) and `#<column>-cell` slots. Don't rely on v2 or v3 memory.
- Render table cells through slots, or `h()` with `resolveComponent`; never HTML strings.
- `UAlert` may not set `role="alert"`; pass it as an attribute and confirm in the DOM.
- Colour mode follows the system preference by default. Leave it on; there's no toggle.
- Don't use `UIcon` or `icon` props: without a local collection, `@nuxt/icon`
  fetches from the Iconify API at runtime. If a component renders a default icon
  (such as `USelect`'s trailing chevron), check that no network request goes to
  `api.iconify.design`. If one does, override that prop with a text-only or
  CSS alternative.
- Keep a scoped `<style>` only where utilities can't express it (for example `<pre>` overflow).
- The feature-13 spec from before the Nuxt 4 detour is saved as a reference at
  `/private/tmp/claude-501/-Users-shaunthornburgh-Development-scout-api/d1129b25-e6bb-46e9-bfe0-f11c36e7ba79/scratchpad/feature-13-spec-parked.md`.
  This spec supersedes it.
- Never print `frontend/.env`.

## Open questions

Choices I made that you can override. None blocks the build:

- **Badge colours:** `new` is info (blue), `approved` is success (green), and
  everything else is neutral. New statuses show as neutral until they're added
  to the map in `StatusBadge`.
- **No web fonts or icon sets:** system fonts and text-only buttons, so the
  dashboard makes no Google Fonts or Iconify requests. Say if you want Lucide
  icons; that adds `@iconify-json/lucide` as a local dependency.
- **Dark mode follows your OS**, with no toggle.


<!-- blueprint:completion {"schemaVersion":2,"specBytes":12086,"specSha256":"490051c7b256e556ec40c4178fafe5613bf6212ddcb5efae83dee2259423d0b3","branch":"refs/heads/feature/dashboard-styling","head":"f2dfb9212deeacc576f611d666f713a0e5c66016","baseRef":"refs/heads/main","baseCommit":"98aba2e0745fe8131bc63e9fb13b7831778a2be0","sourceTree":"6c141fb56ced60a7947cf5301913820bcd2f5141","landing":"local-merge","absentOptional":[]} -->

## Findings

### 14/F-04 [P3] closed - package-lock.json root engines still records the old Node range

**File:** frontend/package-lock.json:15
**Found:** 2026-12-03 by /audit (scope: current; lens: quality, security, performance, tests; independent review)
**Why it matters:** `package.json` now declares `engines.node` as `^22.22.3 || ^24.15.0 || >=26.0.0`, but the lockfile's root package entry (`packages[""].engines`) still says `^20.19.0 || >=22.12.0`. The spec asks for a regenerated lockfile, and the engines field was evidently edited after the install. `npm ci` and the build still pass because npm doesn't validate the root engines against the lock, so there is no runtime effect, but the lock is out of sync with its manifest and the next `npm install` will rewrite it as unrelated churn (likely inside feature 14's diff).
**Suggested fix:** Under Node 22 in `frontend/`, run `npx npm@11 install --package-lock-only` and commit the one-line lockfile change. Current requirement lost: None.
**Resolution:** Fixed in feature 14: installing `@nuxt/ui` with npm 11 rewrote the lockfile root, which now records `engines.node` `^22.22.3 || ^24.15.0 || >=26.0.0`, matching `package.json`. Awaiting `/audit` to close. Closed 2026-12-03 by the independent review of f2dfb92: at that commit `packages[""].engines.node` in `frontend/package-lock.json` equals `package.json` `engines.node`, the root dependencies match the manifest, `npm ls` reports a clean tree, and the change introduced no new defect.

## Independent review

**Status:** passed
**Target commit:** f2dfb9212deeacc576f611d666f713a0e5c66016
**Base commit:** 98aba2e0745fe8131bc63e9fb13b7831778a2be0
**Base ref:** main
**Spec hash:** 490051c7b256e556ec40c4178fafe5613bf6212ddcb5efae83dee2259423d0b3
**Prepared by:** claude
**Builder model:** claude-opus-5-5
**Requested reviewer:** claude
**Requested model:** claude-opus-5-5
**Requested execution:** automatic
**Requested at:** 2026-12-03T21:16:24Z
**Workflow:** regular
**Check required:** no
**Reviewer adapter:** claude
**Reviewer model:** claude-opus-5-5
**Reviewer context:** fresh subagent
**Actual execution:** automatic
**Reviewed at:** 2026-12-03T21:18:45Z
**Scope:** current
**Lenses:** quality, security, performance, tests
**Verdict:** passed
**Check result:** not-required

### Handoff

Review the active spec and the complete `98aba2e0745fe8131bc63e9fb13b7831778a2be0..f2dfb9212deeacc576f611d666f713a0e5c66016` delta in a fresh
session or isolated subagent without the builder conversation. Run all Audit lenses from scratch.
Run Check when required above. Do not edit product code, accept findings, or
reuse the existing findings as the review scope.

### Commands

- `git rev-parse HEAD`, `git merge-base main HEAD`, `shasum -a 256 blueprint/context/current-feature.md`, `git status --porcelain`: pass (target, base and spec hash match; only review.md differs)
- `git diff 98aba2e..f2dfb92` (all 13 files; lockfile through node queries): pass
- `NUXT_TELEMETRY_DISABLED=1 fnm exec --using=22 -- npm run build` (in `frontend/`): pass
- `fnm exec --using=22 -- npm ls --depth=0`, `npm ls tailwindcss`, `npm ls --all` (scanned for invalid, missing, or extraneous packages): pass
- Node queries of `package-lock.json` (root engines and deps, install scripts, resolved hosts, integrity): pass
- `rg` over `.output` (key names, Google Fonts, Iconify) and `app/` (`v-html`, `UIcon`, `icon` props): pass
- Key-value comparison against `.output/public` (needs `frontend/.env`): unavailable (reading `.env` was denied)
- Browser and runtime checks: unavailable (no live server in the reviewer session)

### Evidence

- No `v-html` or `innerHTML` in `frontend/app`. `UAlert` renders `title`/`description` through `{{ }}` (`@nuxt/ui` Alert.vue). `UBadge` text comes from the `StatusBadge` interpolation. Every `UTable` cell is rendered through a slot. The `isHttpUrl` link keeps `target="_blank" rel="noopener noreferrer"`.
- `UAlert` has no `inheritAttrs: false`, so `role="alert"` reaches the root element. `UTable` emits `<th scope="col">` (Table.vue:467-471). `UFormField` renders `<Label :for="id">`, and both `USelect`'s trigger and `UInput` bind that `id`.
- No `UIcon` or `icon` props in the app. `USelect`'s `#trailing` and `#item` slots replace both default icons (chevron and check indicator), and no other component used here renders an icon by default.
- Build: no key names and no Google Fonts URLs in `.output`. `api.iconify.design` appears only as the `@nuxt/icon` client config string. `/api/_nuxt_icon/:collection` is registered, with no bundled collections (F-05).
- User-visible copy matches the base strings exactly. Paging, query shape, `ALL` sentinel translation, and the out-of-counts status option keep the feature-11 behaviour.
- Lockfile: `@nuxt/ui` 4.13.1 exact. Root `engines.node` matches `package.json` (F-04 closed). All `resolved` URLs point to registry.npmjs.org. The 7 entries without integrity hashes are all `inBundle`. Packages with install scripts: esbuild, fsevents, vue-demi.
- `coding-standards.md` Frontend section matches spec step 5. No frontend test runner exists, and the spec puts adding one out of scope. Backend is untouched.

### Findings

- F-04 [P3] closed (lockfile root engines now match package.json)
- F-05 [P2] open - @nuxt/icon server endpoint stays live and proxies any collection to Iconify (frontend/nuxt.config.ts:5)
- F-06 [P3] open - main.css imports tailwindcss but package.json does not declare it (frontend/app/assets/css/main.css:1)

### Remaining risk

- The key-value grep of `.output/public` against `NUXT_SCOUT_API_KEY` could not run because reading `frontend/.env` was denied. Only the key-name grep passed.
- Browser checks were not run by this reviewer: computed accessible names for the select and input, `<th>` and `role="alert"` in the live DOM, no network requests to Iconify or Google Fonts, dark-mode readability, console and hydration warnings, the `javascript:` fixture, paging, the Back and reload filters, and API-down Retry.
- The `USelect` `#item` override drops `SelectItemText`, so each option's `aria-labelledby` points to an id that does not exist. Browsers should fall back to the option's text content, but this has not been checked in an accessibility tree.
- Client bundle size: 866 kB (243 kB gzip) after the change. It was not compared with the base build.
- No frontend test runner is configured, so there is no automated regression coverage for the restyled pages (out of scope per the spec).

## Try it now

Run or do:

With the API and `npm run dev` (Node 22) running, open http://localhost:3000/ and click the **approved** card.

Expected:

The overview shows a "58 candidates in total." card and status cards for **new** (blue badge, 57) and **approved** (green badge, 1). The click opens `/candidates` filtered to one row in a styled table, with the Status select showing "approved".

This proves:

The Nuxt UI restyle renders the live counts and status badges, and the overview's status cards still open the filtered list.
