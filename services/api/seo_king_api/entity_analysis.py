import json
import re
from collections import Counter
from urllib.parse import urlparse

from .audit import is_auditable_html_page, page_url
from .content_analysis import load_json, normalize_text
from .database import split_lines
from .faq_analysis import schema_types


STOP_WORDS = {
    "about",
    "after",
    "also",
    "and",
    "are",
    "best",
    "can",
    "for",
    "from",
    "have",
    "how",
    "into",
    "near",
    "our",
    "page",
    "that",
    "the",
    "this",
    "what",
    "when",
    "with",
    "your",
}


def page_text(page) -> str:
    headings = load_json(page["headings_json"], [])
    heading_text = " ".join(item.get("text", "") for item in headings if isinstance(item, dict))
    return normalize_text(
        " ".join(
            [
                page_url(page),
                page["title"],
                page["meta_description"],
                heading_text,
                page["extracted_text"][:6000],
            ]
        )
    )


def visible_topic_terms(page, limit: int = 10) -> list[str]:
    words = [
        word
        for word in re.findall(r"[a-z][a-z0-9]{2,}", page_text(page))
        if word not in STOP_WORDS and len(word) >= 4
    ]
    return [word for word, _ in Counter(words).most_common(limit)]


def matched_values(values: list[str], text: str) -> list[str]:
    return [value for value in values if value.lower() in text]


def brand_terms(project) -> list[str]:
    domain = urlparse(project["domain"]).netloc or urlparse(project["domain"]).path
    domain_name = domain.replace("www.", "").split(".")[0].replace("-", " ").strip()
    return [value for value in (project["name"], domain_name) if value]


def expected_entities(project, content_analysis) -> list[str]:
    entities = []
    entities.extend(split_lines(project["services"]))
    if content_analysis and content_analysis["search_intent"] == "local":
        entities.extend(split_lines(project["target_locations"]))
    if content_analysis and content_analysis["page_purpose"] in {"homepage", "about_page", "contact_page"}:
        entities.extend(brand_terms(project))
    unique = []
    for entity in entities:
        if entity and entity not in unique:
            unique.append(entity)
    return unique


def primary_entity_for(page, project, content_analysis, services: list[str], locations: list[str]) -> str:
    if services:
        return services[0]
    if locations:
        return locations[0]
    if content_analysis and content_analysis["primary_topic"]:
        return content_analysis["primary_topic"]
    return brand_terms(project)[0]


def grade_for_entity_score(score: int) -> str:
    if score >= 80:
        return "strong"
    if score >= 60:
        return "good"
    if score >= 40:
        return "needs_work"
    return "weak"


def recommendations_for(
    score: int,
    missing_entities: list[str],
    services: list[str],
    locations: list[str],
    schema: list[str],
) -> list[str]:
    recommendations = []
    if missing_entities:
        recommendations.append(f"Clarify these expected entities: {'; '.join(missing_entities[:3])}.")
    if not services:
        recommendations.append("Mention the relevant service or product in headings and body copy.")
    if not locations:
        recommendations.append("Mention target locations on local-intent pages where relevant.")
    if not schema:
        recommendations.append("Add relevant structured data so entities are easier to identify.")
    if score >= 80:
        recommendations.append("Keep entity mentions specific and reinforce them with proof, examples, and links.")
    return recommendations


def load_content_analysis_by_page(connection, crawl_run_id: int) -> dict[int, object]:
    rows = connection.execute(
        """
        SELECT *
        FROM page_content_analysis
        WHERE crawl_run_id = ?
        """,
        (crawl_run_id,),
    ).fetchall()
    return {row["crawl_page_id"]: row for row in rows}


def classify_entity_clarity(page, project, content_analysis) -> dict:
    text = page_text(page)
    services = matched_values(split_lines(project["services"]), text)
    locations = matched_values(split_lines(project["target_locations"]), text)
    brand_matches = matched_values(brand_terms(project), text)
    schema = schema_types(page)
    topic_terms = visible_topic_terms(page)
    expected = expected_entities(project, content_analysis)
    matched_expected = matched_values(expected, text)
    missing_entities = [entity for entity in expected if entity not in matched_expected]

    score = 0
    if expected:
        score += round((len(matched_expected) / len(expected)) * 35)
    if services:
        score += 20
    if locations:
        score += 15
    if brand_matches:
        score += 10
    if schema:
        score += 10
    if len(topic_terms) >= 6:
        score += 10
    score = min(100, score)

    evidence = [
        f"Matched {len(services)} service/entity term(s).",
        f"Matched {len(locations)} location term(s).",
        f"Found {len(schema)} schema type signal(s).",
        f"Extracted {len(topic_terms)} recurring topic term(s).",
    ]

    return {
        "crawl_page_id": page["id"],
        "url": page_url(page),
        "entity_score": score,
        "entity_grade": grade_for_entity_score(score),
        "primary_entity": primary_entity_for(page, project, content_analysis, services, locations),
        "matched_services": services,
        "matched_locations": locations,
        "schema_types": schema[:8],
        "topic_terms": topic_terms,
        "missing_entities": missing_entities,
        "evidence": evidence,
        "recommendations": recommendations_for(score, missing_entities, services, locations, schema),
    }


def analyze_entity_clarity(connection, crawl_run_id: int) -> list[dict]:
    crawl_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE id = ?",
        (crawl_run_id,),
    ).fetchone()
    if crawl_run is None:
        return []
    project = connection.execute(
        "SELECT * FROM projects WHERE id = ?",
        (crawl_run["project_id"],),
    ).fetchone()
    if project is None:
        return []
    pages = connection.execute(
        """
        SELECT *
        FROM crawl_pages
        WHERE crawl_run_id = ?
        ORDER BY depth ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    content_by_page = load_content_analysis_by_page(connection, crawl_run_id)
    return [
        classify_entity_clarity(page, project, content_by_page.get(page["id"]))
        for page in pages
        if is_auditable_html_page(page)
    ]


def save_entity_clarity(connection, crawl_run_id: int, analyses: list[dict]) -> None:
    connection.execute("DELETE FROM page_entity_analysis WHERE crawl_run_id = ?", (crawl_run_id,))
    connection.executemany(
        """
        INSERT INTO page_entity_analysis (
          crawl_run_id,
          crawl_page_id,
          url,
          entity_score,
          entity_grade,
          primary_entity,
          matched_services_json,
          matched_locations_json,
          schema_types_json,
          topic_terms_json,
          missing_entities_json,
          evidence_json,
          recommendations_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                crawl_run_id,
                analysis["crawl_page_id"],
                analysis["url"],
                analysis["entity_score"],
                analysis["entity_grade"],
                analysis["primary_entity"],
                json.dumps(analysis["matched_services"]),
                json.dumps(analysis["matched_locations"]),
                json.dumps(analysis["schema_types"]),
                json.dumps(analysis["topic_terms"]),
                json.dumps(analysis["missing_entities"]),
                json.dumps(analysis["evidence"]),
                json.dumps(analysis["recommendations"]),
            )
            for analysis in analyses
        ],
    )
