import json

from .audit import is_auditable_html_page, page_url
from .content_analysis import load_json
from .llm_page_analysis import get_or_analyze


QUESTION_STARTERS = (
    "can",
    "do",
    "does",
    "how",
    "is",
    "should",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
)


def question_headings(page) -> list[str]:
    headings = load_json(page["headings_json"], [])
    questions = []
    for heading in headings:
        if not isinstance(heading, dict):
            continue
        text = " ".join(heading.get("text", "").split())
        normalized = text.lower()
        if not text:
            continue
        if text.endswith("?") or normalized.startswith(QUESTION_STARTERS):
            questions.append(text)
    return questions


def analyze_answer_readiness(connection, crawl_run_id: int, settings) -> list[dict]:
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
        answer = get_or_analyze(crawl_run_id, page, project, settings)["answer"]
        score = int(answer.get("answer_score") or 0)
        analyses.append(
            {
                "crawl_page_id": page["id"],
                "url": page_url(page),
                "answer_score": score,
                "answer_grade": str(answer.get("answer_grade") or "weak"),
                "direct_answer_present": bool(answer.get("direct_answer_present", score >= 60)),
                "answer_location": str(answer.get("answer_location") or "missing"),
                "candidate_answer": str(answer.get("candidate_answer") or "")[:600],
                "question_headings": [str(item) for item in answer.get("question_headings") or []],
                "evidence": [str(item) for item in answer.get("evidence") or []]
                or ["No extractable direct answer pattern was found."],
                "recommendations": [str(item) for item in answer.get("recommendations") or []],
            }
        )
    return analyses


def save_answer_readiness(connection, crawl_run_id: int, analyses: list[dict]) -> None:
    connection.execute("DELETE FROM page_answer_analysis WHERE crawl_run_id = ?", (crawl_run_id,))
    connection.executemany(
        """
        INSERT INTO page_answer_analysis (
          crawl_run_id,
          crawl_page_id,
          url,
          answer_score,
          answer_grade,
          direct_answer_present,
          answer_location,
          candidate_answer,
          question_headings_json,
          evidence_json,
          recommendations_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                crawl_run_id,
                analysis["crawl_page_id"],
                analysis["url"],
                analysis["answer_score"],
                analysis["answer_grade"],
                int(analysis["direct_answer_present"]),
                analysis["answer_location"],
                analysis["candidate_answer"],
                json.dumps(analysis["question_headings"]),
                json.dumps(analysis["evidence"]),
                json.dumps(analysis["recommendations"]),
            )
            for analysis in analyses
        ],
    )
