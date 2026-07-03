# SEO, AEO, and GEO Research Notes

This document captures the working research foundation for SEO King: how Google indexing and ranking work, how answer engines and LLM search systems surface content, and what content structures are most likely to perform well.

## Core Thesis

Ranking now depends on being crawlable, trustworthy, topically complete, entity-clear, and easy for both search engines and LLM retrieval systems to quote.

Traditional SEO, AEO, and GEO are connected:

- SEO helps search engines crawl, index, understand, and rank pages.
- AEO helps answer engines extract direct answers from pages.
- GEO helps generative engines cite, summarize, and absorb page content into AI answers.

SEO King should treat all three as one visibility system.

## Google Search: Crawl, Index, Rank

Google Search works in three broad stages:

1. Crawling: Google discovers and fetches pages through links, sitemaps, and prior known URLs.
2. Indexing: Google analyzes text, images, videos, tags, metadata, canonical signals, and rendered content.
3. Serving/ranking: Google returns results it believes are most relevant, useful, and high quality for the query.

Important notes:

- Indexing is not guaranteed.
- Ranking is not guaranteed.
- Payment does not improve crawling or organic ranking.
- Google renders pages with a recent version of Chrome, so JavaScript-rendered content can be indexed if accessible.
- Google chooses a canonical page from similar or duplicate pages.
- Low-quality content, `noindex`, inaccessible pages, and poor site design can prevent indexing.

Source:

- https://developers.google.com/search/docs/fundamentals/how-search-works

## Google Ranking Signals and Systems

Google ranking uses many systems and signals. The exact formula is not public, but Google confirms several broad areas:

- relevance to query
- content quality
- usefulness
- location, language, and device context
- page-level signals
- site-wide signals and classifiers
- link analysis and PageRank
- freshness systems for queries that need fresh information
- deduplication systems
- original content systems
- page experience signals
- neural matching and language understanding systems

SEO King should avoid pretending there is one magic score. It should instead evaluate a page across multiple dimensions: technical eligibility, content usefulness, entity clarity, authority, internal linking, and query-intent fit.

Source:

- https://developers.google.com/search/docs/appearance/ranking-systems-guide

## Helpful, People-First Content

Google says its ranking systems are designed to prioritize helpful, reliable information created for people, not content created mainly to manipulate rankings.

High-quality content should:

- provide original information, reporting, research, or analysis
- give a substantial and complete treatment of the topic
- add insight beyond the obvious
- avoid simply copying or rewriting other sources
- have a descriptive, helpful title and main heading
- be something a user would bookmark, share, or recommend
- provide substantial value compared with other search results
- be produced with care
- demonstrate clear sourcing, expertise, and trust
- avoid factual errors
- give the reader enough information to achieve their goal

Warning signs:

- content made primarily to attract search visits
- lots of content across many unrelated topics
- heavy automation without added value
- summarizing others without original value
- chasing trends unrelated to the site audience
- writing to a fake preferred word count
- entering niches without real expertise
- changing dates without meaningful updates
- adding or deleting lots of content only because of a belief that freshness itself helps rankings

Source:

- https://developers.google.com/search/docs/fundamentals/creating-helpful-content

## E-E-A-T

E-E-A-T means:

- Experience
- Expertise
- Authoritativeness
- Trustworthiness

Google says E-E-A-T itself is not a single ranking factor, but its systems use a mix of factors to identify content with good E-E-A-T. Trust is the most important part.

SEO King should evaluate trust signals such as:

- author or reviewer information
- business information
- clear sourcing
- original proof
- reviews and testimonials
- case studies
- credentials
- contact information
- policies
- reputation signals
- external citations and mentions

This matters even more for YMYL topics: health, finance, safety, legal, civic, and other topics that can materially affect people.

Source:

- https://developers.google.com/search/docs/fundamentals/creating-helpful-content

## AI-Generated Content

Google does not ban AI-generated content by default. The issue is quality and intent.

Generative AI can be useful for research, structuring, summarizing, and drafting. But using automation to generate many pages without adding value may violate Google spam policies.

AI-assisted content should still be:

- accurate
- relevant
- useful
- original enough to add value
- reviewed by a human when needed
- supported by evidence
- compliant with structured data guidelines
- transparent when automation disclosure is useful for the audience

