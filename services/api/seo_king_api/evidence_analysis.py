import json
import re

from .audit import is_auditable_html_page, page_url
from .content_analysis import load_json, normalize_text
from .faq_analysis import schema_types


STAT_PATTERN = re.compile(
    r"\b\d[\d,]*(?:\.\d+)?%"
    r"|\b\d[\d,]*(?:\.\d+)?\s?(?:percent|years?|hours?|days?|customers?|clients?|projects?|reviews?)\b"
)
CITATION_PHRASES = (
    "according to",
    "source:",
    "study by",
    "research from",
    "data from",
    "cited by",
    "reported by",
)
PROOF_PHRASES = (
    "case study",
    "we tested",
    "in our experience",
    "our team",
    "certified",
    "licensed",
    "award",
    "testimonial",
    "years of experience",
)
EVIDENCE_SCHEMA_TYPES = ("review", "aggregaterating", "person", "organization")


def external_link_count(page) -> int:
    return len(load_json(page["external_links_json"], []))


def evidence_text(page) -> str:
    return normalize_text(
        " ".join(
            [
                page["title"],
                page["meta_description"],
                page["extracted_text"][:8000],
            ]
        )
    )


def stat_mentions(text: str) -> list[str]:
    return [match.group(0) for match in STAT_PATTERN.finditer(text)][:20]


def matched_phrases(phrases: tuple[str, ...], text: str) -> list[str]:
    return [phrase for phrase in phrases if phrase in text]


def evidence_schema_signals(page) -> list[str]:
    return [schema_type for schema_type in schema_types(page) if schema_type in EVIDENCE_SCHEMA_TYPES]


def grade_for_evidence_score(score: int) -> str:
    if score >= 80:
        return "strong"
    if score >= 60:
        return "good"
    if score >= 40:
        return "needs_work"
    return "weak"


def recommendations_for(
    score: int,
    stat_count: int,
    citation_count: int,
    proof_count: int,
    external_links: int,
    schema_signals: list[str],
) -> list[str]:
    recommendations = []
    if stat_count == 0:
        recommendations.append("Add specific numbers, stats, or data points to support claims.")
    if citation_count == 0:
        recommendations.append('Cite sources or reference data explicitly (e.g. "according to...").')
    if proof_count == 0:
        recommendations.append("Add original proof such as case studies, testimonials, or credentials.")
    if external_links == 0:
        recommendations.append("Link out to authoritative sources that back up claims.")
    if not schema_signals:
        recommendations.append(
            "Add Review, AggregateRating, or Person schema where relevant to reinforce trust signals."
        )
    if score >= 80:
        recommendations.append("Keep evidence specific, current, and tied to named sources.")
    return recommendations


def classify_evidence(page) -> dict:
    text = evidence_text(page)
    stats = stat_mentions(text)
    citation_phrases = matched_phrases(CITATION_PHRASES, text)
    proof_phrases = matched_phrases(PROOF_PHRASES, text)
    schema_signals = evidence_schema_signals(page)
    external_links = external_link_count(page)

    score = 0
    score += min(30, len(stats) * 6)
    score += min(20, len(citation_phrases) * 10)
    score += min(20, len(proof_phrases) * 7)
    score += min(15, external_links * 3)
    if schema_signals:
        score += 15
    score = min(100, score)

    evidence = [
        f"Found {len(stats)} specific stat/number mention(s).",
        f"Found {len(citation_phrases)} citation phrase(s).",
        f"Found {len(proof_phrases)} original-proof phrase(s).",
        f"Found {external_links} external link(s) to outside sources.",
        f"Schema trust signals: {', '.join(schema_signals) if schema_signals else 'none'}.",
    ]

    return {
        "crawl_page_id": page["id"],
        "url": page_url(page),
        "evidence_score": score,
        "evidence_grade": grade_for_evidence_score(score),
        "stat_mentions": stats,
        "citation_phrases": citation_phrases,
        "proof_phrases": proof_phrases,
        "schema_signals": schema_signals,
        "external_link_count": external_links,
        "evidence": evidence,
        "recommendations": recommendations_for(
            score, len(stats), len(citation_phrases), len(proof_phrases), external_links, schema_signals
        ),
    }


def analyze_evidence(connection, crawl_run_id: int) -> list[dict]:
    pages = connection.execute(
        """
        SELECT *
        FROM crawl_pages
        WHERE crawl_run_id = ?
        ORDER BY depth ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()
    return [classify_evidence(page) for page in pages if is_auditable_html_page(page)]


def save_evidence_analysis(connection, crawl_run_id: int, analyses: list[dict]) -> None:
    connection.execute("DELETE FROM page_evidence_analysis WHERE crawl_run_id = ?", (crawl_run_id,))
    connection.executemany(
        """
        INSERT INTO page_evidence_analysis (
          crawl_run_id,
          crawl_page_id,
          url,
          evidence_score,
          evidence_grade,
          stat_mentions_json,
          citation_phrases_json,
          proof_phrases_json,
          schema_signals_json,
          external_link_count,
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
                analysis["evidence_score"],
                analysis["evidence_grade"],
                json.dumps(analysis["stat_mentions"]),
                json.dumps(analysis["citation_phrases"]),
                json.dumps(analysis["proof_phrases"]),
                json.dumps(analysis["schema_signals"]),
                analysis["external_link_count"],
                json.dumps(analysis["evidence"]),
                json.dumps(analysis["recommendations"]),
            )
            for analysis in analyses
        ],
    )
