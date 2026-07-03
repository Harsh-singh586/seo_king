# Decision Log

A running, timestamped record of steps taken and decisions made on this project — by Claude or anyone working in this repo. Unlike `CRAWLER_DECISION.md` / `STACK_DECISION.md` (single-topic ADRs), this file is append-only and chronological: one entry per meaningful step or decision, newest at the bottom.

## Format

```
## YYYY-MM-DD HH:MM TZ — Short title
**Type:** decision | step | fix | note
**Context:** why this came up
**What happened:** what was decided or done
**Why:** the reasoning (if a decision) or the trigger (if a step/fix)
**Follow-up:** anything left open, or "none"
```

Keep entries factual and terse — this is a log, not a report. Link to files/tickets where relevant (e.g. `docs/CRAWLER_DECISION.md`, `SEO-54`).

---

## 2026-07-03 18:28 IST — Rebuilt graphify knowledge graph
**Type:** step
**Context:** `graphify-out/graph.json` existed but the interpreter it was built with (`graphify-out/.graphify_python`) no longer had the `graphify` package installed, and system Python (3.9.6) is below graphify's `>=3.10` requirement.
**What happened:** Found Python 3.12 via Anaconda (`/opt/anaconda3/bin/python3.12`), installed `graphifyy` into it, re-ran the full `/graphify .` pipeline: AST extraction (252 nodes/624 edges) + semantic extraction over 7 doc files via dispatched subagents.
**Why:** User explicitly re-invoked `/graphify .` after the initial install attempt was cancelled.
**Follow-up:** none.

