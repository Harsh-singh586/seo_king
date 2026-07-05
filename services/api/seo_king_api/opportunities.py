from .topic_research import analyze_topic_research_for_run


IMPACT_BY_SEVERITY = {"critical": "high", "high": "high", "medium": "medium", "low": "low"}
IMPACT_RANK = {"high": 0, "medium": 1, "low": 2}
EFFORT_RANK = {"low": 0, "medium": 1, "high": 2}

# Effort is a heuristic estimate of how much work fixing a given finding type
# typically takes: a metadata/robots.txt edit is low effort, a rendering or
# infrastructure fix is high effort. Defaults to "medium" for unmapped types.
EFFORT_BY_FINDING_TYPE = {
    "missing_title": "low",
    "title_too_short": "low",
    "title_too_long": "low",
    "duplicate_title": "low",
    "missing_meta_description": "low",
    "meta_description_too_short": "low",
    "meta_description_too_long": "low",
    "duplicate_meta_description": "low",
    "missing_canonical": "low",
    "canonical_points_elsewhere": "low",
    "meta_noindex": "low",
    "header_noindex": "low",
    "robots_blocked": "low",
    "search_bot_blocked": "low",
    "redirected_url": "medium",
    "skipped_url": "medium",
    "client_error": "medium",
    "orphan_page": "medium",
    "weak_incoming_internal_links": "medium",
    "no_outgoing_internal_links": "medium",
    "internal_links_to_problem_page": "medium",
    "internal_links_to_redirect": "medium",
    "internal_link_to_skipped_url": "medium",
    "broken_internal_link": "medium",
    "thin_content": "medium",
    "server_error": "high",
    "missing_status": "high",
    "fetch_error": "high",
    "empty_html": "high",
    "js_rendering_required": "high",
    "internal_link_to_fetch_error": "high",
    "internal_link_to_server_error": "high",
    "internal_link_to_missing_status": "high",
}
# Not actionable on their own - a note, not a task.
EXCLUDED_FINDING_TYPES = {"external_links_not_checked"}


def build_finding_opportunity(finding) -> dict | None:
    finding_type = finding["finding_type"]
    if finding_type in EXCLUDED_FINDING_TYPES:
        return None
    return {
        "task_type": "audit_finding",
        "category": finding["category"],
        "title": finding["title"],
        "impact": IMPACT_BY_SEVERITY.get(finding["severity"], "medium"),
        "effort": EFFORT_BY_FINDING_TYPE.get(finding_type, "medium"),
        "evidence": finding["evidence"],
        "target_url": finding["url"],
        "source_finding_type": finding_type,
    }


def impact_for_question_gap(gap: dict) -> str:
    if gap["total_pages"] == 0:
        return "medium"
    ratio = gap["missing_page_count"] / gap["total_pages"]
    if ratio >= 0.75:
        return "high"
    if ratio >= 0.4:
        return "medium"
    return "low"


def build_topic_gap_opportunities(topic_research: dict | None) -> list[dict]:
    if topic_research is None:
        return []

    opportunities = []
    for gap in topic_research["zero_coverage_topics"]:
        opportunities.append(
            {
                "task_type": "topic_gap",
                "category": "content_gap",
                "title": f"Create or update a page covering: {gap['topic']}",
                "impact": "high",
                "effort": "high",
                "evidence": gap["reason"],
                "target_url": "",
                "source_finding_type": "zero_coverage_topic",
            }
        )
    for gap in topic_research["missing_entities"]:
        opportunities.append(
            {
                "task_type": "topic_gap",
                "category": "content_gap",
                "title": f"Reinforce under-covered topic: {gap['topic']}",
                "impact": impact_for_question_gap(gap),
                "effort": "medium",
                "evidence": f"Missing on {gap['missing_page_count']} of {gap['total_pages']} analyzed page(s).",
                "target_url": "",
                "source_finding_type": "missing_entity",
            }
        )
    for gap in topic_research["missing_questions"]:
        opportunities.append(
            {
                "task_type": "question_gap",
                "category": "content_gap",
                "title": f"Answer: {gap['question']}",
                "impact": impact_for_question_gap(gap),
                "effort": "medium",
                "evidence": f"Missing on {gap['missing_page_count']} of {gap['total_pages']} analyzed page(s).",
                "target_url": "",
                "source_finding_type": "missing_question",
            }
        )
    for gap in topic_research["audience_landing_page_gaps"]:
        opportunities.append(
            {
                "task_type": "topic_gap",
                "category": "content_gap",
                "title": f"Create an audience-specific landing page for: {gap['topic']}",
                "impact": "medium",
                "effort": "high",
                "evidence": gap["reason"],
                "target_url": "",
                "source_finding_type": "audience_landing_page_gap",
            }
        )
    return opportunities


def sort_key(opportunity: dict) -> tuple[int, int]:
    return (
        IMPACT_RANK.get(opportunity["impact"], 1),
        EFFORT_RANK.get(opportunity["effort"], 1),
    )


def analyze_opportunities_for_run(connection, crawl_run_id: int) -> list[dict]:
    crawl_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE id = ?",
        (crawl_run_id,),
    ).fetchone()
    if crawl_run is None:
        return []

    finding_rows = connection.execute(
        "SELECT * FROM audit_findings WHERE crawl_run_id = ?",
        (crawl_run_id,),
    ).fetchall()
    opportunities = [
        opportunity
        for opportunity in (build_finding_opportunity(finding) for finding in finding_rows)
        if opportunity is not None
    ]

    topic_research = analyze_topic_research_for_run(connection, crawl_run_id)
    opportunities.extend(build_topic_gap_opportunities(topic_research))

    opportunities.sort(key=sort_key)
    return opportunities


def analyze_opportunities_for_project(connection, project_id: int) -> list[dict]:
    latest_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    if latest_run is None:
        return []
    return analyze_opportunities_for_run(connection, latest_run["id"])
