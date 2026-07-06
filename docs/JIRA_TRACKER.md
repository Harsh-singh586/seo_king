# SEO King Jira-Style Tracker

This tracker is a local, Jira-inspired planning board for SEO King. It uses stable issue keys, epics, priorities, statuses, and acceptance criteria without requiring a hosted Jira account.

## Workflow

Statuses:

- Backlog: captured but not ready to build.
- Ready: scoped enough to implement.
- In Progress: actively being worked on.
- Review: implemented and awaiting verification.
- Done: accepted.

Priorities:

- P0: foundational or blocking.
- P1: core MVP.
- P2: important after MVP.
- P3: polish or future enhancement.

Issue types:

- Epic
- Story
- Task
- Spike

## Board Summary

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-1 | Epic | Local app foundation | P0 | Done |
| SEO-2 | Epic | Business and project intake | P0 | Done |
| SEO-3 | Epic | Website crawler and page inventory | P0 | Done |
| SEO-4 | Epic | Technical SEO audit engine | P1 | Done |
| SEO-5 | Epic | Content quality, AEO, and GEO analysis | P1 | Done |
| SEO-6 | Epic | SEO knowledge graph and visualization | P1 | In Progress |
| SEO-7 | Epic | Opportunity planning and task queue | P1 | Done |
| SEO-8 | Epic | Content brief studio | P1 | Done |
| SEO-9 | Epic | Backlink and authority radar | P2 | Backlog |
| SEO-10 | Epic | Reports, exports, and Obsidian workflow | P2 | In Progress |
| SEO-11 | Epic | AI article generation (E-E-A-T guided) | P2 | Done |
| SEO-12 | Epic | Quick-win topic discovery (Search Console) and title generation | P2 | Done |
| SEO-13 | Epic | Content architecture gaps (audience landing pages, funnel topic ideation) | P2 | Done |

## MVP Epics and Stories

### SEO-1: Local App Foundation

Build the local-only application shell: frontend, backend, database, settings, and development workflow.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-11 | Task | Choose final MVP stack and repo layout | P0 | Done |
| SEO-12 | Story | Scaffold local web UI | P0 | Done |
| SEO-13 | Story | Scaffold local API service | P0 | Done |
| SEO-14 | Story | Add SQLite project database | P0 | Done |
| SEO-15 | Task | Add local `.env` settings loader | P0 | Done |
| SEO-16 | Task | Add developer run scripts | P1 | Done |
| SEO-17 | Story | Add project switcher to scope dashboard views to one project | P2 | Done |
| SEO-18 | Story | Redesign dashboard visual system (cards, sidebar, score/opportunity styling) | P2 | Done |

Acceptance criteria:

- App runs locally without auth.
- Frontend and backend can be started from documented commands.
- SQLite database is created locally.
- Secrets remain local and are not committed.
- Project can store and retrieve at least one SEO project.
- With more than one saved project, every dashboard tab (Dashboard/Audit/Graph/Reports) scopes
  its metrics and content to a single project chosen via a project-switcher navbar, instead of
  aggregating across every saved project - a dedicated Projects tab still manages/lists all of them.
- The dashboard's visual system (sidebar, metric cards, score breakdown, audit finding tags,
  opportunity impact/effort badges) follows a shared light theme with color-coded severity/impact
  and health-status indicators, based on a redesign prototype the user supplied
  (`seo-king-dashboard-redesign.html`).

SEO-17/SEO-18 implementation notes: `SEO-17` added `selectedProjectId` state and a
`project-switcher` navbar shown on every tab except Projects; `visibleProjects` scopes the
existing per-project card rendering to just the selected project instead of mapping over all
projects, so no new rendering logic was needed for the metrics/findings/opportunities views
themselves - only the input list changed. `SEO-18` is CSS-plus-minimal-JSX: a design-token layer
(`:root` custom properties for color/radius/shadow) replaced ~150 scattered hex literals across
`styles.css`; three presentational-only JSX additions were needed since they render values that
don't exist as CSS-derivable state - a `metric-dot` colored by score/status tier
(`scoreTier`/`crawlStatusTier` helpers), category-score bars (`width: score%` from the same
`category_scores` data previously shown as flat text chips), and a `project-columns` two-column
grid splitting the project overview/findings (left) from the score breakdown (right). No fetch,
state shape, or business logic changed.

