import json
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

USER_AGENT = "SEO King Local Crawler/0.1"

# Google and Bing run these as separately-controllable crawler identities.
# Allowing one bot must never be assumed to allow another:
# https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers
# https://www.bing.com/webmasters/help/which-crawlers-does-bing-use-8c184ec0
# - Googlebot: primary crawler used for Google Search indexing/ranking.
# - Google-Extended: controls use of this site's content for Gemini/AI training,
#   separate from Google Search crawling and indexing.
# - Bingbot: primary crawler used for Bing Search indexing/ranking.
SEARCH_BOTS = ("Googlebot", "Google-Extended", "Bingbot")

# A blocked primary search crawler stops the site from being indexed at all -
# that is a critical finding. A blocked Google-Extended only opts the site out
# of AI training use and does not affect search visibility, so it is a lower
# severity, distinct from a search-indexing block.
CRITICAL_BOTS = ("Googlebot", "Bingbot")


def fetch_robots_text(client: httpx.Client, domain: str) -> str | None:
    parsed = urlparse(domain)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        response = client.get(robots_url)
        if response.status_code >= 400:
            return None
        return response.text
    except httpx.HTTPError:
        return None


def access_by_bot(robots_text: str | None, domain: str) -> dict[str, bool]:
    parser = RobotFileParser()
    parser.parse((robots_text or "").splitlines())
    return {bot: parser.can_fetch(bot, domain) for bot in SEARCH_BOTS}


def recommendations_for(robots_found: bool, access: dict[str, bool]) -> list[str]:
    if not robots_found:
        return [
            "No robots.txt was found, so all search engine bots are allowed by default."
        ]

    recommendations = []
    for bot in CRITICAL_BOTS:
        if not access[bot]:
            recommendations.append(
                f"{bot} is disallowed - this site cannot be crawled or indexed by "
                f"{'Google' if bot == 'Googlebot' else 'Bing'} Search. This is a critical finding."
            )
    if not access["Google-Extended"]:
        recommendations.append(
            "Google-Extended is disallowed - this site is opted out of Google's Gemini/AI "
            "training use while remaining eligible for normal Google Search indexing (if Googlebot is allowed)."
        )
    elif access["Googlebot"]:
        recommendations.append(
            "Google-Extended is allowed, so this site's content may be used for Gemini/AI "
            "training. Disallow Google-Extended (while keeping Googlebot allowed) to opt out of training use only."
        )
    if not recommendations:
        recommendations.append(
            "All major search engine bots are allowed. Review periodically as crawler policies evolve."
        )
    return recommendations


def severity_for_bot(bot: str) -> str:
    return "critical" if bot in CRITICAL_BOTS else "medium"


def check_search_bot_access(domain: str) -> dict:
    with httpx.Client(timeout=15, headers={"User-Agent": USER_AGENT}) as client:
        robots_text = fetch_robots_text(client, domain)

    robots_found = robots_text is not None
    access = access_by_bot(robots_text, domain)

    evidence = [
        f"robots.txt found: {'yes' if robots_found else 'no'}.",
        f"Googlebot (Google Search) allowed: {'yes' if access['Googlebot'] else 'no'}.",
        f"Google-Extended (Gemini/AI training) allowed: {'yes' if access['Google-Extended'] else 'no'}.",
        f"Bingbot (Bing Search) allowed: {'yes' if access['Bingbot'] else 'no'}.",
    ]

    return {
        "domain": domain,
        "robots_txt_found": robots_found,
        "googlebot_allowed": access["Googlebot"],
        "google_extended_allowed": access["Google-Extended"],
        "bingbot_allowed": access["Bingbot"],
        "evidence": evidence,
        "recommendations": recommendations_for(robots_found, access),
    }


def build_search_bot_findings(analysis: dict | None) -> list[dict]:
    if analysis is None or not analysis["robots_txt_found"]:
        return []

    domain = analysis["domain"]
    access = {
        "Googlebot": analysis["googlebot_allowed"],
        "Google-Extended": analysis["google_extended_allowed"],
        "Bingbot": analysis["bingbot_allowed"],
    }
    findings: list[dict] = []
    for bot, allowed in access.items():
        if allowed:
            continue
        findings.append(
            {
                "crawl_page_id": None,
                "category": "indexability",
                "finding_type": "search_bot_blocked",
                "severity": severity_for_bot(bot),
                "url": domain,
                "title": f"{bot} is blocked by robots.txt",
                "evidence": f"robots.txt for {domain} disallows {bot}.",
                "recommendation": (
                    f"Allow {bot} in robots.txt so this site can be crawled and indexed."
                    if bot in CRITICAL_BOTS
                    else f"Confirm blocking {bot} (AI training) is intentional; it does not affect search indexing."
                ),
            }
        )
    return findings


def analyze_search_bot_access(connection, crawl_run_id: int) -> dict | None:
    crawl_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE id = ?",
        (crawl_run_id,),
    ).fetchone()
    if crawl_run is None:
        return None
    project = connection.execute(
        "SELECT * FROM projects WHERE id = ?",
        (crawl_run["project_id"],),
    ).fetchone()
    if project is None:
        return None
    result = check_search_bot_access(project["domain"])
    result["crawl_run_id"] = crawl_run_id
    return result


def save_search_bot_access(connection, crawl_run_id: int, analysis: dict | None) -> None:
    connection.execute("DELETE FROM search_bot_access WHERE crawl_run_id = ?", (crawl_run_id,))
    if analysis is None:
        return
    connection.execute(
        """
        INSERT INTO search_bot_access (
          crawl_run_id,
          domain,
          robots_txt_found,
          googlebot_allowed,
          google_extended_allowed,
          bingbot_allowed,
          evidence_json,
          recommendations_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            crawl_run_id,
            analysis["domain"],
            int(analysis["robots_txt_found"]),
            int(analysis["googlebot_allowed"]),
            int(analysis["google_extended_allowed"]),
            int(analysis["bingbot_allowed"]),
            json.dumps(analysis["evidence"]),
            json.dumps(analysis["recommendations"]),
        ),
    )
