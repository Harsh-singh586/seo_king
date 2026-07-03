import json
from collections import Counter

from .database import split_lines


def load_json(value: str, fallback):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def zero_coverage_topics(project, entity_rows) -> list[dict]:
    declared_services = split_lines(project["services"])
    declared_locations = split_lines(project["target_locations"])
    covered_services: set[str] = set()
    covered_locations: set[str] = set()
    for row in entity_rows:
        covered_services.update(load_json(row["matched_services_json"], []))
        covered_locations.update(load_json(row["matched_locations_json"], []))

    gaps = []
    for service in declared_services:
        if service not in covered_services:
            gaps.append(
                {
                    "topic": service,
                    "topic_type": "service",
                    "reason": "No crawled page mentions this declared service.",
                }
            )
    for location in declared_locations:
        if location not in covered_locations:
            gaps.append(
                {
                    "topic": location,
                    "topic_type": "location",
                    "reason": "No crawled page mentions this declared location.",
                }
            )
    return gaps


def aggregated_missing_entities(entity_rows, exclude: set[str], limit: int = 15) -> list[dict]:
    counter: Counter = Counter()
    total_pages = len(entity_rows)
    for row in entity_rows:
        for entity in load_json(row["missing_entities_json"], []):
            if entity not in exclude:
                counter[entity] += 1
    return [
        {"topic": entity, "missing_page_count": count, "total_pages": total_pages}
        for entity, count in counter.most_common(limit)
    ]


def aggregated_missing_questions(faq_rows, limit: int = 15) -> list[dict]:
    counter: Counter = Counter()
    total_pages = len(faq_rows)
    for row in faq_rows:
        for question in load_json(row["missing_questions_json"], []):
            counter[question] += 1
    return [
        {"question": question, "missing_page_count": count, "total_pages": total_pages}
        for question, count in counter.most_common(limit)
    ]


def recommendations_for(
    zero_coverage: list[dict],
    missing_entities: list[dict],
    missing_questions: list[dict],
) -> list[str]:
    recommendations = []
    if zero_coverage:
        sample = ", ".join(item["topic"] for item in zero_coverage[:3])
        recommendations.append(
            f"Create or update pages for declared topics with zero coverage: {sample}."
        )
    if missing_entities:
        sample = ", ".join(item["topic"] for item in missing_entities[:3])
        recommendations.append(f"Reinforce these recurring under-covered entities across pages: {sample}.")
    if missing_questions:
        sample = "; ".join(item["question"] for item in missing_questions[:3])
        recommendations.append(f"Answer these recurring uncovered questions: {sample}.")
    if not recommendations:
        recommendations.append("No significant topic or question gaps found in the latest crawl.")
    return recommendations


def analyze_topic_research_for_run(connection, crawl_run_id: int) -> dict | None:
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

    entity_rows = connection.execute(
        "SELECT * FROM page_entity_analysis WHERE crawl_run_id = ?",
        (crawl_run_id,),
    ).fetchall()
    faq_rows = connection.execute(
        "SELECT * FROM page_faq_analysis WHERE crawl_run_id = ?",
        (crawl_run_id,),
    ).fetchall()

    zero_coverage = zero_coverage_topics(project, entity_rows)
    exclude = {item["topic"] for item in zero_coverage}
    missing_entities = aggregated_missing_entities(entity_rows, exclude)
    missing_questions = aggregated_missing_questions(faq_rows)

    evidence = [
        f"{len(entity_rows)} page(s) analyzed for entity coverage.",
        f"{len(faq_rows)} page(s) analyzed for FAQ coverage.",
        f"{len(zero_coverage)} declared service/location term(s) with zero page coverage.",
        f"{len(missing_entities)} recurring under-covered entity term(s) found.",
        f"{len(missing_questions)} recurring uncovered question(s) found.",
    ]

    return {
        "project_id": project["id"],
        "crawl_run_id": crawl_run_id,
        "zero_coverage_topics": zero_coverage,
        "missing_entities": missing_entities,
        "missing_questions": missing_questions,
        "evidence": evidence,
        "recommendations": recommendations_for(zero_coverage, missing_entities, missing_questions),
    }


def analyze_topic_research(connection, project_id: int) -> dict | None:
    latest_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    if latest_run is None:
        return None
    return analyze_topic_research_for_run(connection, latest_run["id"])
