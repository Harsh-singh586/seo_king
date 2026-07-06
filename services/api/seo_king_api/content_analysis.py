import json

from .audit import is_auditable_html_page, page_url
from .llm_page_analysis import get_or_analyze


def load_json(value: str, fallback):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def normalize_text(value: str) -> str:
    return " ".join(value.lower().split())


def analyze_page_content(connection, crawl_run_id: int, settings) -> list[dict]:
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
        content = get_or_analyze(crawl_run_id, page, project, settings)["content"]
        analyses.append(
            {
                "crawl_page_id": page["id"],
                "url": page_url(page),
                "page_purpose": str(content.get("page_purpose") or "general_page"),
                "search_intent": str(content.get("search_intent") or "informational"),
                "confidence": float(content.get("confidence") or 0.5),
                "primary_topic": str(content.get("primary_topic") or ""),
                "evidence": [str(item) for item in content.get("evidence") or []],
            }
        )
    return analyses


def save_page_content_analysis(connection, crawl_run_id: int, analyses: list[dict]) -> None:
    connection.execute("DELETE FROM page_content_analysis WHERE crawl_run_id = ?", (crawl_run_id,))
    connection.executemany(
        """
        INSERT INTO page_content_analysis (
          crawl_run_id,
          crawl_page_id,
          url,
          page_purpose,
          search_intent,
          confidence,
          primary_topic,
          evidence_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                crawl_run_id,
                analysis["crawl_page_id"],
                analysis["url"],
                analysis["page_purpose"],
                analysis["search_intent"],
                analysis["confidence"],
                analysis["primary_topic"],
                json.dumps(analysis["evidence"]),
            )
            for analysis in analyses
        ],
    )
