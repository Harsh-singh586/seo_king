# SEO King

SEO King is a local-only SEO, AEO, and GEO command center for researching, auditing, planning, and executing search visibility work for a business or website.

The project is intended for personal use. It does not need authentication, billing, multi-tenant accounts, or hosted SaaS infrastructure. The priority is a powerful local workflow with transparent data, inspectable outputs, and a web UI for exploring the whole SEO system.

## Goal

Build a local SEO machine that can take a business and website from raw input to a prioritized execution plan.

The system should help answer:

- What is wrong with this website technically?
- What pages, topics, and entities does the business need to own?
- What content should be created or refreshed?
- What direct answers should exist for AEO and AI search surfaces?
- What backlink and authority opportunities are available?
- What should be worked on next?

## Product Scope

SEO King should cover the full SEO workflow from discovery to execution:

- business and website intake
- website crawling and technical SEO audits
- page inventory and content quality analysis
- keyword, topic, intent, and entity mapping
- AEO and GEO readiness analysis
- backlink and citation opportunity discovery
- authoritative content brief generation
- internal linking recommendations
- schema and structured data recommendations
- prioritized SEO task planning
- local report and Obsidian export
- visual exploration through a local web UI

## Local-Only Assumptions

This is not a public SaaS app.

- No user authentication.
- No billing.
- No team permissions.
- No hosted account system.
- Data can live locally.
- Secrets can be stored in a local `.env`.
- Reports, crawl data, graph files, and notes can be written to the local filesystem.
- External APIs can be optional and configured only when needed.

## Core UI Vision

The web UI should feel like an SEO command center, not a landing page.

Planned views:

- Dashboard: current SEO health, opportunities, issues, and next actions.
- Audit Report: technical, content, schema, internal linking, and AEO/GEO findings.
- Website Crawl Map: page inventory, internal links, orphan pages, weak pages, and important URLs.
- SEO Knowledge Graph: pages, keywords, topics, entities, competitors, backlinks, locations, authors, and tasks.
- Opportunity Board: prioritized technical fixes, content tasks, schema tasks, backlink tasks, and refresh tasks.
- Content Studio: SERP-aware briefs, outlines, AEO answer blocks, schema suggestions, internal links, and drafts.
- Backlink Radar: competitor link gaps, citation opportunities, outreach targets, and authority-building tasks.
- Reports and Exports: local Markdown, HTML, Obsidian, and graph outputs.

## MVP Scope

The first useful version should focus on a small but complete loop:

1. Add a business/project with domain, description, locations, services, and competitors.
2. Crawl the website and build a page inventory.
3. Run a technical and content audit.
4. Generate an SEO opportunity map.
5. Visualize pages, topics, entities, and tasks in the web UI.
6. Generate a prioritized 30-day execution plan.
7. Generate content briefs for the highest-value opportunities.
8. Export findings to local files and Obsidian.

## Out of Scope for Now

- Multi-user SaaS features.
- Payment flows.
- Public deployment.
- Client-facing portals.
- Fully automated publishing without review.
- Large-scale enterprise crawling.

## Suggested Architecture

- Frontend: Vite with React and TypeScript.
- Backend: Python FastAPI.
- Database: SQLite for local project data.
- Crawler: Playwright and/or HTTP crawler with content extraction.
- Extraction: BeautifulSoup, readability, trafilatura, or similar tools.
- Graph visualization: React Flow, Cytoscape.js, or a similar graph UI library.
- Jobs: simple local worker first, queue system later if needed.
- LLM providers: local `.env` configuration with provider abstraction.
- Knowledge graph: Graphify outputs in `graphify-out/`.
- Notes: Obsidian export for local knowledge management.

## Development

Install frontend dependencies:

```sh
npm install
```

Install backend dependencies in the existing project virtual environment:

```sh
.venv/bin/python -m pip install -r services/api/requirements.txt
```

Run the API:

```sh
.venv/bin/uvicorn seo_king_api.main:app --app-dir services/api --reload
```

Run the web UI:

```sh
npm run dev:web
```

Default local URLs:

- API: `http://127.0.0.1:8001`
- Web UI: `http://127.0.0.1:5173`

## Data Model Concepts

Primary objects:

- Project
- Business
- Website
- Page
- Crawl
- AuditFinding
- Keyword
- Topic
- Entity
- Competitor
- BacklinkOpportunity
- ContentBrief
- Task
- Report

Graph relationships:

- page targets keyword
- page covers topic
- page mentions entity
- page links to page
- topic supports service
- competitor ranks for keyword
- backlink points to page
- task improves page
- brief creates or refreshes page

## Graphify and Obsidian

Graphify is installed in the project virtual environment.

Use:

```sh
source .venv/bin/activate
graphify --help
```

Or without activating:

```sh
.venv/bin/graphify --help
```

Generated Graphify outputs live in:

```text
graphify-out/
```

The generated Obsidian vault lives in:

```text
graphify-out/obsidian/
```

## Current Status

The repository is initialized with:

- Graphify project integration for Codex
- a local Python virtual environment
- Graphify installed as `graphifyy`
- initial Graphify outputs
- a temporary `graphify_seed.py` file so the empty codebase can be indexed

The seed file can be removed after real application code exists.

## Planning

- [Jira-style tracker](docs/JIRA_TRACKER.md)
- [Stack decision](docs/STACK_DECISION.md)
- [Crawler decision](docs/CRAWLER_DECISION.md)
- [SEO, AEO, and GEO research notes](README_RESEARCH.md)
