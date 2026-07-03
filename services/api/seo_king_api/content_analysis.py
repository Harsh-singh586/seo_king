import json
import re
from collections import Counter
from urllib.parse import urlparse

from .audit import is_auditable_html_page, page_url
from .database import split_lines


PURPOSE_PATTERNS = {
    "homepage": ("home", "welcome"),
    "service_page": ("service", "services", "solutions", "repair", "installation", "pricing"),
    "location_page": ("locations", "location", "near me", "city", "area", "local"),
    "article": ("blog", "article", "guide", "how to", "what is", "tips", "learn", "resources"),
    "faq": ("faq", "frequently asked", "questions", "answers"),
    "product_page": ("product", "products", "shop", "buy", "features"),
    "about_page": ("about", "team", "company", "mission", "story"),
    "contact_page": ("contact", "quote", "booking", "appointment", "call"),
}
INTENT_PATTERNS = {
    "informational": ("how", "what", "why", "guide", "tips", "learn", "faq", "questions"),
    "commercial": ("best", "service", "services", "solution", "compare", "pricing", "cost"),
    "local": ("near me", "location", "locations", "city", "area", "local"),
    "transactional": ("buy", "book", "order", "quote", "call", "contact", "appointment"),
    "navigational": ("home", "about", "contact", "login"),
}
STOP_WORDS = {
    "about",
    "after",
    "also",
    "and",
    "are",
    "best",
    "for",
    "from",
    "have",
    "how",
    "into",
    "near",
    "our",
    "page",
    "services",
    "that",
    "the",
    "this",
    "with",
    "your",
}


def load_json(value: str, fallback):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def normalize_text(value: str) -> str:
    return " ".join(value.lower().split())


def page_path_tokens(url: str) -> list[str]:
    path = urlparse(url).path.strip("/").lower()
    if not path:
        return ["home"]
    return [token for token in re.split(r"[-_/]+", path) if token]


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
                page["extracted_text"][:4000],
            ]
        )
    )


def score_patterns(text: str, tokens: list[str], patterns: dict[str, tuple[str, ...]]) -> dict[str, int]:
    scores = {}
    token_set = set(tokens)
    for label, terms in patterns.items():
        score = 0
        for term in terms:
            if term in token_set:
                score += 3
            elif term in text:
                score += 1
        scores[label] = score
    return scores


def schema_type_signals(page) -> list[str]:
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


def choose_top(scores: dict[str, int], fallback: str) -> tuple[str, int]:
    if not scores:
        return fallback, 0
    label, score = max(scores.items(), key=lambda item: (item[1], item[0]))
    if score <= 0:
        return fallback, 0
    return label, score


def extract_primary_topic(page, project) -> str:
    text = normalize_text(" ".join([page["title"], page["meta_description"]]))
    services = split_lines(project["services"])
    for service in services:
        if service.lower() in text:
            return service

    words = [
        word
        for word in re.findall(r"[a-z][a-z0-9]{2,}", text)
        if word not in STOP_WORDS
    ]
    if not words:
        return page_url(page)
    return " ".join(word for word, _ in Counter(words).most_common(3))


def classify_page(page, project) -> dict:
    url = page_url(page)
    tokens = page_path_tokens(url)
    text = page_text(page)
    purpose_scores = score_patterns(text, tokens, PURPOSE_PATTERNS)
    intent_scores = score_patterns(text, tokens, INTENT_PATTERNS)
    schema_signals = schema_type_signals(page)

    if tokens == ["home"] or page["depth"] == 0:
        purpose_scores["homepage"] += 4
        intent_scores["navigational"] += 2
    if any("faq" in signal for signal in schema_signals):
        purpose_scores["faq"] += 4
        intent_scores["informational"] += 3
    if any("article" in signal or "blog" in signal for signal in schema_signals):
        purpose_scores["article"] += 4
        intent_scores["informational"] += 2
    if any("product" in signal for signal in schema_signals):
        purpose_scores["product_page"] += 4
        intent_scores["transactional"] += 2

    for location in split_lines(project["target_locations"]):
        if location.lower() in text:
            purpose_scores["location_page"] += 3
            intent_scores["local"] += 3
    for service in split_lines(project["services"]):
        if service.lower() in text:
            purpose_scores["service_page"] += 2
            intent_scores["commercial"] += 2

    page_purpose, purpose_score = choose_top(purpose_scores, "general_page")
    search_intent, intent_score = choose_top(intent_scores, "informational")
    confidence = min(0.95, max(0.35, 0.35 + ((purpose_score + intent_score) * 0.06)))
    evidence = [
        f"URL tokens: {', '.join(tokens[:6])}",
        f"Purpose signals: {page_purpose} ({purpose_score})",
        f"Intent signals: {search_intent} ({intent_score})",
        f"Word count: {page['word_count']}",
    ]
    if schema_signals:
        evidence.append(f"Schema types: {', '.join(schema_signals[:4])}")

    return {
        "crawl_page_id": page["id"],
        "url": url,
        "page_purpose": page_purpose,
        "search_intent": search_intent,
        "confidence": round(confidence, 2),
        "primary_topic": extract_primary_topic(page, project),
        "evidence": evidence,
    }


def analyze_page_content(connection, crawl_run_id: int) -> list[dict]:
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
    return [classify_page(page, project) for page in pages if is_auditable_html_page(page)]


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