Source:

- https://developers.google.com/search/docs/fundamentals/using-gen-ai-content

## AEO: Answer Engine Optimization

AEO is about making pages easy for answer engines to extract and present.

AEO targets:

- featured snippets
- People Also Ask
- voice answers
- AI Overviews
- AI Mode
- ChatGPT and other answer-style search experiences

Strong AEO structure:

- direct answer near the top
- question-based H2/H3 sections
- concise answer blocks
- step-by-step lists
- comparison tables
- definitions
- examples
- FAQs based on real user questions
- schema where eligible
- supporting evidence and citations

Important Google featured snippet rules:

- You cannot mark a page as a featured snippet.
- Google determines featured snippet eligibility algorithmically.
- `nosnippet` blocks regular and featured snippets.
- Low `max-snippet` values can reduce featured snippet likelihood, but do not guarantee removal.

Source:

- https://developers.google.com/search/docs/appearance/featured-snippets

## GEO: Generative Engine Optimization

GEO is about getting cited, summarized, or absorbed into generative search answers.

Generative engines often retrieve sources, select citations, and then use parts of those sources to synthesize an answer. Visibility is therefore not only about being indexed; it is about being useful to the retrieval and answer-generation process.

Content that tends to be useful for GEO:

- clear entity names
- definitions
- direct claims with evidence
- original data
- first-hand experience
- statistics
- comparisons
- procedures and steps
- tables
- FAQs
- citations to authoritative sources
- author and business credibility
- clean HTML
- crawlable pages
- fresh updates when content actually changes

Recent GEO research suggests high-influence cited pages are often longer, more structured, semantically aligned, and rich in extractable evidence such as definitions, numbers, comparisons, and procedural steps.

Research sources:

- https://arxiv.org/abs/2311.09735
- https://arxiv.org/abs/2604.25707
- https://arxiv.org/abs/2603.29979

## Google AI Overviews and AI Mode

Google says AI Overviews and AI Mode do not require separate special optimization beyond foundational SEO.

Eligibility rule:

- To appear as a supporting link in AI Overviews or AI Mode, a page must be indexed and eligible to be shown in Google Search with a snippet.

Implications:

- Pages blocked by `noindex` are not eligible.
- Pages blocked from snippets are less likely to be used as supporting links.
- Content must be accessible, indexable, and useful.
- Foundational SEO remains necessary for AI search visibility.

Source:

- https://developers.google.com/search/docs/appearance/ai-features

## ChatGPT Search and OpenAI Crawlers

OpenAI documents separate crawlers:

- `OAI-SearchBot`: used to surface websites in ChatGPT search features.
- `GPTBot`: used for crawling content that may be used to train generative AI foundation models.
- `ChatGPT-User`: used for certain user-triggered actions and is not automatic crawling.

Important distinction:

- A site can allow `OAI-SearchBot` for search visibility while disallowing `GPTBot` for training.
- Sites opted out of `OAI-SearchBot` will not be shown in ChatGPT search answers, though they may still appear as navigational links.

Example robots policy for visibility without training:

```txt
User-agent: OAI-SearchBot
Allow: /

User-agent: GPTBot
Disallow: /
```

Source:

- https://platform.openai.com/docs/bots

## Multi-Bot robots.txt Coverage

Checking only one bot name (e.g. `Googlebot`) is not sufficient. Allowing one crawler identity does not imply another is allowed — each is a separate `User-agent` line with its own rules, and sites routinely block one by accident while leaving others untouched.

Google alone runs 7+ separate crawler identities:

- `Googlebot`: classic search crawling and indexing.
- `Google-Extended`: controls use by Gemini and Google AI training/retrieval - separate from `Googlebot`, must be allowed independently.
- `GoogleOther`, `Google-NotebookLM`, plus image/news/video-specific variants.

Other major bots worth checking explicitly:

- `Bingbot` (Microsoft Bing).
- `GPTBot`, `OAI-SearchBot`, `ChatGPT-User` (OpenAI - already covered by SEO-56).
- `ClaudeBot`, `Claude-SearchBot`, `Claude-User`, `anthropic-ai` (Anthropic).
- `PerplexityBot` (Perplexity).
- `CCBot` (Common Crawl - a training-data source used by many LLMs).
- `Applebot-Extended` (Apple Intelligence).