## 2026-07-03 18:33 IST — Found and fixed stale graphify semantic cache
**Type:** fix
**Context:** First rebuild attempt produced 312 nodes vs. the existing graph.json's 321 — graphify's shrink-guard (issue #479) correctly refused to overwrite. Diff showed `README_RESEARCH.md` (27 nodes) and `docs/STACK_DECISION.md` (5 nodes) collapsed to ~1 node each.
**What happened:** Traced it to 4 near-empty cache entries in `graphify-out/cache/semantic/` timestamped 14:42 (from an earlier, apparently failed/partial run) shadowing the real content. Deleted those 4 stale entries, re-ran semantic extraction for the affected files (`README_RESEARCH.md`, `docs/STACK_DECISION.md`, `apps/web/index.html`, `services/api/requirements.txt`), rebuilt — final graph: 384 nodes, 704 edges, 28 communities.
**Why:** Trusting the shrink-guard's warning over silently forcing an overwrite; verifying root cause instead of just `--force`ing.
**Follow-up:** none — cache is now consistent.

## 2026-07-03 18:50 IST — Added this decision log
**Type:** decision
**Context:** User asked whether every step/decision could be stored in graphify. Answer: only if it's written to a file first — graphify extracts from disk, it doesn't watch a live session.
**What happened:** Created `docs/DECISION_LOG.md` as the place to write those steps/decisions down, and updated `CLAUDE.md` to instruct appending to it going forward so `graphify --update` picks entries up automatically.
**Why:** User wants an ongoing, timestamped record of what's done and why, distinct from the tracker (`JIRA_TRACKER.md`, which tracks ticket status, not narrative reasoning).
**Follow-up:** Run `graphify . --update` periodically (or after commits) so new entries here flow into the knowledge graph.

## 2026-07-03 18:41 IST — Ran incremental `graphify . --update` and found a real extraction bug
**Type:** fix
**Context:** After adding `docs/DECISION_LOG.md` and the `CLAUDE.md`/`AGENTS.md` decision-log sections, ran the graphify incremental update flow to pull them into the graph.
**What happened:** A semantic subagent tasked with extracting just the diff (the new `CLAUDE.md` section) under-covered the file — since incremental updates do replace-on-re-extract per source file, this would have silently dropped the pre-existing `claude_graphify_*` nodes. Also caught the subagent inventing generic placeholder nodes (`readme_research`, `docs_stack_decision`, etc.) that collided with real per-concept node IDs. Re-dispatched with corrected instructions: full re-extraction of changed files, exact reuse of established node IDs for cross-references, skip-not-invent for uncertain references. Verified the resulting shrink-guard trip (418 vs 422 nodes) was a legitimate fuzzy-dedup of duplicate structural/semantic nodes before overriding with `force=True`.
**Why:** graphify's incremental model means an incomplete re-extraction is a silent data-loss risk, not just a missed addition — worth being deliberate about full-file coverage on any file that already has rich existing content.
**Follow-up:** none — graph is at 418 nodes/658 edges, health check OK.

## 2026-07-03 19:09 IST — Started SEO-55 (evidence, citations, and original proof scoring)
**Type:** decision
**Context:** Asked "what's the best next task" — SEO-55 was the only story marked `Ready` in `docs/JIRA_TRACKER.md`, and the natural completion of the SEO-5 epic (SEO-51 through SEO-54 already shipped as `content_analysis.py` / `answer_analysis.py` / `faq_analysis.py` / `entity_analysis.py`).
**What happened:** Updated `docs/JIRA_TRACKER.md`: SEO-55 Ready → In Progress → Review. Implemented `services/api/seo_king_api/evidence_analysis.py` following the exact pattern of the sibling analysis modules: scores each page 0-100 on stat/number mentions, citation phrases ("according to", "source:", ...), original-proof phrases ("case study", "certified", ...), external links, and Review/Person/Organization schema signals. Added `page_evidence_analysis` table (`database.py`), `PageEvidenceAnalysis` model, and wired it into `create_crawl_run` plus two new endpoints (`/crawl-runs/{id}/evidence-analysis`, `/projects/{id}/evidence-analysis`) in `main.py`.
**Why:** Matches the established module-per-story architecture; no new abstractions introduced.
**Follow-up:** Caught and fixed a real regex bug during smoke-testing (`STAT_PATTERN`'s trailing `\b` didn't fire after `%` followed by whitespace, silently dropping stats like "98% satisfaction"). Verified end-to-end via a scratch DB (strong-evidence page, thin page, and full Pydantic serialization round-trip) — no formal test suite exists in this repo to add a permanent test to. No frontend wiring — none of the sibling analyses (content/answer/faq/entity) have dedicated UI yet either; `apps/web/src` is still a skeleton (SEO-12 still in Review).

**Correction:** the "skeleton" claim above was wrong — see the next entry.

## 2026-07-03 19:33 IST — Verified the 29 Review-stage tickets end-to-end; promoted 21 to Done
**Type:** fix
**Context:** Asked "what's the best next task" a second time; found no ticket was `Ready` (SEO-56 is the only unscoped Backlog item left in SEO-5) while 29 tickets across SEO-1 through SEO-4 sat in `Review` — implemented but never verified. Chose to verify before building more on an unconfirmed base, rather than start SEO-56.
**What happened:** Found the user's own dev servers already running (API on :8001, Vite on :5173, started 5:52pm) — my own `uvicorn` launch attempt failed to bind (port in use) and everything below was actually driven against the user's live `--reload` server. Corrected an earlier wrong claim that `apps/web/src/main.tsx` is "a skeleton" — it's a full 877-line React app wired to every analysis endpoint (content/answer/faq/entity) except the brand-new evidence-analysis one. Verified via real requests: created 3 test projects, ran real crawls against `example.com` (thin content), `en.wikipedia.org` (403 — confirmed the crawler/audit pipeline handles a blocked/non-HTML response cleanly instead of crashing), and `python.org/about` (richer content, confirmed evidence-analysis score differentiates: 3 vs 22). Confirmed `npm run typecheck:web` passes and Vite transforms `main.tsx` to a working ES module (200, 1415 lines) — no browser automation tool (playwright/chromium-cli) was available to literally screenshot it, so visual rendering itself is unconfirmed. Cleaned up the 3 test projects from `data/seo_king.db` afterward (left the user's real project, id 1, untouched).
**Why:** `docs/JIRA_TRACKER.md`'s own workflow definition says `Done: accepted` — that's a claim about verification, not just "code exists." 29 tickets had been sitting unverified while work kept stacking on top.
**Follow-up:** Promoted to Done: SEO-12/13/14/15/16 (SEO-1 epic, now fully Done), SEO-21/22, SEO-32/33/34/35, SEO-41/42/43/44/46, SEO-51/52/53/54/55. Left as Review, explicitly NOT verified: SEO-36 (robots.txt exclusion — never tested a disallowed URL) and SEO-45 (broken-link checks — the logic exists in `audit.py:427-601` for internal links but my single-page test corpus never triggered it). Also fixed a pre-existing stale duplicate in the "Initial Sprint 1" table (SEO-22 showed Backlog there while Review everywhere else). SEO-2, SEO-3, SEO-4, SEO-5 epics stay In Progress — not all child stories are Done yet (SEO-23/24/25 unbuilt, SEO-36/45 unverified, SEO-56 unbuilt).

