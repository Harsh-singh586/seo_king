# Stack Decision

Status: accepted

Issue: SEO-11

## Decision

SEO King will start as a local-only web application with:

- Frontend: Vite, React, TypeScript
- Backend: Python, FastAPI
- Database: SQLite
- Crawler: Python HTTP crawler first, Playwright later for JavaScript-heavy sites
- Graph visualization: React Flow or Cytoscape.js after the first page inventory exists
- Local data directory: `data/`
- API service directory: `services/api/`
- Web app directory: `apps/web/`

## Rationale

This stack is fast to build locally, easy to inspect, and does not require authentication, hosted services, or multi-tenant infrastructure.

SQLite is enough for the MVP because the app is local-only and project data can live on disk. FastAPI keeps crawler, extraction, and audit code close to the Python SEO tooling ecosystem. Vite keeps the frontend small and quick while still supporting a polished command-center UI.

## Initial Repo Layout

```text
seo_king/
  apps/
    web/
  services/
    api/
  data/
    projects/
    exports/
  docs/
  graphify-out/
```

## Revisit Later

- Move from SQLite to Postgres only if local data volume or graph querying requires it.
- Add Redis or another queue only if crawl/audit jobs become hard to manage in-process.
- Add Playwright once the simple crawler reveals JavaScript rendering gaps.