A robots.txt audit tool should report per-bot allow/block status individually rather than a single pass/fail, since a site can be fully open to `Googlebot` while silently blocking `Google-Extended`, or vice versa. The single most severe finding possible for a ranking tool is a blocked `Googlebot`/`Bingbot` - it should be flagged as critical/blocking, distinct in severity from an AI-training-bot block (which is a visibility/citation tradeoff, not a "this site cannot rank at all" failure).

Sources:

- https://www.brandcited.ai/tools/robots-txt-auditor
- https://pixis.ai/blog/robots-txt-for-ai-crawlers-gptbot-perplexitybot-geo-audit/
- https://www.seo-kreativ.de/en/blog/robots-txt-guide-how-to-control-crawlers-incl-gptbot-google-extended/

## Indexing Rules

For a page to be indexable, it generally needs:

- discoverability through internal links, external links, or sitemap
- valid indexable response, usually HTTP `200`
- no login requirement
- no blocking that prevents crawlers from seeing required content
- no `noindex`
- a sensible canonical URL
- important content visible after rendering
- enough unique value to justify indexing
- internal links so it is not orphaned
- clean page structure and metadata

Indexing blockers:

- `noindex`
- robots blocking Google from seeing content or `noindex`
- login walls
- server errors
- soft 404s
- duplicate or near-duplicate content
- thin content
- bad canonical signals
- inaccessible JavaScript-rendered content
- pages with no internal links
- low quality

## robots.txt

`robots.txt` controls crawling, not guaranteed indexing.

Use it to:

- manage crawler access
- avoid crawling unimportant duplicate pages
- reduce crawler load
- block media files from appearing in some search surfaces

Do not use it as the main way to hide web pages from Google Search. A blocked URL can still appear if other pages link to it. To remove a page from the index, use `noindex` or password protection.

Source:

- https://developers.google.com/search/docs/crawling-indexing/robots/intro

## noindex

`noindex` prevents indexing when Google can crawl the page and see the directive.

It can be implemented as:

```html
<meta name="robots" content="noindex">
```

or as an HTTP header:

```txt
X-Robots-Tag: noindex
```

Important:

- For `noindex` to work, the page must not be blocked by robots.txt.
- If Google cannot crawl the page, it cannot see the `noindex` directive.
- Google may take time to recrawl and remove the page.

Source:

- https://developers.google.com/search/docs/crawling-indexing/block-indexing

## Canonical URLs

Canonical signals help Google choose the preferred version of duplicate or similar pages.

Canonical signal strength:

1. Redirects: strong signal.
2. `rel="canonical"`: strong signal.
3. Sitemap inclusion: weak signal.

Best practices:

- use consistent canonical URLs
- link internally to canonical URLs
- do not canonicalize one way in the sitemap and another way in HTML
- do not use robots.txt for canonicalization
- do not use `noindex` to force canonical selection
- use canonical URLs in the same language when using hreflang

Source:

- https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls

## Sitemaps

Sitemaps help search engines discover important URLs, especially for:

- large sites
- new sites with few external links
- sites with rich media
- sites with isolated pages
- news, video, or image-heavy sites

Sitemaps do not guarantee crawling or indexing.

Source:

- https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview

## JavaScript Rendering Detection

Search-engine and AI crawlers largely rely on the raw HTML response; content only available after client-side JavaScript execution may be invisible to them. This is a distinct failure mode from genuinely thin content, but a static crawler without a headless renderer cannot always tell the two apart from word count alone.

Reliable ground truth requires comparing raw HTML to the rendered DOM (a headless browser, e.g. Playwright), but a cheap heuristic can flag likely candidates without one:

- The page body is largely empty in raw HTML (e.g. just a mount element like `<div id="root">` or `<div id="app">`) with `<script>` tags referencing bundled JS.
- Very low extracted word count combined with those SPA framework fingerprints, as opposed to low word count alone (which can be a legitimately thin page).
- Important navigation links or JSON-LD/metadata that would normally be expected are entirely absent from the static HTML.

A crawler should surface a distinct "may require JavaScript rendering" signal on affected pages, separate from a generic thin-content finding, so a user isn't told their content is bad when the crawler simply couldn't see it. Full rendering support (Playwright) is heavier infrastructure; this heuristic is a cheap first step that doesn't require it.

