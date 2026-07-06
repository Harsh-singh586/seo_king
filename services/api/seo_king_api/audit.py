import json
from urllib.parse import urlparse


INDEXABILITY_CATEGORY = "indexability"
METADATA_CATEGORY = "metadata"
INTERNAL_LINK_CATEGORY = "internal_links"
LINK_HEALTH_CATEGORY = "link_health"
PAGE_HEALTH_CATEGORY = "page_health"
TITLE_MIN_LENGTH = 30
TITLE_MAX_LENGTH = 60
DESCRIPTION_MIN_LENGTH = 70
DESCRIPTION_MAX_LENGTH = 160
WEAK_INCOMING_LINK_THRESHOLD = 2
RESPONSE_TIME_MEDIUM_MS = 3000
RESPONSE_TIME_HIGH_MS = 6000


def has_noindex(value: str) -> bool:
    return "noindex" in value.lower()


def normalize_for_compare(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    return parsed._replace(path=path, fragment="").geturl().lower()


def page_url(page) -> str:
    return page["final_url"] or page["requested_url"]


def add_finding(
    findings: list[dict],
    page,
    finding_type: str,
    severity: str,
    title: str,
    evidence: str,
    recommendation: str,
    category: str = INDEXABILITY_CATEGORY,
) -> None:
    findings.append(
        {
            "crawl_page_id": page["id"],
            "category": category,
            "finding_type": finding_type,
            "severity": severity,
            "url": page_url(page),
            "title": title,
            "evidence": evidence,
            "recommendation": recommendation,
        }
    )


def analyze_indexability(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT *
        FROM crawl_pages
        WHERE crawl_run_id = ?
        ORDER BY depth ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    findings: list[dict] = []

    for page in rows:
        url = page["final_url"] or page["requested_url"]
        status_code = page["status_code"]
        skip_reason = page["skip_reason"]
        error = page["error"]
        meta_robots = page["meta_robots"]
        x_robots_tag = page["x_robots_tag"]
        canonical_url = page["canonical_url"]
        word_count = page["word_count"]
        content_type = page["content_type"]

        if skip_reason == "blocked by robots.txt":
            add_finding(
                findings,
                page,
                "robots_blocked",
                "high",
                "URL blocked by robots.txt",
                f"{url} was skipped because robots.txt disallows crawling.",
                "Allow crawling for pages that should be audited and eligible for search indexing.",
            )
            continue

        if skip_reason:
            add_finding(
                findings,
                page,
                "skipped_url",
                "medium",
                "URL skipped during crawl",
                f"{url} was skipped: {skip_reason}.",
                "Review whether this URL should be part of the SEO crawl and adjust crawl rules if needed.",
            )
            continue

        if error:
            add_finding(
                findings,
                page,
                "fetch_error",
                "high",
                "URL could not be fetched",
                f"{url} returned crawler error: {error}.",
                "Check server availability, DNS, TLS, firewall, and bot handling for this URL.",
            )
            continue

        if status_code is None:
            add_finding(
                findings,
                page,
                "missing_status",
                "high",
                "Missing HTTP status",
                f"{url} did not produce a status code.",
                "Re-crawl the URL and confirm the server returns a valid HTTP response.",
            )
        elif status_code >= 500:
            add_finding(
                findings,
                page,
                "server_error",
                "critical",
                "Server error blocks indexing",
                f"{url} returned HTTP {status_code}.",
                "Fix the server error so crawlers and users can access the page.",
            )
        elif status_code >= 400:
            add_finding(
                findings,
                page,
                "client_error",
                "high",
                "Client error blocks indexing",
                f"{url} returned HTTP {status_code}.",
                "Fix the URL, restore the page, redirect it, or remove internal links pointing to it.",
            )
        elif status_code >= 300:
            add_finding(
                findings,
                page,
                "redirected_url",
                "medium",
                "Redirected URL found",
                f"{page['requested_url']} returned HTTP {status_code} and ended at {page['final_url']}.",
                "Link internally to the final canonical destination to reduce crawl waste.",
            )

        if has_noindex(meta_robots):
            add_finding(
                findings,
                page,
                "meta_noindex",
                "critical",
                "Meta robots noindex found",
                f"{url} has meta robots value: {meta_robots}.",
                "Remove noindex if this page should appear in search results.",
            )

        if has_noindex(x_robots_tag):
            add_finding(
                findings,
                page,
                "header_noindex",
                "critical",
                "X-Robots-Tag noindex found",
                f"{url} has X-Robots-Tag value: {x_robots_tag}.",
                "Remove the noindex header if this page should appear in search results.",
            )

        if "text/html" in content_type.lower() and status_code and status_code < 400:
            if not canonical_url:
                add_finding(
                    findings,
                    page,
                    "missing_canonical",
                    "low",
                    "Canonical tag missing",
                    f"{url} does not declare a canonical URL.",
                    "Add a self-referencing canonical unless another URL is intentionally preferred.",
                )
            elif normalize_for_compare(canonical_url) != normalize_for_compare(url):
                add_finding(
                    findings,
                    page,
                    "canonical_points_elsewhere",
                    "medium",
                    "Canonical points to another URL",
                    f"{url} canonicalizes to {canonical_url}.",
                    "Confirm this is intentional. If the page should rank independently, use a self-referencing canonical.",
                )

            if word_count < 100 and page["js_mount_point"] and page["script_tag_count"] > 0:
                add_finding(
                    findings,
                    page,
                    "js_rendering_required",
                    "medium",
                    "Page may require JavaScript rendering",
                    f"{url} has only {word_count} extracted word(s) alongside a JS mount point "
                    f"(#{page['js_mount_point']}) and {page['script_tag_count']} bundled script tag(s), "
                    "suggesting content is rendered client-side rather than actually thin.",
                    "Add server-side rendering, static prerendering, or a headless-browser crawl mode "
                    "so this content is visible to crawlers that do not execute JavaScript.",
                )
            elif word_count == 0:
                add_finding(
                    findings,
                    page,
                    "empty_html",
                    "high",
                    "No visible text extracted",
                    f"{url} returned HTML but no visible text was extracted.",
                    "Confirm important content is present in crawlable HTML or add rendering support for this page.",
                )
            elif word_count < 100:
                add_finding(
                    findings,
                    page,
                    "thin_content",
                    "medium",
                    "Very little visible text",
                    f"{url} has only {word_count} extracted words.",
                    "Review whether the page has enough unique, helpful content to merit indexing.",
                )

    return findings


def is_successful_html_page(page) -> bool:
    status_code = page["status_code"]
    return (
        not page["skip_reason"]
        and not page["error"]
        and status_code is not None
        and status_code < 400
        and "text/html" in page["content_type"].lower()
    )


def is_auditable_html_page(page) -> bool:
    if page["skip_reason"] or page["error"]:
        return False
    status_code = page["status_code"]
    if status_code is None or status_code >= 400:
        return False
    return "text/html" in page["content_type"].lower()


def normalized_text(value: str) -> str:
    return " ".join(value.lower().split())


def find_duplicates(rows, field: str) -> dict[str, list]:
    groups: dict[str, list] = {}
    seen_final_urls: dict[str, set[str]] = {}
    for page in rows:
        if not is_auditable_html_page(page):
            continue
        value = normalized_text(page[field])
        if not value:
            continue
        # A page whose final_url (post-redirect) matches one already in this
        # group is the same rendered page reached by a second request URL
        # (e.g. /index.html redirecting to /) - not a second page that
        # independently happens to share this title/description.
        final_url = page["final_url"] or page["requested_url"]
        seen = seen_final_urls.setdefault(value, set())
        if final_url in seen:
            continue
        seen.add(final_url)
        groups.setdefault(value, []).append(page)
    return {value: pages for value, pages in groups.items() if len(pages) > 1}


def analyze_metadata(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT *
        FROM crawl_pages
        WHERE crawl_run_id = ?
        ORDER BY depth ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    findings: list[dict] = []
    duplicate_titles = find_duplicates(rows, "title")
    duplicate_descriptions = find_duplicates(rows, "meta_description")

    for page in rows:
        if not is_auditable_html_page(page):
            continue

        url = page["final_url"] or page["requested_url"]
        title = page["title"].strip()
        description = page["meta_description"].strip()

        if not title:
            add_finding(
                findings,
                page,
                "missing_title",
                "high",
                "Missing title tag",
                f"{url} does not have a title tag.",
                "Add a unique, descriptive title that reflects the page purpose and primary query intent.",
                METADATA_CATEGORY,
            )
        elif len(title) < TITLE_MIN_LENGTH:
            add_finding(
                findings,
                page,
                "title_too_short",
                "medium",
                "Title may be too short",
                f"{url} has a {len(title)} character title: {title}.",
                "Expand the title so it clearly describes the page and includes the primary topic or service.",
                METADATA_CATEGORY,
            )
        elif len(title) > TITLE_MAX_LENGTH:
            add_finding(
                findings,
                page,
                "title_too_long",
                "medium",
                "Title may be too long",
                f"{url} has a {len(title)} character title: {title}.",
                "Shorten the title to keep the most important words visible in search results.",
                METADATA_CATEGORY,
            )

        title_key = normalized_text(title)
        if title_key and title_key in duplicate_titles:
            duplicate_urls = ", ".join(
                (item["final_url"] or item["requested_url"]) for item in duplicate_titles[title_key][:4]
            )
            add_finding(
                findings,
                page,
                "duplicate_title",
                "medium",
                "Duplicate title tag",
                f"{url} shares this title with {len(duplicate_titles[title_key]) - 1} other page(s): {duplicate_urls}.",
                "Make each title unique so search engines can distinguish page purpose and intent.",
                METADATA_CATEGORY,
            )

        if not description:
            add_finding(
                findings,
                page,
                "missing_meta_description",
                "medium",
                "Missing meta description",
                f"{url} does not have a meta description.",
                "Add a concise description that summarizes the page and gives searchers a reason to click.",
                METADATA_CATEGORY,
            )
        elif len(description) < DESCRIPTION_MIN_LENGTH:
            add_finding(
                findings,
                page,
                "meta_description_too_short",
                "low",
                "Meta description may be too short",
                f"{url} has a {len(description)} character meta description.",
                "Add enough detail to summarize the page value while staying concise.",
                METADATA_CATEGORY,
            )
        elif len(description) > DESCRIPTION_MAX_LENGTH:
            add_finding(
                findings,
                page,
                "meta_description_too_long",
                "low",
                "Meta description may be too long",
                f"{url} has a {len(description)} character meta description.",
                "Trim the description so the most important message is likely to appear in search snippets.",
                METADATA_CATEGORY,
            )

        description_key = normalized_text(description)
        if description_key and description_key in duplicate_descriptions:
            duplicate_urls = ", ".join(
                (item["final_url"] or item["requested_url"])
                for item in duplicate_descriptions[description_key][:4]
            )
            add_finding(
                findings,
                page,
                "duplicate_meta_description",
                "low",
                "Duplicate meta description",
                f"{url} shares this meta description with {len(duplicate_descriptions[description_key]) - 1} other page(s): {duplicate_urls}.",
                "Write a unique description for each important page to match its specific search intent.",
                METADATA_CATEGORY,
            )

    return findings


def analyze_internal_links(connection, crawl_run_id: int) -> list[dict]:
    pages = connection.execute(
        """
        SELECT *
        FROM crawl_pages
        WHERE crawl_run_id = ?
        ORDER BY depth ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    internal_links = connection.execute(
        """
        SELECT *
        FROM crawl_links
        WHERE crawl_run_id = ? AND link_type = 'internal'
        """,
        (crawl_run_id,),
    ).fetchall()
    findings: list[dict] = []
    successful_pages = [page for page in pages if is_successful_html_page(page)]
    pages_by_url = {normalize_for_compare(page_url(page)): page for page in pages}
    successful_pages_by_url = {
        normalize_for_compare(page_url(page)): page for page in successful_pages
    }
    start_page = min(successful_pages, key=lambda page: (page["depth"], page["id"]), default=None)
    start_url = normalize_for_compare(page_url(start_page)) if start_page else ""

    incoming_counts: dict[str, int] = {url: 0 for url in successful_pages_by_url}
    outgoing_counts: dict[str, int] = {url: 0 for url in successful_pages_by_url}
    problematic_targets: dict[str, list[str]] = {}
    redirected_targets: dict[str, list[str]] = {}

    for link in internal_links:
        source_key = normalize_for_compare(link["source_url"])
        target_key = normalize_for_compare(link["target_url"])
        if source_key in outgoing_counts:
            outgoing_counts[source_key] += 1
        if target_key in incoming_counts and source_key != target_key:
            incoming_counts[target_key] += 1

        target_page = pages_by_url.get(target_key)
        if not target_page:
            continue
        if target_page["error"] or target_page["skip_reason"] or (
            target_page["status_code"] is not None and target_page["status_code"] >= 400
        ):
            problematic_targets.setdefault(target_key, []).append(link["source_url"])
        elif target_page["status_code"] is not None and 300 <= target_page["status_code"] < 400:
            redirected_targets.setdefault(target_key, []).append(link["source_url"])

    for url_key, page in successful_pages_by_url.items():
        url = page_url(page)
        incoming_count = incoming_counts.get(url_key, 0)
        outgoing_count = outgoing_counts.get(url_key, 0)

        if url_key != start_url and incoming_count == 0:
            add_finding(
                findings,
                page,
                "orphan_page",
                "high",
                "Orphan page found",
                f"{url} has no incoming internal links in this crawl.",
                "Add relevant internal links from navigation, hub pages, or related content so crawlers and users can discover it.",
                INTERNAL_LINK_CATEGORY,
            )
        elif url_key != start_url and incoming_count < WEAK_INCOMING_LINK_THRESHOLD:
            add_finding(
                findings,
                page,
                "weak_incoming_internal_links",
                "medium",
                "Weak incoming internal links",
                f"{url} has only {incoming_count} incoming internal link(s) in this crawl.",
                "Add contextual links from relevant pages to strengthen discoverability and topic relationships.",
                INTERNAL_LINK_CATEGORY,
            )

        if outgoing_count == 0:
            add_finding(
                findings,
                page,
                "no_outgoing_internal_links",
                "medium",
                "No outgoing internal links",
                f"{url} does not link to any other internal HTML page discovered in this crawl.",
                "Add helpful internal links to related services, articles, locations, or conversion pages.",
                INTERNAL_LINK_CATEGORY,
            )

    for target_key, sources in problematic_targets.items():
        target_page = pages_by_url[target_key]
        source_sample = ", ".join(sorted(set(sources))[:4])
        add_finding(
            findings,
            target_page,
            "internal_links_to_problem_page",
            "high",
            "Internal links point to a problem URL",
            f"{page_url(target_page)} is linked internally from {len(set(sources))} source page(s), including {source_sample}.",
            "Update or remove internal links that point to skipped, errored, or non-indexable destination URLs.",
            INTERNAL_LINK_CATEGORY,
        )

    for target_key, sources in redirected_targets.items():
        target_page = pages_by_url[target_key]
        source_sample = ", ".join(sorted(set(sources))[:4])
        add_finding(
            findings,
            target_page,
            "internal_links_to_redirect",
            "medium",
            "Internal links point to a redirected URL",
            f"{page_url(target_page)} receives internal links from {len(set(sources))} source page(s), including {source_sample}.",
            "Update internal links to point directly at the final destination URL.",
            INTERNAL_LINK_CATEGORY,
        )

    return findings


def build_pages_by_normalized_url(pages) -> dict[str, object]:
    pages_by_url = {}
    for page in pages:
        for url in (page["requested_url"], page["final_url"]):
            if url:
                pages_by_url[normalize_for_compare(url)] = page
    return pages_by_url


def analyze_link_health(connection, crawl_run_id: int) -> list[dict]:
    pages = connection.execute(
        """
        SELECT *
        FROM crawl_pages
        WHERE crawl_run_id = ?
        ORDER BY depth ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    links = connection.execute(
        """
        SELECT *
        FROM crawl_links
        WHERE crawl_run_id = ?
        ORDER BY id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    findings: list[dict] = []
    pages_by_url = build_pages_by_normalized_url(pages)
    external_counts_by_source: dict[str, int] = {}

    for link in links:
        source_key = normalize_for_compare(link["source_url"])
        source_page = pages_by_url.get(source_key)
        if not source_page:
            continue

        if link["link_type"] == "external":
            external_counts_by_source[source_key] = (
                external_counts_by_source.get(source_key, 0) + 1
            )
            continue

        if link["link_type"] != "internal":
            continue

        target_page = pages_by_url.get(normalize_for_compare(link["target_url"]))
        if not target_page:
            continue

        target_url = link["target_url"]
        status_code = target_page["status_code"]
        error = target_page["error"]
        skip_reason = target_page["skip_reason"]

        if error:
            add_finding(
                findings,
                source_page,
                "internal_link_to_fetch_error",
                "high",
                "Internal link points to an unfetchable URL",
                f"{page_url(source_page)} links to {target_url}, which returned crawler error: {error}.",
                "Fix the destination URL, restore access to it, or remove the internal link.",
                LINK_HEALTH_CATEGORY,
            )
        elif skip_reason:
            add_finding(
                findings,
                source_page,
                "internal_link_to_skipped_url",
                "medium",
                "Internal link points to a skipped URL",
                f"{page_url(source_page)} links to {target_url}, which was skipped: {skip_reason}.",
                "Review whether the destination should be crawlable. If it should not be crawled, "
                "avoid linking to it from important pages.",
                LINK_HEALTH_CATEGORY,
            )
        elif status_code is None:
            add_finding(
                findings,
                source_page,
                "internal_link_to_missing_status",
                "high",
                "Internal link points to a URL without a status",
                f"{page_url(source_page)} links to {target_url}, but the crawl did not record an HTTP status.",
                "Re-crawl the destination and confirm it returns a valid HTTP response.",
                LINK_HEALTH_CATEGORY,
            )
        elif status_code >= 500:
            add_finding(
                findings,
                source_page,
                "internal_link_to_server_error",
                "critical",
                "Internal link points to a server error",
                f"{page_url(source_page)} links to {target_url}, which returned HTTP {status_code}.",
                "Fix the server error or update the link to a working destination.",
                LINK_HEALTH_CATEGORY,
            )
        elif status_code >= 400:
            add_finding(
                findings,
                source_page,
                "broken_internal_link",
                "high",
                "Broken internal link found",
                f"{page_url(source_page)} links to {target_url}, which returned HTTP {status_code}.",
                "Update the link, restore the missing page, redirect the destination, or remove the link.",
                LINK_HEALTH_CATEGORY,
            )

    for source_key, count in external_counts_by_source.items():
        source_page = pages_by_url[source_key]
        add_finding(
            findings,
            source_page,
            "external_links_not_checked",
            "low",
            "External links were not validated",
            f"{page_url(source_page)} has {count} external link(s). This MVP crawl records them "
            "but does not fetch external domains.",
            "Review important external references manually or add external link validation in a "
            "future crawl mode.",
            LINK_HEALTH_CATEGORY,
        )

    return findings


def analyze_page_health(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT *
        FROM crawl_pages
        WHERE crawl_run_id = ?
        ORDER BY depth ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    findings: list[dict] = []

    for page in rows:
        if not is_auditable_html_page(page):
            continue

        url = page_url(page)
        fetch_duration_ms = page["fetch_duration_ms"]

        if fetch_duration_ms >= RESPONSE_TIME_HIGH_MS:
            add_finding(
                findings,
                page,
                "slow_response_time",
                "high",
                "Server response time is very slow",
                f"{url} took {fetch_duration_ms}ms to fetch.",
                "Investigate server/hosting performance - slow response time delays crawling and hurts "
                "Core Web Vitals.",
                PAGE_HEALTH_CATEGORY,
            )
        elif fetch_duration_ms >= RESPONSE_TIME_MEDIUM_MS:
            add_finding(
                findings,
                page,
                "slow_response_time",
                "medium",
                "Server response time is slow",
                f"{url} took {fetch_duration_ms}ms to fetch.",
                "Investigate server/hosting performance to bring response time down.",
                PAGE_HEALTH_CATEGORY,
            )

        headings = json.loads(page["headings_json"] or "[]")
        h1_count = sum(1 for heading in headings if heading.get("level") == "h1")

        if h1_count == 0:
            add_finding(
                findings,
                page,
                "missing_h1",
                "medium",
                "No H1 heading found",
                f"{url} has no H1 heading.",
                "Add a single, descriptive H1 heading that states the page's main topic.",
                PAGE_HEALTH_CATEGORY,
            )
        elif h1_count > 1:
            add_finding(
                findings,
                page,
                "multiple_h1",
                "low",
                "Multiple H1 headings found",
                f"{url} has {h1_count} H1 headings.",
                "Use a single H1 for the page's main topic and demote the rest to H2 or lower.",
                PAGE_HEALTH_CATEGORY,
            )

        images_missing_alt_count = page["images_missing_alt_count"]
        if images_missing_alt_count > 0:
            image_count = page["image_count"]
            add_finding(
                findings,
                page,
                "missing_image_alt_text",
                "low",
                "Images missing alt text",
                f"{url} has {images_missing_alt_count} of {image_count} image(s) missing alt text.",
                "Add descriptive alt text to every meaningful image for accessibility and image search.",
                PAGE_HEALTH_CATEGORY,
            )

    return findings


def analyze_audit_findings(connection, crawl_run_id: int) -> list[dict]:
    return [
        *analyze_indexability(connection, crawl_run_id),
        *analyze_metadata(connection, crawl_run_id),
        *analyze_internal_links(connection, crawl_run_id),
        *analyze_link_health(connection, crawl_run_id),
        *analyze_page_health(connection, crawl_run_id),
    ]


def save_audit_findings(connection, crawl_run_id: int, findings: list[dict]) -> None:
    connection.execute("DELETE FROM audit_findings WHERE crawl_run_id = ?", (crawl_run_id,))
    connection.executemany(
        """
        INSERT INTO audit_findings (
          crawl_run_id,
          crawl_page_id,
          category,
          finding_type,
          severity,
          url,
          title,
          evidence,
          recommendation
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                crawl_run_id,
                finding["crawl_page_id"],
                finding["category"],
                finding["finding_type"],
                finding["severity"],
                finding["url"],
                finding["title"],
                finding["evidence"],
                finding["recommendation"],
            )
            for finding in findings
        ],
    )
