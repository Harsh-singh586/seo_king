# Crawler Decision

Status: accepted

Issue: SEO-31

## Decision

SEO King will start with a Python HTTP crawler for the MVP, then add Playwright as an optional fallback for JavaScript-heavy pages.

The first crawler implementation should be:

- local-only
- same-domain by default
- bounded by max pages and max depth
- respectful of robots.txt by default
- deterministic enough to support repeatable audits
- focused on SEO page inventory extraction, not full browser automation

## Rationale

Most SEO audit value comes from discoverability, status codes, metadata, links, canonical tags, robots directives, headings, text, and schema. These can be collected quickly with normal HTTP requests and HTML parsing.

Starting with Playwright would add browser installation, slower crawls, more moving parts, and harder debugging before we know which pages actually need rendering. A simple HTTP crawler gives the fastest path to a working crawl-to-audit loop.

Playwright remains important for later because some sites rely heavily on client-rendered content. The crawler should record when a page appears thin or script-heavy so those URLs can be retried with Playwright in a later ticket.

## MVP Crawler Strategy

Use an async HTTP crawler built around:

- `httpx` for fetching
- `BeautifulSoup` or `selectolax` for HTML parsing
- `urllib.robotparser` or a small robots.txt helper for robots checks
- SQLite persistence through the existing FastAPI service

Keep Playwright out of the first implementation unless the HTTP crawler cannot extract the page inventory for a target site.

## Default Crawl Limits

Initial defaults:

- max pages: `100`
- max depth: `3`
- request timeout: `15` seconds
- same registrable domain only
- follow internal HTML links only
- skip non-HTML assets by extension and content type
- normalize fragments away
- preserve query strings only when they look meaningful
- avoid crawling logout, cart, checkout, account, search, and admin paths by default

User-configurable later:

- max pages
- max depth
- include/exclude URL patterns
- respect robots.txt
- crawl delay
- JavaScript rendering mode

## Robots Policy

Default behavior:

- Fetch and parse `robots.txt`.
- Respect `Disallow` rules for the crawler user agent.
- If robots.txt cannot be fetched because of timeout or server error, continue cautiously with a warning.
- If robots.txt explicitly blocks the target path, skip the URL and record the skip reason.

SEO King is a local tool, but it should still avoid surprising or aggressive crawling.

## URL Normalization

The crawler should normalize URLs before queueing:

- lowercase scheme and host
- remove fragments
- resolve relative links
- strip default ports
- remove obvious tracking parameters such as `utm_*`, `gclid`, `fbclid`
- collapse duplicate slashes in paths where safe
- keep trailing slash behavior consistent per discovered canonical URL

## Page Extraction Contract

For each successfully fetched HTML page, capture:

- final URL
- requested URL
- status code
- content type
- fetch duration
- crawl depth
- title
- meta description
- canonical URL
- meta robots
- `x-robots-tag`
- H1-H6 headings
- internal links
- external links
- image URLs and alt text summary
- JSON-LD schema blocks
- Open Graph title and description
- extracted visible text
- word count
- response errors or skip reason

For each link, capture:

- source URL
- target URL
- anchor text
- link type: internal or external
- rel attributes
- whether it was queued

## Storage Shape

SEO-32 should add tables roughly equivalent to:

- `crawl_runs`
- `crawl_pages`
- `crawl_links`

`crawl_runs` should store project id, start time, finish time, status, limits, and summary counts.

`crawl_pages` should store one row per fetched or skipped URL.

`crawl_links` should store source-target relationships for graph and internal link analysis.

## API Shape

SEO-32 should expose:

- `POST /projects/{project_id}/crawl-runs`
- `GET /projects/{project_id}/crawl-runs`
- `GET /crawl-runs/{crawl_run_id}`
- `GET /crawl-runs/{crawl_run_id}/pages`

The first implementation can run synchronously for small crawls. If crawls become slow, move execution into a background worker later.

## UI Shape

The first crawl UI should let the user:

- start a crawl from a saved project
- set max pages and max depth
- see crawl status
- see discovered/fetched/skipped/error counts
- browse the page inventory
- inspect a single page's metadata and links

## Playwright Fallback Criteria

Add Playwright later when one or more of these are true:

- fetched HTML has very low text but the page appears important
- title/body are generic shell content
- important navigation links are missing from static HTML
- JSON-LD or metadata only appears after rendering
- target sites are known JavaScript apps

When Playwright is added, it should be opt-in per crawl or per retry queue, not the default for every URL.

## SEO-32 Implementation Notes

The next implementation ticket should build the HTTP crawler first.

Minimum acceptance criteria for SEO-32:

- Start a crawl for a saved project.
- Enforce max pages and max depth.
- Keep crawl same-domain.
- Store crawl run, pages, and links in SQLite.
- Extract title, description, headings, canonical, robots, schema, and links.
- Return crawl summary through the API.
- Expose basic page inventory in the UI.

## Risks

- Some sites block generic HTTP clients.
- JavaScript-heavy sites may look thin until Playwright exists.
- Robots parsing can be nuanced across user agents.
- URL normalization can accidentally merge URLs that should stay distinct.

Mitigations:

- Use a clear SEO King user agent.
- Store requested URL and final URL.
- Record skip/error reasons.
- Keep raw enough crawl evidence for debugging.
- Add Playwright fallback only after static crawling is proven.
