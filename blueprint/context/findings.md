# Findings

> **Generated file.** The findings ledger: review findings raised by `/audit`
> against the work in progress, each with a durable ID, severity (P0-P3), and
> status. `/implement` marks repaired findings `fixed`, a later `/audit` pass
> moves them to `closed`, and `/complete` refuses to land while any P0 or P1
> finding is `open` or `fixed`, then archives resolved findings with the work
> and resets this file.

### F-01 [P3] open - Build plan gains feature 11 outside this feature's declared scope

**File:** blueprint/build-plan.md:19
**Found:** 2026-12-03 by /audit (scope: current; lens: quality; independent review)
**Why it matters:** The test-suite delta adds a new build-plan entry (11, Candidates dashboard, Nuxt 3 frontend) that the spec's Files / areas does not list. The spec's own Open questions say the project plan says "No UI" and must be updated and `/overview` re-run before feature 11, so the plan now records a feature that contradicts the current project overview, inside an unrelated feature's commit.
**Suggested fix:** Either add `blueprint/build-plan.md` to the spec's Files / areas with a note that item 11 is a placeholder pending the overview update, or move the line into its own planning change. No app behaviour is affected; current requirement lost by removing it: None.
**Resolution:**

### F-02 [P2] open - Empty NUXT_SCOUT_API_BASE makes the proxy call the dashboard itself

**File:** frontend/server/utils/scoutApi.ts:27
**Found:** 2026-12-03 by /audit (scope: current; lens: quality, security, performance, tests; independent review)
**Why it matters:** `runtimeConfig.scoutApiBase` defaults to `''` (frontend/nuxt.config.ts:7). ofetch skips a falsy `baseURL`, and Nitro's server-side `$fetch` sends any path starting with `/` to its own handler (`localFetch` in nitropack/dist/runtime/internal/app.mjs:101-110). So when `frontend/.env` is missing or the variable is unset, `scoutGet(event, '/candidates')` requests the dashboard's own `/candidates` SSR page instead of failing. The list route then returns that HTML with a 200, so the page renders a string as rows and crashes on `row.listing`. The counts route never sees a page shorter than 1000 rows, so it loops over repeated self-renders, and each render calls the same routes again. The contract says upstream failures become a 502 `Scout API unavailable`. This only happens when the config is wrong, but it fails as a hang or crash rather than the documented error. Found by reading the code; not reproduced at runtime.
**Suggested fix:** In `scoutGet`, call `failWith(502, UNAVAILABLE)` and log a "NUXT_SCOUT_API_BASE not set" message when `scoutApiBase` is empty or not an absolute `http(s)://` URL. Current requirement lost: None.
**Resolution:**

### F-03 [P3] open - coding-standards keeps root-relative backend paths behind a section note instead of prefixing them

**File:** blueprint/context/coding-standards.md:15
**Found:** 2026-12-03 by /audit (scope: current; lens: quality, security, performance, tests; independent review)
**Why it matters:** Spec step 5 says to prefix the backend layout paths (`app/`, `scripts/`, `alembic/versions/`, `tests/`, `tests/conftest.py`, `requirements*.txt`) with `backend/`, and its Done-when is that `grep -n` finds no root-relative reference to a moved path. The checkpoint instead adds one note ("every path in this section and in Testing below is relative to `backend/`") and leaves lines 18-27 and 75-82 root-relative, while lines 11 and 53 were prefixed. The meaning is clear to a careful reader, but the literal Done-when grep still matches, and an agent reading only the Testing section (line 69 onward) can miss the note that sits 50 lines above it. Documentation only; no runtime effect.
**Suggested fix:** Either prefix the remaining paths with `backend/` as the spec says, or record in the spec that a section-level note was chosen instead. Current requirement lost: None.
**Resolution:**

### F-05 [P2] open - @nuxt/icon server endpoint stays live and proxies any collection to Iconify

**File:** frontend/nuxt.config.ts:5
**Found:** 2026-12-03 by /audit (scope: current; lens: quality, security, performance, tests; independent review)
**Why it matters:** `@nuxt/ui` installs `@nuxt/icon` with its defaults (`provider: 'server'`, `fallbackToApi: true`). The production build logs "Nuxt Icon server bundle mode is set to local", but with no local icon collection installed `collections` is empty in `.output/server/chunks/nitro/nitro.mjs:5945`. The unauthenticated route `/api/_nuxt_icon/:collection` is still registered (nitro.mjs:6009). For every collection name it fetches `https://api.iconify.design/<collection>.json?icons=...` from the dashboard server, and it caches each distinct `collection + icons` key for a week with SWR (nitro.mjs:5948-5993). No rendered component uses an icon, and the page HTML makes no Iconify request, so this checkpoint meets the spec's Done-when. But anyone who can reach the dashboard can make it send outbound requests to Iconify and fill its cache with keys they choose. The spec and the coding standards also say icons must not come from Iconify. The browser bundle also ships `fallbackToApi: true` with the Iconify endpoint, so a future accidental `icon` prop would fetch from Iconify directly. The dashboard is local-only today, so this has little impact now, but it has to be fixed before hosting.
**Suggested fix:** In `nuxt.config.ts`, add `icon: { provider: 'none', fallbackToApi: false }`, rebuild, and confirm `/api/_nuxt_icon` is no longer in the Nitro route table. Current requirement lost: None. No icons are rendered, and the standards already forbid `UIcon` and `icon` props.
**Resolution:**

### F-06 [P3] open - main.css imports tailwindcss but package.json does not declare it

**File:** frontend/app/assets/css/main.css:1
**Found:** 2026-12-03 by /audit (scope: current; lens: quality, security, performance, tests; independent review)
**Why it matters:** `main.css` imports `tailwindcss` directly, but `package.json` declares only `@nuxt/ui`. `tailwindcss@4.3.5` resolves only because npm hoists it as both a dependency and a peer of `@nuxt/ui` (`^4`). So the app relies on a transitive package that is not pinned. A later `@nuxt/ui` upgrade could change the Tailwind major version, or move it under a nested path, without any change to this project's manifest. Step 1 of the spec asked for any required peer such as `tailwindcss` to be added with an exact pin. npm installed the peer automatically without asking, so the builder was never prompted to add it.
**Suggested fix:** Under Node 22 in `frontend/`, run `npx npm@11 install tailwindcss@4.3.5 --save-exact`. This adds one manifest line, and the lockfile should not change beyond the root entry. Current requirement lost: None.
**Resolution:**