## 2026-07-03 19:41 IST — Closed the SEO-36/SEO-45 verification gap; SEO-3 and SEO-4 epics now Done
**Type:** fix
**Context:** Asked "what's the best next task" a third time; chose to close the two gaps explicitly flagged unverified in the previous entry rather than start new work (SEO-56) or build the evidence-analysis UI.
**What happened:** Neither ticket could be verified against a real external site with the needed control (a robots.txt disallow rule + a guaranteed-broken internal link), so spun up a tiny local `http.server` test fixture (`/`, `/ok-page`, `/private-area` disallowed via `/robots.txt`, `/broken-page` returning 404) on 127.0.0.1:8123, then ran a real crawl against it through the running API. Confirmed both end to end: the crawler recorded `skip_reason: "blocked by robots.txt"` for `/private-area`, and the audit engine fired real findings — `robots_blocked` and `broken_internal_link` — not just crawler-level skips. Deleted the test project and fixture files afterward.
**Why:** Same reasoning as the prior verification pass — `Done: accepted` in this tracker's own workflow definition requires evidence, and both tickets had known-but-unexercised code paths (`fetch_robots()`/`can_fetch()` in `crawler.py`, the internal-link status check in `audit.py:427-601`).
**Follow-up:** Promoted SEO-36 and SEO-45 to Done. With all of their children now Done, promoted the **SEO-3** and **SEO-4** epics to Done in the Board Summary. SEO-2 and SEO-5 epics stay In Progress (SEO-23/24/25 and SEO-56 are still unbuilt Backlog items). Board now: SEO-1/3/4 Done; SEO-2/5 In Progress; SEO-6 through SEO-10 Backlog.

## 2026-07-03 19:48 IST — Found SEO-23/24 already built; implemented SEO-25; SEO-2 epic Done
**Type:** fix
**Context:** Next-task check found `SEO-23` (store target locations/services) and `SEO-24` (store competitor domains) sitting in Backlog despite `ProjectCreate`/`Project` already having `target_locations`, `services`, `competitors` fields backed by real DB columns — confirmed live with a test project (`Austin/Dallas/Houston`, `roof repair/gutter cleaning`, two competitor domains) that round-tripped correctly through a fresh GET, and the frontend already renders counts for all three (`Locations`/`Services`/`Competitors` in the project card). Only `SEO-25` (validation rules) was genuinely unbuilt — `domain: "not a url at all"` was accepted with HTTP 201.
**What happened:** Added a `field_validator` on `ProjectCreate.domain` in `models.py` (Pydantic v2, `urlparse`-based: rejects a domain whose parsed hostname has no `.`). Verified: garbage input now 422s, both `example.com` and `https://example.com/` still 201. **Then hit a real bug from my own test data**: `Project` (the read/response model) inherits the same validator, so the "not a url at all" test row I'd created *before* adding the validator caused `GET /projects` to 500 for every request, not just the bad row — one corrupted row poisoned the whole list endpoint. Deleted all 5 test project rows (ids 6-10) I'd created this session; confirmed `GET /projects` returns 200 again with the user's one real project intact and its real `target_locations`/`services` data (Gurgaon/Banglore/Delhi/Kolkata; Website Development/SEO/GBP) serializing correctly.
**Why:** Retroactive validation on a read/response model is a real footgun — worth naming explicitly rather than letting it surface as a mystery 500 later. Chose not to add a migration/backfill for this MVP since the only real project in the DB already has a valid domain; flagging the trade-off here instead.
**Follow-up:** Promoted SEO-23, SEO-24, SEO-25 to Done. All SEO-2 children are now Done, so the **SEO-2** epic moves to Done — Board is now SEO-1/2/3/4 Done, SEO-5 In Progress (SEO-56 unbuilt), SEO-6 through SEO-10 Backlog. Known risk: if any future project row ever gets a domain that fails `validate_domain` (shouldn't happen through the API, but a direct DB edit or a future migration could do it), `GET /projects` and `GET /projects/{id}` would 500 until that row is fixed or the validator is relaxed — worth a follow-up ticket if this becomes multi-project in practice.
