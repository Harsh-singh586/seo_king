import json
import re

from .answer_analysis import question_headings
from .audit import is_auditable_html_page, page_url
from .content_analysis import load_json, normalize_text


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


def has_faq_schema(page) -> bool:
    return any("faqpage" in schema_type or schema_type == "faq" for schema_type in schema_types(page))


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


def coverage_text(page, headings: list[str]) -> str:
    return normalize_text(
        " ".join(
            [
                page["title"],
                page["meta_description"],
                " ".join(headings),
                page["extracted_text"][:5000],
            ]
        )
    )


def covered_expected_questions(expected: list[str], text: str) -> list[str]:
    covered = []
    words = set(re.findall(r"[a-z][a-z0-9]{2,}", text))
    for question in expected:
        terms = question_terms(question)
        if not terms:
            continue
        overlap = terms.intersection(words)
        if len(overlap) >= max(1, min(2, len(terms))):
            covered.append(question)
    return covered


def grade_for_faq_score(score: int) -> str:
    if score >= 80:
        return "strong"
    if score >= 60:
        return "good"
    if score >= 40:
        return "needs_work"
    return "weak"


def recommendations_for(score: int, missing: list[str], schema_present: bool, question_count: int) -> list[str]:
    recommendations = []
    if missing:
        recommendations.append(f"Add answers for: {'; '.join(missing[:3])}.")
    if question_count == 0:
        recommendations.append("Add question-style headings that match real buyer or reader questions.")
    if not schema_present and question_count >= 2:
        recommendations.append("Consider adding FAQPage schema for visible FAQ content.")
    if score >= 80:
        recommendations.append("Keep FAQ answers concise and support them with proof or next steps.")
    return recommendations


def classify_faq_coverage(page, content_analysis) -> dict:
    headings = question_headings(page)
    expected = expected_questions_for(content_analysis)
    text = coverage_text(page, headings)
    covered = covered_expected_questions(expected, text)
    missing = [question for question in expected if question not in covered]
    schema_present = has_faq_schema(page)

    score = 0
    if expected:
        score += round((len(covered) / len(expected)) * 45)
    score += min(30, len(headings) * 10)
    if schema_present:
        score += 20
    if schema_present and len(headings) >= 3:
        score += 12
    if "faq" in normalize_text(" ".join([page["title"], page["meta_description"]])):
        score += 5
    score = min(100, score)

    evidence = [
        f"Found {len(headings)} question-style heading(s).",
        f"Covered {len(covered)} of {len(expected)} expected question(s).",
        f"FAQ schema present: {'yes' if schema_present else 'no'}.",
    ]

    return {
        "crawl_page_id": page["id"],
        "url": page_url(page),
        "faq_score": score,
        "faq_grade": grade_for_faq_score(score),
        "faq_schema_present": schema_present,
        "question_count": len(headings),
        "expected_questions": expected,
        "covered_questions": covered,
        "missing_questions": missing,
        "evidence": evidence,
        "recommendations": recommendations_for(score, missing, schema_present, len(headings)),
    }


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


def analyze_faq_coverage(connection, crawl_run_id: int) -> list[dict]:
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
        classify_faq_coverage(page, content_by_page.get(page["id"]))
        for page in pages
        if is_auditable_html_page(page)
    ]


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
