from urllib.parse import urlparse


INDEXABILITY_CATEGORY = "indexability"
METADATA_CATEGORY = "metadata"
TITLE_MIN_LENGTH = 30
TITLE_MAX_LENGTH = 60
DESCRIPTION_MIN_LENGTH = 70
DESCRIPTION_MAX_LENGTH = 160


def has_noindex(value: str) -> bool:
    return "noindex" in value.lower()


def normalize_for_compare(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    return parsed._replace(path=path, fragment="").geturl().lower()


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
            "url": page["final_url"] or page["requested_url"],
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

            if word_count == 0:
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
    for page in rows:
        if not is_auditable_html_page(page):
            continue
        value = normalized_text(page[field])
        if not value:
            continue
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


def analyze_audit_findings(connection, crawl_run_id: int) -> list[dict]:
    return [
        *analyze_indexability(connection, crawl_run_id),
        *analyze_metadata(connection, crawl_run_id),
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
