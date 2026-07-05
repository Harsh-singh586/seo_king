import json
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

USER_AGENT = "SEO King Local Crawler/0.1"

# OpenAI documents these as three separate, independently-controllable crawlers:
# https://platform.openai.com/docs/bots
# - OAI-SearchBot: surfaces the site in ChatGPT search features.
# - GPTBot: crawls content that may be used to train foundation models.
# - ChatGPT-User: user-triggered actions, not automatic crawling.
# Anthropic's ClaudeBot (https://docs.anthropic.com/en/docs/claude-bot) crawls content that may be
# used to train Claude and to answer citations. Perplexity's PerplexityBot
# (https://docs.perplexity.ai/guides/bots) crawls content surfaced in Perplexity's AI answers -
# both explicitly named in the seo-strategy-guide.md review (2026-07-04) as GEO-relevant crawlers
# alongside the OpenAI bots already checked here.
AI_CRAWLERS = ("OAI-SearchBot", "GPTBot", "ChatGPT-User", "ClaudeBot", "PerplexityBot")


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
    return {bot: parser.can_fetch(bot, domain) for bot in AI_CRAWLERS}


def recommendations_for(robots_found: bool, access: dict[str, bool]) -> list[str]:
    if not robots_found:
        return [
            "No robots.txt was found, so all AI crawlers are allowed by default. "
            "Add a robots.txt if you want to opt out of AI training crawling."
        ]

    recommendations = []
    if not access["OAI-SearchBot"]:
        recommendations.append(
            "OAI-SearchBot is disallowed - this site will not appear in ChatGPT search answers. "
            "Allow it if ChatGPT search visibility is desired."
        )
    if access["GPTBot"]:
        recommendations.append(
            "GPTBot is allowed, so this site's content may be used to train OpenAI's models. "
            "Disallow GPTBot (while keeping OAI-SearchBot allowed) if training use should be opted out."
        )
    elif access["OAI-SearchBot"]:
        recommendations.append(
            "GPTBot is disallowed while OAI-SearchBot is allowed - this site is opted out of AI "
            "training while remaining visible in ChatGPT search, matching OpenAI's documented split-policy example."
        )
    if not access["ChatGPT-User"]:
        recommendations.append(
            "ChatGPT-User is disallowed - user-triggered ChatGPT actions against this site will be blocked."
        )
    if not access["ClaudeBot"]:
        recommendations.append(
            "ClaudeBot is disallowed - this site cannot be crawled for Claude training or citations. "
            "Allow it if visibility in Claude's answers is desired."
        )
    if not access["PerplexityBot"]:
        recommendations.append(
            "PerplexityBot is disallowed - this site will not be crawled for Perplexity's AI answers. "
            "Allow it if visibility in Perplexity search results is desired."
        )
    if not recommendations:
        recommendations.append(
            "All documented AI crawlers (OpenAI, Anthropic, Perplexity) are allowed. Review "
            "periodically as AI crawler policies evolve."
        )
    return recommendations


def check_ai_crawler_access(domain: str) -> dict:
    with httpx.Client(timeout=15, headers={"User-Agent": USER_AGENT}) as client:
        robots_text = fetch_robots_text(client, domain)

    robots_found = robots_text is not None
    access = access_by_bot(robots_text, domain)

    evidence = [
        f"robots.txt found: {'yes' if robots_found else 'no'}.",
        f"OAI-SearchBot (ChatGPT search visibility) allowed: {'yes' if access['OAI-SearchBot'] else 'no'}.",
        f"GPTBot (AI training) allowed: {'yes' if access['GPTBot'] else 'no'}.",
        f"ChatGPT-User (user-triggered actions) allowed: {'yes' if access['ChatGPT-User'] else 'no'}.",
        f"ClaudeBot (Anthropic training/citations) allowed: {'yes' if access['ClaudeBot'] else 'no'}.",
        f"PerplexityBot (Perplexity AI answers) allowed: {'yes' if access['PerplexityBot'] else 'no'}.",
    ]

    return {
        "domain": domain,
        "robots_txt_found": robots_found,
        "oai_searchbot_allowed": access["OAI-SearchBot"],
        "gptbot_allowed": access["GPTBot"],
        "chatgpt_user_allowed": access["ChatGPT-User"],
        "claudebot_allowed": access["ClaudeBot"],
        "perplexitybot_allowed": access["PerplexityBot"],
        "evidence": evidence,
        "recommendations": recommendations_for(robots_found, access),
    }


def analyze_ai_crawler_access(connection, crawl_run_id: int) -> dict | None:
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
    result = check_ai_crawler_access(project["domain"])
    result["crawl_run_id"] = crawl_run_id
    return result


def save_ai_crawler_access(connection, crawl_run_id: int, analysis: dict | None) -> None:
    connection.execute("DELETE FROM ai_crawler_access WHERE crawl_run_id = ?", (crawl_run_id,))
    if analysis is None:
        return
    connection.execute(
        """
        INSERT INTO ai_crawler_access (
          crawl_run_id,
          domain,
          robots_txt_found,
          oai_searchbot_allowed,
          gptbot_allowed,
          chatgpt_user_allowed,
          claudebot_allowed,
          perplexitybot_allowed,
          evidence_json,
          recommendations_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            crawl_run_id,
            analysis["domain"],
            int(analysis["robots_txt_found"]),
            int(analysis["oai_searchbot_allowed"]),
            int(analysis["gptbot_allowed"]),
            int(analysis["chatgpt_user_allowed"]),
            int(analysis["claudebot_allowed"]),
            int(analysis["perplexitybot_allowed"]),
            json.dumps(analysis["evidence"]),
            json.dumps(analysis["recommendations"]),
        ),
    )