Sources:

- https://vercel.com/blog/how-google-handles-javascript-throughout-the-indexing-process
- https://webcrawlerapi.com/blog/javascript-rendering-in-web-crawling-complete-guide
- https://www.screamingfrog.co.uk/seo-spider/tutorials/crawl-javascript-seo/

## Content Structure That Should Rank Well

There is no guaranteed ranking structure, but strong SEO/AEO/GEO pages usually follow this pattern:

```text
1. Clear page purpose
2. Descriptive title and H1
3. Direct answer or value proposition near the top
4. Intent-matched sections
5. Entity-rich explanations
6. Original proof: data, examples, screenshots, experience, case studies
7. Comparison or decision help
8. Step-by-step process where relevant
9. FAQs for real questions
10. Internal links to related pages
11. External citations where useful
12. Schema markup
13. Author/business trust signals
14. Clear next action
```

SEO King should score pages based on how well they satisfy user intent, not based on raw word count.

Google explicitly says there is no preferred word count for ranking.

## Service and Local Page Structure

Recommended structure:

```text
Service + Location
Who it is for
Problems solved
Direct answer / summary
Services included
Process
Pricing or pricing factors
Proof: reviews, case studies, photos
Service area
FAQs
Schema: LocalBusiness, Service, FAQPage where eligible
CTA
```

Local trust signals:

- full business name
- address or service area
- phone number
- hours
- Google Business Profile consistency
- reviews
- local photos
- local case studies
- local citations
- service-area pages with unique local value
- local schema

## Informational and AEO Page Structure

Recommended structure:

```text
Question as title
Short answer first
Detailed explanation
Steps or table
Examples
Common mistakes
Related questions
Sources/citations
Internal links to money pages
```

The page should answer the question quickly, then provide depth.

## Comparison Page Structure

Recommended structure:

```text
Comparison query as title
Short verdict
Best for / not best for
Comparison table
Detailed comparison by criteria
Use cases
Pricing or cost factors
Pros and cons
Decision guide
FAQs
Sources
CTA
```

These pages are useful for both traditional SEO and LLM answers because they contain structured decision-support data.

## Keyword and Topic Research Strategy

Modern (2026-era) keyword research has moved past pure search-volume tools. Strategy is built around questions, intent, entities, and answer formats rather than a flat list of high-volume terms - research needs to identify what an audience actually asks across Google, ChatGPT, and Perplexity, not just what a keyword database reports.

Long-tail queries deserve particular priority: they convert better in niche markets, align naturally with voice queries and AI prompts, are significantly easier to rank for than broad head terms, and a page targeting ten well-chosen long-tail queries will often outperform a page chasing one high-volume term.

Two distinct research approaches, with different infrastructure costs:

1. **Paid keyword-volume data** (Ahrefs/Semrush/DataForSEO - already in the Parking Lot): search volume, difficulty scores, SERP-level competitor rankings. Requires a paid third-party API.
2. **Intent/entity/question clustering** (buildable locally, no paid API required): mine questions and topic gaps from data SEO King already collects or plans to collect - competitor page content (once `SEO-9` backlink/competitor analysis lands), FAQ patterns (`faq_analysis.py`'s expected-question logic), and entity coverage gaps (`entity_analysis.py`'s `missing_entities`). This produces a topic/question map a project can target without needing external paid data, and feeds directly into `content_analysis.py`'s existing `page_purpose`/`search_intent` classification and the planned Content Brief Studio (`SEO-8`).

SEO King's local-first, no-API-key philosophy fits approach 2 as the near-term buildable feature; approach 1 remains correctly deferred to the Parking Lot as an optional paid integration.

Sources:

- https://fluxserp.com/blog/keyword-strategy-seo-geo-aeo-2026
- https://www.gen-optima.com/aeo/best-tools-for-aeo-keyword-research/
- https://whitehat-seo.co.uk/blog/secrets-of-keyword-research

## Content Types SEO King Should Generate

SEO King should support:

- service pages
- location pages
- product pages
- comparison pages
- alternatives pages
- informational guides
- how-to guides
- FAQ hubs
- glossary/entity pages
- case studies
- original research pages
- statistics pages
- review pages
- buying guides
- local citation pages
- author profile pages
- schema recommendations

