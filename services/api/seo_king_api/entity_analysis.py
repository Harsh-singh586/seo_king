import json
from urllib.parse import urlparse

from .audit import is_auditable_html_page, page_url
from .content_analysis import load_json, normalize_text
from .database import split_lines
from .llm_page_analysis import get_or_analyze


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


def analyze_entity_clarity(connection, crawl_run_id: int, settings) -> list[dict]:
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
    analyses = []
    for page in pages:
        if not is_auditable_html_page(page):
            continue
        entity = get_or_analyze(crawl_run_id, page, project, settings)["entity"]
        analyses.append(
            {
                "crawl_page_id": page["id"],
                "url": page_url(page),
                "entity_score": int(entity.get("entity_score") or 0),
                "entity_grade": str(entity.get("entity_grade") or "weak"),
                "primary_entity": str(entity.get("primary_entity") or ""),
                "matched_services": [str(item) for item in entity.get("matched_services") or []],
                "matched_locations": [str(item) for item in entity.get("matched_locations") or []],
                "schema_types": [str(item) for item in entity.get("schema_types") or []][:8],
                "topic_terms": [str(item) for item in entity.get("topic_terms") or []],
                "missing_entities": [str(item) for item in entity.get("missing_entities") or []],
                "evidence": [str(item) for item in entity.get("evidence") or []],
                "recommendations": [str(item) for item in entity.get("recommendations") or []],
            }
        )
    return analyses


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
