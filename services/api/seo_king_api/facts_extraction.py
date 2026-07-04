import re

from .audit import is_auditable_html_page, page_url

# Unlike evidence_analysis.py's PROOF_PHRASES (which only scores whether proof
# language is present), this extracts the actual snippet - a real candidate
# fact - for the user to review and optionally promote into a project's
# Verified Facts, so article generation has real data to draw from instead of
# either manual entry or LLM invention.
PRICE_PATTERN = re.compile(
    r"(?:starting at|starts at|from)?\s?(?:₹|\$|£|€)\s?\d[\d,]*(?:\.\d+)?"
    r"(?:\s?(?:/|per)\s?(?:hour|hr|month|mo|year|yr|visit|project|sq\s?ft|item))?",
    re.IGNORECASE,
)
YEARS_IN_BUSINESS_PATTERN = re.compile(
    r"\bsince\s+(?:19|20)\d{2}\b"
    r"|\b\d{1,2}\+?\s?years?\s+(?:of\s+)?experience\b"
    r"|\b(?:established|founded)\s+(?:in\s+)?(?:19|20)\d{2}\b",
    re.IGNORECASE,
)
CREDENTIAL_KEYWORDS = (
    "licensed",
    "certified",
    "accredited",
    "insured",
    "bonded",
    "award-winning",
    "bbb accredited",
    "satisfaction guarantee",
    "money-back guarantee",
    "warranty",
)
MAX_FACTS = 30


def context_snippet(text: str, start: int, end: int, radius: int = 35) -> str:
    snippet_start = max(0, start - radius)
    snippet_end = min(len(text), end + radius)
    snippet = text[snippet_start:snippet_end].strip()
    prefix = "..." if snippet_start > 0 else ""
    suffix = "..." if snippet_end < len(text) else ""
    return f"{prefix}{snippet}{suffix}"


def page_raw_text(page) -> str:
    # Keep original case/punctuation (unlike evidence_analysis.py's
    # normalize_text) so extracted snippets read as usable, real facts.
    return " ".join([page["title"], page["meta_description"], page["extracted_text"][:8000]])


def extract_page_facts(page) -> list[dict]:
    text = page_raw_text(page)
    url = page_url(page)
    facts = []

    for match in PRICE_PATTERN.finditer(text):
        facts.append({"type": "pricing", "text": context_snippet(text, match.start(), match.end()), "url": url})

    for match in YEARS_IN_BUSINESS_PATTERN.finditer(text):
        facts.append(
            {"type": "years_in_business", "text": context_snippet(text, match.start(), match.end()), "url": url}
        )

    lowered = text.lower()
    for keyword in CREDENTIAL_KEYWORDS:
        index = lowered.find(keyword)
        if index != -1:
            facts.append(
                {"type": "credential", "text": context_snippet(text, index, index + len(keyword)), "url": url}
            )

    return facts


def analyze_detected_facts_for_run(connection, crawl_run_id: int) -> list[dict]:
    pages = connection.execute(
        "SELECT * FROM crawl_pages WHERE crawl_run_id = ? ORDER BY depth ASC, id ASC",
        (crawl_run_id,),
    ).fetchall()

    seen: set[str] = set()
    facts: list[dict] = []
    for page in pages:
        if not is_auditable_html_page(page):
            continue
        for fact in extract_page_facts(page):
            key = f"{fact['type']}:{fact['text'].lower()}"
            if key in seen:
                continue
            seen.add(key)
            facts.append(fact)
            if len(facts) >= MAX_FACTS:
                return facts
    return facts


def analyze_detected_facts_for_project(connection, project_id: int) -> list[dict]:
    latest_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    if latest_run is None:
        return []
    return analyze_detected_facts_for_run(connection, latest_run["id"])
