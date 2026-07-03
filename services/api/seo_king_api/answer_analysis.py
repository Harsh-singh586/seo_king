import json
import re

from .audit import is_auditable_html_page, page_url
from .content_analysis import load_json, normalize_text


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
DIRECT_ANSWER_MARKERS = (
    " is ",
    " are ",
    " means ",
    " includes ",
    " helps ",
    " you can ",
    " the best ",
    " the main ",
    " to ",
)


def sentence_chunks(text: str) -> list[str]:
    cleaned = " ".join(text.split())
    return [
        chunk.strip()
        for chunk in re.split(r"(?<=[.!?])\s+", cleaned)
        if len(chunk.strip().split()) >= 8
    ]


def paragraph_chunks(text: str) -> list[str]:
    paragraphs = [" ".join(item.split()) for item in re.split(r"\n{2,}", text)]
    candidates = [item for item in paragraphs if 20 <= len(item.split()) <= 90]
    if candidates:
        return candidates
    sentences = sentence_chunks(text)
    return [" ".join(sentences[index : index + 2]) for index in range(min(len(sentences), 6))]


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


def topic_terms(analysis) -> set[str]:
    if not analysis:
        return set()
    topic = analysis["primary_topic"] or ""
    return {
        word
        for word in re.findall(r"[a-z][a-z0-9]{2,}", topic.lower())
        if word not in {"and", "for", "the", "with"}
    }


def candidate_start_index(candidate: str, page) -> int:
    if not candidate:
        return -1
    direct_index = page["extracted_text"].find(candidate[:60])
    if direct_index >= 0:
        return direct_index
    return normalize_text(page["extracted_text"]).find(normalize_text(candidate[:60]))


def answer_candidate_score(candidate: str, page, content_analysis) -> tuple[int, list[str]]:
    score = 0
    evidence = []
    word_count = len(candidate.split())
    normalized = normalize_text(candidate)
    start_index = candidate_start_index(candidate, page)

    if start_index >= 0 and start_index <= 800:
        score += 25
        evidence.append("Candidate answer appears near the top of the page.")
    elif start_index >= 0:
        score += 10
        evidence.append("Candidate answer appears in the body, not near the top.")

    if 35 <= word_count <= 80:
        score += 25
        evidence.append(f"Candidate answer is concise at {word_count} words.")
    elif 18 <= word_count < 35 or 80 < word_count <= 120:
        score += 12
        evidence.append(f"Candidate answer length is usable at {word_count} words.")

    if any(marker in f" {normalized} " for marker in DIRECT_ANSWER_MARKERS):
        score += 15
        evidence.append("Candidate uses direct explanatory phrasing.")

    overlap = topic_terms(content_analysis).intersection(set(re.findall(r"[a-z][a-z0-9]{2,}", normalized)))
    if overlap:
        score += 15
        evidence.append(f"Candidate overlaps the detected topic: {', '.join(sorted(overlap)[:4])}.")

    return score, evidence


def grade_for_answer_score(score: int) -> str:
    if score >= 80:
        return "strong"
    if score >= 60:
        return "good"
    if score >= 40:
        return "needs_work"
    return "weak"


def recommendations_for(score: int, questions: list[str], candidate: str, location: str) -> list[str]:
    recommendations = []
    if score < 60:
        recommendations.append("Add a concise answer paragraph near the top of the page.")
    if not questions:
        recommendations.append("Add at least one question-style heading that matches the page intent.")
    if not candidate:
        recommendations.append("Include a short extractable answer block before deeper supporting detail.")
    if location == "body":
        recommendations.append("Move the clearest answer above the fold or immediately after the main heading.")
    if not recommendations:
        recommendations.append("Keep the direct answer visible and support it with detailed proof below.")
    return recommendations


def classify_answer_readiness(page, content_analysis) -> dict:
    questions = question_headings(page)
    candidates = paragraph_chunks(page["extracted_text"])
    best_candidate = ""
    best_score = 0
    best_evidence = []

    for candidate in candidates[:8]:
        score, evidence = answer_candidate_score(candidate, page, content_analysis)
        if score > best_score:
            best_candidate = candidate
            best_score = score
            best_evidence = evidence

    if questions:
        best_score += min(20, 8 + (len(questions) * 4))
        best_evidence.append(f"Found {len(questions)} question-style heading(s).")

    if content_analysis and content_analysis["search_intent"] in {"informational", "local"}:
        best_score += 5
        best_evidence.append(f"Page intent is {content_analysis['search_intent']}, so answer clarity matters.")

    best_score = min(100, best_score)
    start_index = candidate_start_index(best_candidate, page)
    location = "top" if 0 <= start_index <= 800 else "body" if start_index > 800 else "missing"

    return {
        "crawl_page_id": page["id"],
        "url": page_url(page),
        "answer_score": best_score,
        "answer_grade": grade_for_answer_score(best_score),
        "direct_answer_present": best_score >= 60,
        "answer_location": location,
        "candidate_answer": best_candidate[:600],
        "question_headings": questions,
        "evidence": best_evidence or ["No extractable direct answer pattern was found."],
        "recommendations": recommendations_for(best_score, questions, best_candidate, location),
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


def analyze_answer_readiness(connection, crawl_run_id: int) -> list[dict]:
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
        classify_answer_readiness(page, content_by_page.get(page["id"]))
        for page in pages
        if is_auditable_html_page(page)
    ]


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
