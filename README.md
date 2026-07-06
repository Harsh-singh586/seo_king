# SEO King

SEO King is a local-only SEO, AEO (answer engine optimization), and GEO (generative engine optimization) command center. Point it at a business and a domain, crawl the site, and it builds a technical audit, a content/answer/entity/FAQ quality analysis, a topic/keyword gap map, a prioritized opportunity board, and a 30-day execution plan — then helps you actually write and ship the content those opportunities call for.

![SEO King dashboard](assets/dashboard-screenshot.png)

## Why this exists

Most SEO tooling is either a paid SaaS platform built for agencies, or a pile of disconnected point tools (a crawler, a rank tracker, an AI writer) that don't share context. SEO King is the opposite bet: a single local app, for one person managing one or a few real businesses, where every piece — the crawl data, the audit findings, the content gaps, the generated articles — lives in one place and feeds the next step.

It's intentionally **not** a product: no accounts, no billing, no multi-tenant anything. Everything runs on your machine against a local SQLite database.

## What it actually does

- **Crawl a domain** with configurable page/depth limits, extracting titles, meta tags, headings, canonical URLs, robots directives, JSON-LD schema, internal/external links, and image alt-text coverage.
- **Technical SEO audit** — indexability, canonical, title/meta-description length and duplication, broken/orphan link detection, slow response time, missing/multiple H1s, missing alt text — each finding scored with evidence and a specific fix.
- **AI crawler & search-bot access checks** — per-bot robots.txt analysis (Googlebot, Bingbot, Google-Extended, GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, PerplexityBot), since blocking one doesn't mean you're blocking another.
- **LLM-graded content quality**, one page at a time: page purpose/search intent classification, direct-answer readiness (AEO), FAQ coverage against the questions a real visitor would ask, entity/topic clarity against your declared services and locations, and evidence/citation strength — all judged by an LLM call per page rather than keyword heuristics, so a Terms of Service page doesn't score as a "strong direct answer."
- **Topic & question gap mapping** — zero-coverage topics, under-covered entities, recurring unanswered questions, and missing audience-specific landing pages (e.g. "website design for salons" when you already rank for "website design").
- **Opportunity board & task queue** — every finding and gap becomes a prioritized task (impact/effort/category) on a local Kanban board, rolled into an automatically generated 30-day execution plan.
- **Content Brief Studio** — turns an opportunity into a full brief: outline, questions to answer, entities to include, AEO answer-block guidance, schema recommendations, internal link suggestions.
- **AI article generation** (E-E-A-T guided) — generates a full, ready-to-edit article from a brief via OpenAI, grounded only in your project's real "Verified Facts" (so it never invents pricing, timelines, or credentials), plus auto-generated meta title/description and FAQPage/Service JSON-LD schema parsed from the real article content. Draft → reviewed → published status workflow.
- **Knowledge graph** — pages, topics, entities, and tasks visualized as an interactive local graph.
- **Google Search Console integration** — OAuth-connect a property and surface real "striking distance" keywords (ranking position 11–20) as quick-win opportunities, plus on-demand blog title suggestions. Requires your own Google Cloud OAuth client credentials in `.env`.
- **llms.txt generation** — a curated index of your most citation-worthy pages, following the emerging convention for AI-engine discovery.
- **Reports & exports** — a full Markdown/HTML export per project including every audit finding, every per-page analysis, full topic gaps, the full task board and 30-day plan, GSC keywords, and every generated article's complete text, meta tags, and schema markup — not just an on-screen summary.

## Local-only by design

- No authentication, billing, or team permissions.
- Data lives in a local SQLite database (`data/seo_king.db`).
- Secrets (OpenAI key, Google OAuth credentials) live in a local `.env` file and are never committed.
- External APIs (OpenAI, Google Search Console) are optional — the crawler, audit, and topic-gap features work with zero API keys configured.

## Setup

**Prerequisites:** Node.js, Python 3.10+, and a Python virtual environment at `.venv/` in the repo root.

1. Install frontend dependencies:
   ```sh
   npm install
   ```
2. Install backend dependencies into the existing virtual environment:
   ```sh
   .venv/bin/python -m pip install -r services/api/requirements.txt
   ```
3. Create a `.env` file in the repo root (all keys optional except where noted):
   ```sh
   # Required for content-quality analysis (LLM-graded Content Intent, Answer
   # Readiness, FAQ Coverage, Entity Clarity) and AI article generation.
   OPENAI_API_KEY=sk-...

   # Optional - only needed to connect Google Search Console.
   GOOGLE_OAUTH_CLIENT_ID=...
   GOOGLE_OAUTH_CLIENT_SECRET=...
   ```
4. Run the API (from the repo root):
   ```sh
   npm run dev:api
   ```
5. Run the web UI, in a separate terminal:
   ```sh
   npm run dev:web
   ```

Default local URLs:

- Web UI: `http://127.0.0.1:5173`
- API: `http://127.0.0.1:8001`

Other useful scripts: `npm run build:web` (production frontend build), `npm run typecheck:web` (TypeScript check).

## Architecture

- **Frontend:** Vite + React + TypeScript (`apps/web`), single-page app, no router.
- **Backend:** Python FastAPI (`services/api/seo_king_api`), one process per environment, SQLite for storage.
- **Crawler:** custom HTTP crawler (`crawler.py`) with an `HTMLParser`-based extractor — no headless browser.
- **LLM integration:** a shared OpenAI chat-completions client (`openai_client.py`) used for content-quality analysis, article generation, title/topic ideation, and meta-tag generation.
- **Knowledge graph:** Graphify output in `graphify-out/` (local-only, gitignored) for codebase exploration during development — unrelated to the in-app SEO knowledge graph feature.

## Project status

Most of the core loop described above is built and working end-to-end: intake → crawl → audit → LLM content analysis → topic gaps → opportunities/tasks → execution plan → content briefs → AI article generation → reports. The full epic-by-epic breakdown lives in `docs/JIRA_TRACKER.md` locally (not committed — see below).

### Backlog / not yet built

- **Backlink and authority radar** — parked pending a decision to budget for a paid link-index API (Ahrefs/Semrush/DataForSEO); a self-hosted Common Crawl pipeline was evaluated and rejected as disproportionate infra for this app's local-only scope.
- **Keyword research (search volume, difficulty) via a paid third-party API** (DataForSEO/Ahrefs/Semrush/SE Ranking) — distinct from the existing free, GSC-derived striking-distance keywords, which only cover queries the site already ranks for.
- **Request indexing via Search Console's URL Inspection API** — submit newly published URLs directly from the app.
- **Export content briefs to Obsidian-compatible notes.**
- **Integrate Graphify output into the in-app knowledge graph** (currently two separate graphs: Graphify for codebase exploration, and the in-app page/topic/entity/task graph).
- PDF exports, screenshot-based page audits, and a browser extension for live page capture remain unscoped ideas, not committed to.

## Further reading

- [SEO, AEO, and GEO research notes](README_RESEARCH.md) — the underlying research this project's feature set is based on.

## Local project docs (not committed)

This repo keeps working docs locally but out of version control (see `.gitignore`): a Jira-style tracker, architecture decision records, and a running decision log. If you're contributing, check `docs/JIRA_TRACKER.md` for current epic status before starting work — it's regenerated/maintained locally, not shared via git.