### SEO-2: Business and Project Intake

Capture the core context needed to audit and plan SEO work.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-21 | Story | Create project intake form | P0 | Done |
| SEO-22 | Story | Store business profile | P0 | Done |
| SEO-23 | Story | Store target locations and services | P0 | Done |
| SEO-24 | Story | Store competitor domains | P1 | Done |
| SEO-25 | Task | Define project data validation rules | P1 | Done |

Acceptance criteria:

- User can enter domain, business description, target locations, services/products, and competitors.
- Intake data persists locally.
- Project detail page shows saved business context.
- No auth is required.

### SEO-3: Website Crawler and Page Inventory

Crawl a website and create a structured inventory of pages, links, and metadata.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-31 | Spike | Evaluate crawler approach: HTTP crawler vs Playwright | P0 | Done |
| SEO-32 | Story | Crawl a domain with depth and page limits | P0 | Done |
| SEO-33 | Story | Extract title, description, headings, canonical, robots, schema, and links | P0 | Done |
| SEO-34 | Story | Store crawl runs and page snapshots | P0 | Done |
| SEO-35 | Story | Build page inventory UI | P1 | Done |
| SEO-36 | Task | Respect robots.txt by default | P1 | Done |
| SEO-37 | Story | Flag pages likely requiring JavaScript rendering | P1 | Done |
| SEO-38 | Story | Detect pricing, years-in-business, and credential facts from crawled pages | P1 | Done |

Acceptance criteria:

- User can run a crawl for a saved project.
- Crawl stores page URL, status code, metadata, headings, internal links, external links, and extracted text.
- Detected facts (pricing, years in business, credentials) are surfaced as review-before-adding
  candidates - never auto-written into a project's Verified Facts, since a misdetected or stale
  price treated as ground truth would be worse than no fact at all.
- Crawl has configurable page limit and depth.
- UI lists crawled pages with basic filters.
- Pages with SPA framework fingerprints (near-empty body, bundled `<script>` tags) and very low extracted word count are flagged as "may require JavaScript rendering" rather than reported as plain thin content.

### SEO-4: Technical SEO Audit Engine

Analyze crawled pages for technical SEO, crawlability, and indexability issues.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-41 | Story | Implement indexability checks | P1 | Done |
| SEO-42 | Story | Implement title and meta description checks | P1 | Done |
| SEO-43 | Story | Implement canonical checks | P1 | Done |
| SEO-44 | Story | Implement internal link and orphan page checks | P1 | Done |
| SEO-45 | Story | Implement broken link checks | P1 | Done |
| SEO-46 | Task | Add audit scoring model with evidence | P1 | Done |
| SEO-47 | Story | Detect major search engine bots blocked by robots.txt | P0 | Done |
| SEO-48 | Story | Flag slow server response time, missing/multiple H1, and missing image alt text | P2 | Done |

Acceptance criteria:

- Audit findings include severity, evidence, affected URL, and suggested fix.
- System distinguishes crawlability and indexability.
- Findings are grouped by category and page.
- Scores are explainable, not opaque.
- robots.txt access is checked per-bot (at minimum `Googlebot`, `Google-Extended`, `Bingbot`) rather than a single pass/fail - allowing one bot must never be assumed to allow another. A blocked `Googlebot`/`Bingbot` is a critical finding, distinct in severity from an AI-training-bot block.
- Slow server response (`fetch_duration_ms`, already captured per page during crawl but never
  turned into a finding), missing/multiple H1 tags, and images missing alt text are each flagged
  as findings - surfaced from the "seo-strategy-guide.md" review (2026-07-04): the underlying data
  already exists in `crawl_pages`, it was just never turned into audit findings.

SEO-48 implementation notes: new `analyze_page_health()` in `audit.py` under a new `page_health`
category (the existing category scoring in `scoring.py` is category-agnostic, so this needed no
scoring changes). Slow response uses two thresholds (medium >=3000ms, high >=6000ms). Missing/
multiple H1 counts `h1`-level entries already present in `headings_json`. Missing alt text required
a real crawler fix first: `image_alt_text_json` only ever stored alt text that was *present* -
images without alt were silently dropped, so there was no way to know how many images existed in
total or how many were missing it. Added `image_count`/`images_missing_alt_count` columns
(`crawl_pages`) and matching `ExtractedPage` fields, so the finding can report "N of M images
missing alt text" with a real denominator.

