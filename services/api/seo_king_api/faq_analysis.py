import json
import re

from .audit import is_auditable_html_page, page_url
from .content_analysis import load_json
from .llm_page_analysis import get_or_analyze


EXPECTED_BY_PURPOSE = {
    "service_page": (
        "What does this service include?",
        "How much does this service cost?",
        "When should someone choose this service?",
        "How long does this service take?",
    ),
    "location_page": (
        "What areas does this page serve?",
        "How quickly can someone get help in this location?",
        "What local services are available?",
        "How can someone contact the business locally?",
    ),
    "article": (
        "What is the main answer?",
        "Why does this matter?",
        "How can someone apply this advice?",
        "What should someone do next?",
    ),
    "faq": (
        "What are the most common questions?",
        "What is the short answer?",
        "What should someone do next?",
    ),
    "product_page": (
        "What does this product do?",
        "Who is this product for?",
        "How much does this product cost?",
        "How can someone buy or request it?",
    ),
    "homepage": (
        "What does this business do?",
        "Who does this business serve?",
        "Why should someone trust this business?",
        "How can someone get started?",
    ),
    # Distinct from service_page: a landing page targets one audience/vertical
    # for a service already offered elsewhere, so it needs its own pain-point/
    # differentiation/social-proof/CTA structure rather than the generic
    # what/cost/when/how-long service questions.
    "landing_page": (
        "What pain points does this solve for this audience?",
        "How is this different from other options this audience has tried?",
        "What proof shows this works for this audience?",
        "What should this audience do next?",
    ),
}
EXPECTED_BY_INTENT = {
    "informational": (
        "What is the answer?",
        "How does it work?",
        "Why does it matter?",
    ),
    "commercial": (
        "What is included?",
        "How much does it cost?",
        "Why choose this option?",
    ),
    "local": (
        "What locations are served?",
        "How quickly can someone get help?",
        "How can someone contact the business?",
    ),
    "transactional": (
        "How can someone buy or book?",
        "What happens after someone requests help?",
        "What does it cost?",
    ),
}


def schema_types(page) -> list[str]:
    items = load_json(page["json_ld_json"], [])
    signals = []
    for item in items:
        if not isinstance(item, dict):
            continue
        schema_type = item.get("@type")
        if isinstance(schema_type, list):
            signals.extend(str(value).lower() for value in schema_type)
        elif schema_type:
            signals.append(str(schema_type).lower())
    return signals


def expected_questions_for(content_analysis) -> list[str]:
    if not content_analysis:
        return list(EXPECTED_BY_INTENT["informational"])

    expected = []
    expected.extend(EXPECTED_BY_PURPOSE.get(content_analysis["page_purpose"], ()))
    expected.extend(EXPECTED_BY_INTENT.get(content_analysis["search_intent"], ()))

    # EXPECTED_BY_PURPOSE and EXPECTED_BY_INTENT are concatenated above, and for
    # the common case where they naturally align (e.g. a service_page is almost
    # always commercial intent), the intent-level questions are near-duplicate
    # rephrasings of the purpose-level ones ("What is included?" vs "What does
    # this service include?"). Exact-string dedup misses these, so compare
    # truncated term overlap instead - purpose-specific questions are kept
    # since they're added first.
    unique: list[str] = []
    unique_terms: list[set[str]] = []
    for question in expected:
        if question in unique:
            continue
        candidate_terms = truncated_terms(question)
        if any(is_near_duplicate_question(candidate_terms, existing) for existing in unique_terms):
            continue
        unique.append(question)
        unique_terms.append(candidate_terms)
    return unique


def question_terms(question: str) -> set[str]:
    return {
        word
        for word in re.findall(r"[a-z][a-z0-9]{2,}", question.lower())
        if word not in {"and", "are", "can", "does", "for", "how", "the", "this", "what", "when", "why"}
    }


def truncated_terms(question: str) -> set[str]:
    # Truncating to 5 characters is a crude but effective way to match
    # inflected variants of the same word ("include"/"included", "cost"/"costs")
    # without a full stemming library.
    return {word[:5] for word in question_terms(question)}


def is_near_duplicate_question(candidate_terms: set[str], existing_terms: set[str]) -> bool:
    if not candidate_terms or not existing_terms:
        return False
    overlap = len(candidate_terms & existing_terms)
    return overlap / min(len(candidate_terms), len(existing_terms)) > 0.5


def analyze_faq_coverage(connection, crawl_run_id: int, settings) -> list[dict]:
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
        faq = get_or_analyze(crawl_run_id, page, project, settings)["faq"]
        analyses.append(
            {
                "crawl_page_id": page["id"],
                "url": page_url(page),
                "faq_score": int(faq.get("faq_score") or 0),
                "faq_grade": str(faq.get("faq_grade") or "weak"),
                "faq_schema_present": bool(faq.get("faq_schema_present", False)),
                "question_count": int(faq.get("question_count") or 0),
                "expected_questions": [str(item) for item in faq.get("expected_questions") or []],
                "covered_questions": [str(item) for item in faq.get("covered_questions") or []],
                "missing_questions": [str(item) for item in faq.get("missing_questions") or []],
                "evidence": [str(item) for item in faq.get("evidence") or []],
                "recommendations": [str(item) for item in faq.get("recommendations") or []],
            }
        )
    return analyses


def save_faq_coverage(connection, crawl_run_id: int, analyses: list[dict]) -> None:
    connection.execute("DELETE FROM page_faq_analysis WHERE crawl_run_id = ?", (crawl_run_id,))
    connection.executemany(
        """
        INSERT INTO page_faq_analysis (
          crawl_run_id,
          crawl_page_id,
          url,
          faq_score,
          faq_grade,
          faq_schema_present,
          question_count,
          expected_questions_json,
          covered_questions_json,
          missing_questions_json,
          evidence_json,
          recommendations_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                crawl_run_id,
                analysis["crawl_page_id"],
                analysis["url"],
                analysis["faq_score"],
                analysis["faq_grade"],
                int(analysis["faq_schema_present"]),
                analysis["question_count"],
                json.dumps(analysis["expected_questions"]),
                json.dumps(analysis["covered_questions"]),
                json.dumps(analysis["missing_questions"]),
                json.dumps(analysis["evidence"]),
                json.dumps(analysis["recommendations"]),
            )
            for analysis in analyses
        ],
    )
