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