### SEO-5: Content Quality, AEO, and GEO Analysis

Evaluate whether pages are useful, answer-ready, entity-clear, and suitable for LLM citation/absorption.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-51 | Story | Detect page purpose and likely search intent | P1 | Done |
| SEO-52 | Story | Score direct answer presence | P1 | Done |
| SEO-53 | Story | Detect question headings and FAQ coverage | P1 | Done |
| SEO-54 | Story | Score entity clarity and topical completeness | P1 | Done |
| SEO-55 | Story | Score evidence, citations, and original proof | P1 | Done |
| SEO-56 | Story | Check AI crawler access recommendations | P2 | Done |
| SEO-57 | Story | Keyword and topic research from intent, entities, and questions | P1 | Done |
| SEO-58 | Task | Expand AI crawler access check to ClaudeBot and PerplexityBot | P2 | Done |
| SEO-59 | Story | Generate `llms.txt` listing citation-worthy pages | P2 | Done |

Acceptance criteria:

- Each page receives separate SEO, AEO, and GEO readiness notes.
- Recommendations cite specific page sections or missing elements.
- System identifies extractable answer blocks.
- System flags pages that look thin, generic, or search-engine-first.
- System can surface a topic/question map for a project derived from entity gaps, FAQ patterns, and (once available) competitor page content - without requiring a paid third-party keyword-volume API.
- AI crawler access (`SEO-56`) checks `ClaudeBot` and `PerplexityBot` in addition to the existing
  OpenAI bots - surfaced from the "seo-strategy-guide.md" review (2026-07-04), which explicitly
  calls out both for AI citation visibility.
- `llms.txt` can be generated for a project from data already collected (topic/entity coverage,
  highest-evidence pages), matching the emerging (unofficial) convention the guide describes.

SEO-58 implementation notes: `AI_CRAWLERS` in `ai_crawler_analysis.py` extended from the three
OpenAI bots to five, adding `ClaudeBot` (Anthropic) and `PerplexityBot`. `access_by_bot()` and the
DB/model plumbing already iterated generically over `AI_CRAWLERS`/a fixed dict, so most of the
change was additive (new migration columns, model fields, evidence lines, and two new
`recommendations_for()` branches) rather than restructuring existing logic.

