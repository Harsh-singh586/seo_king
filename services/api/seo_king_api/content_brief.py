from .content_analysis import load_json
from .database import split_lines
from .entity_analysis import expected_entities
from .faq_analysis import expected_questions_for


SCHEMA_BY_PURPOSE = {
    "service_page": ["Service", "Organization"],
    "landing_page": ["Service", "Organization"],
    "location_page": ["LocalBusiness"],
    "product_page": ["Product"],
    "faq": ["FAQPage"],
    "article": ["Article"],
    "homepage": ["Organization", "WebSite"],
    "about_page": ["Organization", "AboutPage"],
    "contact_page": ["Organization", "ContactPage"],
}

# Opportunity titles are built from fixed templates in opportunities.py/
# topic_research.py - strip the known prefix to recover the underlying topic
# or question, and tag which kind of gap it came from.
TITLE_PREFIXES = (
    ("Create or update a page covering: ", "zero_coverage_topic"),
    ("Reinforce under-covered topic: ", "missing_entity"),
    ("Answer: ", "missing_question"),
    ("Create an audience-specific landing page for: ", "audience_landing_page_gap"),
)


def extract_topic(title: str) -> tuple[str, str]:
    for prefix, kind in TITLE_PREFIXES:
        if title.startswith(prefix):
            return title[len(prefix):], kind
    return title, "other"


def classify_new_page(topic: str, kind: str, project) -> tuple[str, str]:
    if kind == "missing_question":
        return "article", "informational"
    if kind == "audience_landing_page_gap":
        return "landing_page", "commercial"
    if topic in split_lines(project["services"]):
        return "service_page", "commercial"
    if topic in split_lines(project["target_locations"]):
        return "location_page", "local"
    return "article", "informational"


def schema_recommendations_for(page_purpose: str, questions: list[str]) -> list[str]:
    schema = list(SCHEMA_BY_PURPOSE.get(page_purpose, ["Article"]))
    if len(questions) >= 2 and "FAQPage" not in schema:
        schema.append("FAQPage")
    return schema


def answer_block_suggestions_for(topic: str, questions: list[str]) -> list[str]:
    primary_question = questions[0] if questions else f"What is {topic}?"
    return [
        f'Open with a direct 2-3 sentence answer to "{primary_question}" within the first 100 '
        "words - state the answer before the explanation.",
        "Include at least one specific number, timeframe, or concrete example in that opening "
        "answer so it is citation-worthy for AI search results.",
        f"Restate the core answer about {topic} in a short summary near the end of the page.",
    ]


def internal_link_suggestions(connection, crawl_run_id: int, topic: str, exclude_url: str, limit: int = 5) -> list[dict]:
    topic_lower = topic.lower()
    rows = connection.execute(
        "SELECT * FROM page_entity_analysis WHERE crawl_run_id = ?",
        (crawl_run_id,),
    ).fetchall()

    suggestions = []
    for row in rows:
        if row["url"] == exclude_url:
            continue
        matched_terms = load_json(row["matched_services_json"], []) + load_json(row["matched_locations_json"], [])
        overlap = [term for term in matched_terms if term.lower() == topic_lower]
        if not overlap:
            topic_terms = load_json(row["topic_terms_json"], [])
            overlap = [term for term in topic_terms if term.lower() in topic_lower or topic_lower in term.lower()]
        if overlap:
            suggestions.append(
                {"url": row["url"], "reason": f"Already covers related topic term(s): {', '.join(overlap[:3])}."}
            )
        if len(suggestions) >= limit:
            break
    return suggestions


def build_outline(topic: str, questions: list[str]) -> list[str]:
    return [topic, *questions]