## Backlinks and Authority

Google still uses link analysis systems, including PageRank-derived systems, though modern ranking is far more complex than links alone.

SEO King should find:

- competitor backlinks
- domains linking to competitors but not the target site
- broken link opportunities
- unlinked brand mentions
- local citation gaps
- niche directories
- journalist/source opportunities
- guest contribution opportunities
- resource page opportunities

Backlinks should be evaluated for relevance and trust, not just volume.

### Data sourcing reality (SEO-91 spike, 2026-07)

Finding who links to a given site is structurally different from every other analysis in this
app: it cannot be derived from crawling the target site itself, since a backlink is discovered on
someone else's page, not the target's. Two real options exist:

- **Paid third-party link index** (Ahrefs, Semrush, DataForSEO, SE Ranking, Moz) - each has
  already crawled a large share of the web and sells API access to its own link graph. Free tiers
  exist but are sandbox-grade (e.g. Moz Mozscape: 1 request/10s, 50 rows/month), not usable for a
  real feature. A realistic budget for production use is $50-400/month.
- **Common Crawl** - a free, open, public monthly web crawl (~3 billion pages) hosted on AWS S3.
  WAT files contain page-level link graphs, and Common Crawl also publishes pre-built host- and
  domain-level link graphs directly. No API key required. The real cost is infrastructure, not
  money: monthly (not real-time) snapshots, meaningful coverage gaps for smaller/newer sites, and
  querying it at any useful scale needs an S3 + index/query layer (e.g. Athena) - a genuinely
  disproportionate build relative to this app's local-only, low-friction design.

Decision: neither option fits the project as-is without a deliberate tradeoff the user has to
choose (pay for an API, or take on a Common Crawl infrastructure project). SEO-9's backlink-data
stories (SEO-92/93/94) stay in Backlog pending that decision rather than forcing a compromise
build.

Source:

- https://developers.google.com/search/docs/appearance/ranking-systems-guide
- https://commoncrawl.org/
- https://dataforseo.com/blog/backlink-api-comparison-dataforseo-ahrefs-semrush

## Schema and Structured Data

Structured data gives Google explicit clues about page meaning. It can enable rich results and help Google understand entities.

Rules:

- structured data should describe visible page content
- do not create empty pages just for structured data
- validate markup
- follow general and feature-specific guidelines
- use JSON-LD where practical

Common useful schema types:

- `Organization`
- `LocalBusiness`
- `Service`
- `Product`
- `Article`
- `FAQPage`
- `BreadcrumbList`
- `Review`
- `Person`
- `WebSite`
- `WebPage`

Source:

- https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data

## SEO King Scoring Ideas

SEO King should create separate scores instead of one vague SEO score:

- Crawlability score
- Indexability score
- Technical SEO score
- Content quality score
- Intent match score
- AEO readiness score
- GEO readiness score
- Entity clarity score
- E-E-A-T score
- Internal linking score
- Schema score
- Backlink opportunity score
- Local SEO score

Each score should include evidence, not just a number.

## SEO King Audit Checks

Technical:

- status code
- indexability
- robots.txt access
- meta robots
- canonical URL
- sitemap inclusion
- title
- meta description
- headings
- duplicate titles
- duplicate descriptions
- thin content
- duplicate content
- internal links
- orphan pages
- broken links
- redirect chains
- image alt text
- structured data
- mobile friendliness
- Core Web Vitals
- JavaScript rendering issues

Content:

- page purpose
- search intent
- direct answer presence
- topical completeness
- entity coverage
- originality
- evidence
- author/business trust signals
- freshness
- internal links
- CTA
- FAQ quality
- comparison/helpfulness

AEO/GEO:

- answer block near top
- question headings
- extractable definitions
- tables
- steps
- citations
- schema
- source clarity
- concise summaries
- entity disambiguation
- AI crawler access

## Practical Philosophy

SEO King should not produce low-value content at scale.

It should produce:

- better audits
- better decisions
- better briefs
- better structure
- better internal links
- better authority maps
- better answer blocks
- better evidence

The goal is not to trick Google or LLMs. The goal is to make a business easier to understand, trust, cite, and choose.
