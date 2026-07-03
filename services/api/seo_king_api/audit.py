from urllib.parse import urlparse


INDEXABILITY_CATEGORY = "indexability"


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
) -> None:
    findings.append(
        {
            "crawl_page_id": page["id"],
            "category": INDEXABILITY_CATEGORY,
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