def render_brief_markdown(brief: dict) -> str:
    if brief["mode"] == "new_page":
        mode_line = "New page"
    else:
        mode_line = f"Refresh existing page: {brief['target_url']}"

    lines = [
        f"# {brief['topic']}",
        "",
        f"**Source task:** {brief['source_title']} "
        f"({brief['source_impact']} impact, {brief['source_effort']} effort)",
        f"**Mode:** {mode_line}",
        f"**Page purpose / intent:** {brief['page_purpose']} / {brief['search_intent']}",
        "",
        "## Outline",
        "",
    ]
    lines.extend(f"- {heading}" for heading in brief["outline"])

    lines.extend(["", "## Questions to Answer", ""])
    lines.extend(f"- {question}" for question in brief["questions_to_answer"])

    lines.extend(["", "## Entities to Include", ""])
    if brief["entities_to_include"]:
        lines.extend(f"- {entity}" for entity in brief["entities_to_include"])
    else:
        lines.append("- None")

    lines.extend(["", "## Answer Block Suggestions", ""])
    lines.extend(f"- {suggestion}" for suggestion in brief["answer_block_suggestions"])

    lines.extend(["", "## Schema Recommendations", ""])
    lines.extend(f"- {schema_type}" for schema_type in brief["schema_recommendations"])

    lines.extend(["", "## Internal Link Suggestions", ""])
    if brief["internal_link_suggestions"]:
        lines.extend(f"- {link['url']} — {link['reason']}" for link in brief["internal_link_suggestions"])
    else:
        lines.append("- None found in the latest crawl.")

    lines.append("")
    return "\n".join(lines)


def generate_brief(connection, task_id: int) -> dict | None:
    task = connection.execute("SELECT * FROM opportunity_tasks WHERE id = ?", (task_id,)).fetchone()
    if task is None:
        return None
    project = connection.execute("SELECT * FROM projects WHERE id = ?", (task["project_id"],)).fetchone()
    if project is None:
        return None

    topic, kind = extract_topic(task["title"])
    target_url = task["target_url"]

    if target_url:
        mode = "refresh_existing_page"
        content_row = connection.execute(
            "SELECT * FROM page_content_analysis WHERE crawl_run_id = ? AND url = ?",
            (task["crawl_run_id"], target_url),
        ).fetchone()
        if content_row is not None:
            page_purpose = content_row["page_purpose"]
            search_intent = content_row["search_intent"]
        else:
            page_purpose, search_intent = "article", "informational"
    else:
        mode = "new_page"
        page_purpose, search_intent = classify_new_page(topic, kind, project)

    synthetic_content_analysis = {"page_purpose": page_purpose, "search_intent": search_intent}
    questions = list(expected_questions_for(synthetic_content_analysis))
    if kind == "missing_question" and topic not in questions:
        questions.insert(0, topic if topic.endswith("?") else f"{topic}?")
    entities = expected_entities(project, synthetic_content_analysis)
    outline = build_outline(topic, questions)
    schema = schema_recommendations_for(page_purpose, questions)
    answer_blocks = answer_block_suggestions_for(topic, questions)
    internal_links = internal_link_suggestions(connection, task["crawl_run_id"], topic, target_url)

    evidence = [
        f"Brief generated from task: {task['title']}.",
        f"Mode: {mode}.",
        f"Page purpose/intent: {page_purpose}/{search_intent}.",
        f"{len(questions)} question(s), {len(entities)} entit(y/ies), "
        f"{len(internal_links)} internal link suggestion(s).",
    ]

    return {
        "task_id": task_id,
        "project_id": project["id"],
        "mode": mode,
        "target_url": target_url,
        "topic": topic,
        "page_purpose": page_purpose,
        "search_intent": search_intent,
        "outline": outline,
        "questions_to_answer": questions,
        "entities_to_include": entities,
        "answer_block_suggestions": answer_blocks,
        "schema_recommendations": schema,
        "internal_link_suggestions": internal_links,
        "evidence": evidence,
        "source_task_type": task["task_type"],
        "source_category": task["category"],
        "source_title": task["title"],
        "source_impact": task["impact"],
        "source_effort": task["effort"],
    }