SEO-59 implementation notes: new `llms_txt.py`, following the "compute live, no new table" pattern
(like `topic_research.py`/`project_report.py`) rather than persisting a generated file.
`citation_worthy_pages()` scores each page as the average of whichever per-page analyses already
ran for it (`entity_score`, `evidence_score`, `answer_score`, `faq_score` - no new scoring model
needed, since these four already independently signal "an AI engine could confidently cite this
page"), keeps only pages scoring >=50, sorts descending, and caps at 20. Exposed via
`GET /projects/{id}/llms-txt` (JSON) and `GET /projects/{id}/llms.txt` (downloadable, matching the
existing `report.md`/`report.html` export pattern) with an "Export llms.txt" link next to the
existing report exports.

### SEO-6: SEO Knowledge Graph and Visualization

Model and visualize pages, keywords, topics, entities, competitors, backlinks, and tasks as a graph.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-61 | Story | Define graph node and edge schema | P1 | Done |
| SEO-62 | Story | Generate graph from crawled pages | P1 | Done |
| SEO-63 | Story | Add graph visualization UI | P1 | Done |
| SEO-64 | Story | Add filters for pages, topics, entities, and tasks | P2 | Done |
| SEO-65 | Task | Integrate Graphify output where useful | P2 | Backlog |

Acceptance criteria:

- Graph shows relationships between pages, topics, entities, and tasks.
- User can inspect a selected node.
- Graph does not require internet or hosted services.
- Graph can be exported or persisted locally.

### SEO-7: Opportunity Planning and Task Queue

Convert audit findings and content gaps into prioritized execution tasks.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-71 | Story | Generate prioritized SEO task list | P1 | Done |
| SEO-72 | Story | Add impact and effort scoring | P1 | Done |
| SEO-73 | Story | Add local Kanban-style opportunity board | P1 | Done |
| SEO-74 | Story | Generate 30-day execution plan | P1 | Done |
| SEO-75 | Task | Link tasks to pages and findings | P1 | Done |

Acceptance criteria:

- Tasks include title, type, impact, effort, evidence, status, and target URL.
- User can move tasks through statuses.
- 30-day plan is generated from prioritized tasks.
- Tasks are connected to audit findings or content opportunities.

### SEO-8: Content Brief Studio

Generate high-quality, evidence-based briefs for new or refreshed pages.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-81 | Story | Generate content brief from opportunity | P1 | Done |
| SEO-82 | Story | Add AEO answer block suggestions | P1 | Done |
| SEO-83 | Story | Add schema recommendations | P1 | Done |
| SEO-84 | Story | Add internal link recommendations | P1 | Done |
| SEO-85 | Story | Export brief as Markdown | P1 | Done |

Acceptance criteria:

- Brief includes page purpose, intent, outline, questions, entities, answer blocks, internal links, and schema suggestions.
- Brief avoids generic content instructions.
- Brief can be exported locally.
- Brief links back to the source opportunity/task.

## Post-MVP Epics

### SEO-9: Backlink and Authority Radar

Find authority opportunities from competitor links, local citations, and brand mentions.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-91 | Spike | Evaluate backlink data sources | P2 | Done |
| SEO-92 | Story | Store backlink opportunities | P2 | Backlog |
| SEO-93 | Story | Add local citation gap checklist | P2 | Backlog |
| SEO-94 | Story | Map authority tasks to target pages | P2 | Backlog |

SEO-91 findings (2026-07-04): real backlink discovery structurally requires either a paid
third-party link index (Ahrefs/Semrush/DataForSEO/SE Ranking/Moz - realistic budget $50-400/mo,
free tiers are sandbox-grade only) or a self-hosted Common Crawl pipeline (free, but monthly
snapshots, real coverage gaps, and a disproportionate infra build - S3 + an index/query layer -
for this app's local-only design). Decision: leave SEO-9 alone for now rather than force a
compromise build; SEO-92/93/94 stay Backlog pending a future decision to budget for a paid API.

### SEO-10: Reports, Exports, and Obsidian Workflow

Export audits, briefs, plans, and graph notes to local files.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-101 | Story | Export audit report as Markdown | P2 | Done |
| SEO-102 | Story | Export audit report as HTML | P2 | Done |
| SEO-103 | Story | Export content briefs to Obsidian-compatible notes | P2 | Backlog |
| SEO-104 | Story | Generate project summary report | P2 | Done |

### SEO-11: AI Article Generation (E-E-A-T Guided)

Generate a full, ready-to-publish article from a content brief using an external LLM, with
E-E-A-T (Experience, Expertise, Authoritativeness, Trust) guidance folded directly into the
generation prompt rather than built as a separate scoring feature. This is a deliberate
departure from this app's local-only, no-paid-API philosophy used everywhere else - added at
the user's explicit request after weighing the tradeoff (see decision log, 2026-07-04).

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-111 | Story | Generate full article text from a brief via OpenAI, E-E-A-T guided | P2 | Done |
| SEO-112 | Task | Export generated article as Markdown | P2 | Done |
| SEO-113 | Story | Verified business facts grounding + auto meta title/description | P2 | Done |
| SEO-114 | Story | Auto-generate FAQPage/Service JSON-LD schema from the real generated article | P2 | Done |
| SEO-115 | Story | Draft/reviewed/published status workflow + author byline for E-E-A-T | P2 | Done |

Acceptance criteria:

- Article generation reuses the existing content brief (topic, outline, questions, entities,
  answer blocks, internal links) rather than re-deriving anything.
- The generation prompt explicitly instructs the model to demonstrate genuine business-specific
  Experience, Expertise, Authoritativeness, and Trustworthiness, and to avoid fabricating
  statistics, credentials, or testimonials not provided in the brief/project data.
- A per-project "Verified facts" field (real pricing, years in business, certifications) is the
  only source of truth the model may use for specific numbers/credentials - editable both at
  project creation and afterward via a project update endpoint.
- Every generated article also produces a meta title (50-60 chars) and meta description
  (140-160 chars).
- FAQPage/Service JSON-LD schema is generated from the real article content (parsed question-style
  headings and their actual answer text), not a separate unverified LLM call - so schema never says
  something the visible article doesn't.
- Generated articles default to `draft` status and require an explicit status change
  (draft/reviewed/published) rather than being implied publish-ready on generation.
- An optional author name/bio is appended to the article as a fixed byline (not LLM-generated),
  giving a real, non-fabricated E-E-A-T authorship signal.
- Generated articles are persisted per task so they can be viewed again without re-calling the
  API, and regenerated on demand.
- Article can be exported as Markdown (including schema markup as a paste-ready block).
- Requires `OPENAI_API_KEY` in `.env` (unprefixed, shared with other local tooling) - the
  feature fails clearly with a 502 if the key is missing or the API call fails, rather than
  silently returning empty content.

### SEO-12: Quick-Win Topic Discovery (Search Console) and Title Generation

Find topics that can realistically rank quickly using real ranking data rather than guessing at
competition. Researched first (2026-07-04): scraping Google Autocomplete/PAA violates Google's
ToS (same conclusion as the SEO-91 spike); the one legitimate, free, ToS-compliant signal is
"striking distance" keywords from the user's own Google Search Console data - queries already
ranking position 11-20 with real impressions, which are the standard professional technique for
finding genuine quick-win opportunities. Blog title generation reuses the OpenAI pipeline built
for SEO-11 rather than being a separate subsystem.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-121 | Story | Google Search Console OAuth connect flow per project | P2 | Done |
| SEO-122 | Story | Fetch and surface striking-distance keywords (position 11-20) | P2 | Done |
| SEO-123 | Story | Generate blog title suggestions for a topic/keyword via OpenAI | P2 | Done |
| SEO-124 | Story | Request indexing via Search Console URL Inspection API (launch velocity) | P2 | Backlog |

Acceptance criteria:

- Connecting a project to Search Console uses real Google OAuth (the user creates their own
  OAuth client in Google Cloud Console and supplies `GOOGLE_OAUTH_CLIENT_ID`/
  `GOOGLE_OAUTH_CLIENT_SECRET` in `.env`) - no scraping of Google search results or autocomplete.
- Striking-distance keywords are computed from real Search Console Search Analytics data
  (position 11-20, last 90 days), not estimated or guessed.
- Title suggestions are generated per topic/keyword on demand via the existing OpenAI
  integration, grounded in the real project's business description.
- Disconnecting a project removes its stored tokens and cached keyword data.
- All external calls (OAuth, Search Analytics, OpenAI) fail with a clear error rather than
  silently returning empty/fake data.
- A user can request indexing for a specific URL directly from the app via Search Console's URL
  Inspection API, reusing the existing OAuth connection - surfaced from the "seo-strategy-guide.md"
  review (2026-07-04)'s "launch velocity" advice (submit new URLs within 48-72 hours of publish).

### SEO-13: Content Architecture Gaps (Audience Landing Pages, Funnel Topic Ideation)

Surfaced from a review of an external SEO strategy guide (2026-07-04, "seo-strategy-guide.md").
Two real gaps confirmed by tracing the actual code, not assumed: (1) `topic_research.py` only
models two dimensions of specificity - `services` and `target_locations` - so it cannot represent
"the same service, tailored to a specific audience/vertical" (e.g. `/website-design-for-salons`),
which the guide calls out as a distinct, real page type; (2) title generation (`SEO-123`) only
generates title variations for a topic already given to it - it does not ideate new pain-point/
how-to/objection/comparison topics itself, which is what the guide's example blog topics
("How to Get More Patients for Your Dental Clinic") actually require.

| Key | Type | Summary | Priority | Status |
| --- | --- | --- | --- | --- |
| SEO-131 | Story | Add `target_audiences` project field and audience x service gap detection | P2 | Done |
| SEO-132 | Task | Add `landing_page` purpose classification and expected-question template | P2 | Done |
| SEO-133 | Story | Generate funnel-stage blog topic ideas (pain-point/how-to/objection/comparison) | P2 | Done |

Acceptance criteria:

- A project can declare target audiences/verticals (e.g. "Salons", "Dental Clinics") as a distinct
  field from services and locations.
- Gap detection can surface a missing audience-specific landing page (service x audience
  combination) as its own opportunity type, distinct from a plain service-page gap - scoped
  sensibly so it doesn't combinatorially explode across every service x audience pairing.
- A new `landing_page` purpose has its own expected-question template matching the guide's
  landing-page structure (pain points, differentiation, social proof, CTA, FAQ), distinct from the
  existing `service_page` template.
- Topic ideation (not just title generation) can produce pain-point, how-to, objection-handling,
  and comparison topic candidates grounded in the project's real services/locations/audiences via
  the existing OpenAI pipeline - reusing it rather than building a separate generation system.

SEO-131 implementation notes: `target_audiences` added as a fourth project dimension (same
newline-separated shape as `services`/`target_locations`). Gap detection (`audience_service_gaps`
in `topic_research.py`) is scoped to declared audiences x already-covered services only (not every
declared service) - a covered service is proof the business already ranks for it, so a missing
audience pairing is a real "tailor an existing winner to a vertical" gap rather than speculative
combinatorial noise; total gaps additionally capped at `MAX_AUDIENCE_GAPS = 20`. Surfaced as its
own `audience_landing_page_gaps` list (distinct from `zero_coverage_topics`) and its own
`audience_landing_page_gap` opportunity/source-finding type. `content_brief.py`'s `TITLE_PREFIXES`
got a matching entry so `extract_topic()` parses these titles correctly today; `classify_new_page()`
still falls through to the generic `article`/`informational` default for this kind - giving it a
real `landing_page` purpose is SEO-132's job, not done here.

SEO-132 implementation notes: `classify_new_page()` now returns `("landing_page", "commercial")`
for the `audience_landing_page_gap` kind. Added a `landing_page` entry to `EXPECTED_BY_PURPOSE` in
`faq_analysis.py` with its own 4-question template (pain points, differentiation, social proof,
CTA) - distinct wording from `service_page`'s what/cost/when/how-long questions, per the acceptance
criteria. `SCHEMA_BY_PURPOSE` gained a matching `landing_page: [Service, Organization]` entry
(FAQPage gets appended automatically by `schema_recommendations_for` once >=2 questions are
present, same as every other purpose). Deliberately did **not** touch `content_analysis.py`'s
`PURPOSE_PATTERNS` (the classifier for already-crawled real pages) - adding an ambiguous
"landing_page" keyword pattern there risks misclassifying existing, correctly-working service pages
retroactively, and the ticket's acceptance criteria is scoped to content-brief generation for new
pages, not re-classifying old ones.

SEO-133 implementation notes: `generate_funnel_topic_ideas()` in `article_generation.py` reuses the
existing `call_openai_chat()` pipeline (no new generation system) with a new
`FUNNEL_TOPIC_SYSTEM_PROMPT` that asks for a fixed number of topics per funnel stage
(`pain_point`/`how_to`/`objection`/`comparison`) in a `STAGE_LABEL: topic text` line format, grounded
explicitly in the project's real services/target_locations/target_audiences (with an instruction not
to invent ones not listed) - the same grounding discipline as `verified_facts` for full articles.
Exposed via `POST /projects/{id}/funnel-topic-ideas` (on-demand generation, not persisted - same
"compute on request" shape as `title-suggestions`) and a "Generate Ideas" button in the Opportunities
tab.

## Initial Sprint 1

Goal: create the local application skeleton and first data loop.

| Key | Summary | Priority | Status |
| --- | --- | --- | --- |
| SEO-11 | Choose final MVP stack and repo layout | P0 | Done |
| SEO-12 | Scaffold local web UI | P0 | Done |
| SEO-13 | Scaffold local API service | P0 | Done |
| SEO-14 | Add SQLite project database | P0 | Done |
| SEO-21 | Create project intake form | P0 | Done |
| SEO-22 | Store business profile | P0 | Done |
| SEO-31 | Evaluate crawler approach: HTTP crawler vs Playwright | P0 | Done |
| SEO-32 | Crawl a domain with depth and page limits | P0 | Done |
| SEO-33 | Extract title, description, headings, canonical, robots, schema, and links | P0 | Done |

Definition of done:

- User can run the local app.
- User can create and view one SEO project.
- Data is stored locally in SQLite.
- Next sprint can start on crawling.

## Parking Lot

- SERP API integration.
- Google Search Console integration.
- PageSpeed Insights integration.
- Ahrefs/Semrush/DataForSEO integration.
- Local LLM support.
- PDF exports.
- Screenshot-based page audits.
- Automated outreach templates.
- Chrome extension for live page capture.
