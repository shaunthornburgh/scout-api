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

### F-04 [P3] open - package-lock.json root engines still records the old Node range

**File:** frontend/package-lock.json:15
**Found:** 2026-12-03 by /audit (scope: current; lens: quality, security, performance, tests; independent review)
**Why it matters:** `package.json` now declares `engines.node` as `^22.22.3 || ^24.15.0 || >=26.0.0`, but the lockfile's root package entry (`packages[""].engines`) still says `^20.19.0 || >=22.12.0`. The spec asks for a regenerated lockfile, and the engines field was evidently edited after the install. `npm ci` and the build still pass because npm doesn't validate the root engines against the lock, so there is no runtime effect, but the lock is out of sync with its manifest and the next `npm install` will rewrite it as unrelated churn (likely inside feature 14's diff).
**Suggested fix:** Under Node 22 in `frontend/`, run `npx npm@11 install --package-lock-only` and commit the one-line lockfile change. Current requirement lost: None.
**Resolution:**
