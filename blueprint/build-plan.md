# Build Plan

Ordered feature list. Shipped features are checked; the next unchecked item is
what `/feature` picks up. Keep completed items checked, append new features as
the project grows, and do not renumber completed features.

## Your features

- [x] 1. **Health check** - `GET /health` returns service status
- [x] 2. **API-key auth** - `X-API-Key` header required on all data routes
- [x] 3. **Outcodes API** - list, create, get, and patch target outcodes
- [x] 4. **Sources API** - list (filtered, priority-ordered), create, get, and patch sources
- [x] 5. **Seen listings API** - check by URL, upsert by URL, list with filters and paging, patch
- [x] 6. **Source seeding** - idempotent seed of portals, auctions, and receivers from CSV
- [x] 7. **Local Docker stack** - Compose with Postgres, entrypoint that migrates and seeds
- [x] 8. **AWS deploy** - push-to-main deploy to ECS Express Mode via GitHub Actions
- [x] 9. **Candidates / deals API** - create candidate (UUID), list by status/type, write analysis, patch status so scouts → analysts → marketplace can flow automatically
- [x] 10. **Test suite** - pytest setup with tests for URL upsert/dedupe, API-key auth, filters, and the new candidates endpoints
- [x] 11. **Candidates dashboard** - Nuxt 3 frontend in `frontend/` directory: status counts overview, filterable candidates list, detail page with analysis. Calls the existing `/candidates` API.
- [x] 12. **Restructure monorepo** - Move the existing FastAPI backend into a `backend/` directory. Update all paths: Dockerfile, entrypoint, docker-compose.yml, GitHub Actions, AGENTS.md, alembic, scripts, and any imports. Frontend stays in `frontend/`.
- [x] 13. **Upgrade dashboard to Nuxt 4** - Upgrade `frontend/` from Nuxt 3.21 to the current Nuxt 4 release, adopting the Nuxt 4 `app/` directory layout, with no behaviour change to pages or server routes.
- [ ] 14. **Dashboard styling** - Restyle the Nuxt candidates dashboard using Nuxt UI v4. Add the @nuxt/ui module. Update the overview, list, and detail pages to use Nuxt UI components (cards, tables, badges, buttons, etc.) so it looks like a proper internal tool.