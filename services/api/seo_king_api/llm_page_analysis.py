import json

from .audit import page_url
from .database import split_lines
from .openai_client import ArticleGenerationError, call_openai_chat


def _load_json(value: str, fallback):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


SYSTEM_PROMPT = (
    "You are an expert SEO/AEO/GEO auditor analyzing a single crawled web page for a real local "
    "business. Judge the page ONLY on the content actually given below - never assume content "
    "that isn't shown. Return a single JSON object with exactly these four top-level keys: "
    "\"content\", \"answer\", \"entity\", \"faq\". Be strict and realistic: a legal/terms/privacy "
    "page, a login page, or a thin navigation page should score low on answer/entity/FAQ readiness "
    "even if it reads fluently, because those pages are not built to answer a buyer's or "
    "searcher's real question.\n\n"
    "\"content\": {\"page_purpose\": one of homepage|service_page|location_page|landing_page|"
    "article|faq|product_page|about_page|contact_page|legal_page|general_page, \"search_intent\": "
    "one of informational|commercial|local|transactional|navigational, \"confidence\": float 0-1, "
    "\"primary_topic\": short phrase, \"evidence\": [short strings explaining the classification]}\n\n"
    "\"answer\": {\"direct_answer_present\": bool (true only if the page gives a real, specific "
    "answer to a real question a visitor would ask - a Terms of Service, privacy policy, or "
    "generic navigation page must be false), \"answer_score\": int 0-100, \"answer_grade\": one of "
    "strong|good|needs_work|weak, \"answer_location\": one of top|body|missing, "
    "\"candidate_answer\": the best extractable answer text verbatim from the page (empty string "
    "if none), \"question_headings\": [question-style headings actually present on the page], "
    "\"evidence\": [short strings], \"recommendations\": [short, specific, actionable strings]}\n\n"
    "\"entity\": {\"entity_score\": int 0-100, \"entity_grade\": one of strong|good|needs_work|"
    "weak, \"primary_entity\": short phrase, \"matched_services\": [services from the provided "
    "list this page clearly covers], \"matched_locations\": [locations from the provided list "
    "this page clearly covers], \"schema_types\": [schema.org @type values actually present], "
    "\"topic_terms\": [key recurring topical terms from the page], \"missing_entities\": "
    "[expected services/locations/brand terms NOT clearly covered that this page's purpose calls "
    "for], \"evidence\": [short strings], \"recommendations\": [short, specific, actionable "
    "strings]}\n\n"
    "\"faq\": {\"faq_score\": int 0-100, \"faq_grade\": one of strong|good|needs_work|weak, "
    "\"faq_schema_present\": bool (true only if FAQPage schema is in the provided schema list), "
    "\"question_count\": int (question-style headings on the page), \"expected_questions\": [the "
    "real questions a visitor with this page's purpose/intent would want answered], "
    "\"covered_questions\": [subset of expected_questions this page actually answers], "
    "\"missing_questions\": [subset of expected_questions this page does NOT answer], "
    "\"evidence\": [short strings], \"recommendations\": [short, specific, actionable strings]}\n\n"
    "Respond with ONLY the JSON object - no markdown fences, no commentary."
)


def build_page_prompt(page, project) -> str:
    headings = _load_json(page["headings_json"], [])
    heading_lines = [
        f"- {item.get('level', '')}: {item.get('text', '')}" for item in headings if isinstance(item, dict)
    ]
    schema_items = _load_json(page["json_ld_json"], [])
    schema_types = sorted(
        {str(item.get("@type")) for item in schema_items if isinstance(item, dict) and item.get("@type")}
    )

    lines = [
        f"Business name: {project['name']}",
        f"Business description: {project['business_description'] or 'Not provided.'}",
        f"Services offered: {', '.join(split_lines(project['services'])) or 'Not provided.'}",
        f"Locations served: {', '.join(split_lines(project['target_locations'])) or 'Not provided.'}",
        f"Audiences/verticals: {', '.join(split_lines(project['target_audiences'])) or 'Not provided.'}",
        "",
        f"Page URL: {page_url(page)}",
        f"Page depth (0 = homepage): {page['depth']}",
        f"Page title: {page['title'] or '(none)'}",
        f"Meta description: {page['meta_description'] or '(none)'}",
        f"Word count: {page['word_count']}",
        f"Schema.org types present: {', '.join(schema_types) or 'none'}",
        "",
        "Headings on this page:",
    ]
    lines.extend(heading_lines or ["(none)"])
    lines.append("")
    lines.append("Extracted body text (may be truncated):")
    lines.append(page["extracted_text"][:6000] or "(no extracted text)")
    return "\n".join(lines)


def analyze_page_with_llm(page, project, settings) -> dict:
    content = call_openai_chat(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_page_prompt(page, project)},
        ],
        settings,
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ArticleGenerationError(f"Model did not return valid JSON for page analysis: {exc}") from exc
    for key in ("content", "answer", "entity", "faq"):
        if key not in parsed or not isinstance(parsed[key], dict):
            raise ArticleGenerationError(f"Model response missing '{key}' section for page analysis.")
    return parsed


# Keyed by (crawl_run_id, crawl_page_id) so the four analyses that all read the
# same page (content/answer/entity/faq) share one LLM call per page instead of
# making four - each analyze_* module calls get_or_analyze() independently but
# only the first one to touch a given page actually hits the API.
_page_analysis_cache: dict[tuple[int, int], dict] = {}


def get_or_analyze(crawl_run_id: int, page, project, settings) -> dict:
    key = (crawl_run_id, page["id"])
    if key not in _page_analysis_cache:
        _page_analysis_cache[key] = analyze_page_with_llm(page, project, settings)
    return _page_analysis_cache[key]


def clear_cache_for_run(crawl_run_id: int) -> None:
    for key in [key for key in _page_analysis_cache if key[0] == crawl_run_id]:
        del _page_analysis_cache[key]
