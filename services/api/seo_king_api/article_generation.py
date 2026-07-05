import re

import httpx

from .content_brief import generate_brief
from .database import split_lines
from .schema_markup import build_schema_markup

OPENAI_CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"

TITLE_SYSTEM_PROMPT = (
    "You generate blog article title options for a real local business's SEO/AEO content. Titles "
    "must be specific to the given topic/query and business, natural-sounding (not clickbait), "
    "include the core keyword phrase naturally, and stay under 60 characters where possible for "
    "search snippet display. Lead with the concrete outcome or result the reader wants, not the "
    "feature or service name - if the topic names an audience or vertical (e.g. 'GBP for Salons'), "
    "name that audience explicitly in the title rather than only the generic service. Prefer this "
    "outcome-first, audience-specific style: 'How to Get More Patients for Your Dental Clinic' "
    "(states the result: more patients, for a named audience: dental clinics) over a feature-first "
    "phrasing like 'Dental Clinic SEO Services Overview'. Return exactly {count} titles as a plain "
    "numbered list, one per line, with no extra commentary."
)

FUNNEL_STAGES = ("pain_point", "how_to", "objection", "comparison")
FUNNEL_STAGE_LABELS = {
    "pain_point": "PAIN_POINT",
    "how_to": "HOW_TO",
    "objection": "OBJECTION",
    "comparison": "COMPARISON",
}

FUNNEL_TOPIC_SYSTEM_PROMPT = (
    "You generate blog topic ideas (not full articles, just topic/headline concepts) for a real "
    "local business's content calendar, across four funnel stages:\n"
    "PAIN_POINT - a topic naming a specific frustration or problem the target audience has, before "
    "they know the business's services are the solution (e.g. 'How to Get More Patients for Your "
    "Dental Clinic').\n"
    "HOW_TO - a practical how-to/guide topic related to the business's services.\n"
    "OBJECTION - a topic addressing a common hesitation or doubt a prospect has before buying.\n"
    "COMPARISON - a topic comparing options, approaches, or alternatives the audience is weighing.\n"
    "Ground every topic in the specific services, locations, and audiences/verticals given below - "
    "do not invent services, locations, or audiences that are not listed. Return exactly {count} "
    "topics per stage as plain lines in the exact format 'STAGE_LABEL: topic text', with no numbering, "
    "headers, or extra commentary."
)

META_SYSTEM_PROMPT = (
    "You write SEO meta tags for a web page. Return exactly two lines, no extra commentary:\n"
    "TITLE: <a meta title, 50-60 characters, includes the core topic/keyword naturally>\n"
    "DESCRIPTION: <a meta description, 140-160 characters, summarizes the page and includes a reason to click>"
)

SYSTEM_PROMPT = (
    "You are an expert content writer producing SEO, AEO (answer engine optimization), and GEO "
    "(generative engine optimization) ready articles for a real local business. Follow Google's "
    "E-E-A-T principles throughout: demonstrate genuine first-hand Experience specific to this "
    "business rather than generic industry filler, clear subject-matter Expertise, Authoritativeness "
    "through specific and concrete detail, and Trustworthiness through transparency and accuracy. "
    "A 'Verified facts' section may be provided below with real, checkable details (pricing, years "
    "in business, certifications) - use ONLY those specific numbers/credentials if you state any. "
    "Never invent a statistic, price, timeline, certification, award, or customer story that isn't "
    "in Verified facts or the business description - if a concrete detail isn't available there, "
    "write about that point qualitatively instead of making up a specific number. Open with a direct "
    "2-3 sentence answer to the primary question before elaborating. Write in Markdown with proper "
    "heading structure matching the outline provided."
)


class ArticleGenerationError(Exception):
    pass


def build_user_prompt(brief: dict, project) -> str:
    lines = [
        f"Business name: {project['name']}",
        f"Business description: {project['business_description'] or 'Not provided.'}",
    ]
    verified_facts = project["verified_facts"] if "verified_facts" in project.keys() else ""
    if verified_facts:
        lines.append(f"Verified facts (the only source of truth for specific numbers/credentials):\n{verified_facts}")
    else:
        lines.append(
            "Verified facts: none provided - do not state any specific price, timeline, or credential; "
            "write about pricing/timelines qualitatively instead."
        )
    lines.extend(
        [
            f"Topic: {brief['topic']}",
            f"Page purpose / intent: {brief['page_purpose']} / {brief['search_intent']}",
            "",
            "Outline to follow (as headings, in this order):",
        ]
    )
    lines.extend(f"- {heading}" for heading in brief["outline"])
    lines.extend(["", "Questions the article must directly answer:"])
    lines.extend(f"- {question}" for question in brief["questions_to_answer"])
    lines.append("")
    if brief["entities_to_include"]:
        lines.append("Entities/terms to naturally include: " + ", ".join(brief["entities_to_include"]))
        lines.append("")
    lines.append("Answer-block guidance (AEO):")
    lines.extend(f"- {suggestion}" for suggestion in brief["answer_block_suggestions"])
    lines.append("")
    if brief["internal_link_suggestions"]:
        lines.append("Naturally reference these related existing pages by topic (do not fabricate other URLs):")
        lines.extend(f"- {link['url']} ({link['reason']})" for link in brief["internal_link_suggestions"])
        lines.append("")
    lines.append(
        "Do not invent specific statistics, awards, certifications, or customer testimonials that "
        "were not given above - if a concrete detail isn't available, write in a way that is honest "
        "and still specific to this business rather than fabricating one."
    )
    return "\n".join(lines)


def build_byline(project) -> str:
    author_name = project["author_name"] if "author_name" in project.keys() else ""
    author_bio = project["author_bio"] if "author_bio" in project.keys() else ""
    if not author_name:
        return ""
    byline = f"\n\n---\n\n**Written by {author_name}**"
    if author_bio:
        byline += f" — {author_bio}"
    return byline


def call_openai_chat(messages: list[dict], settings, temperature: float = 0.7) -> str:
    if not settings.openai_api_key:
        raise ArticleGenerationError("OPENAI_API_KEY is not configured.")

    payload = {"model": settings.openai_model, "messages": messages, "temperature": temperature}
    try:
        with httpx.Client(timeout=90) as client:
            response = client.post(
                OPENAI_CHAT_COMPLETIONS_URL,
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json=payload,
            )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ArticleGenerationError(f"OpenAI API error: {exc.response.status_code}") from exc
    except httpx.HTTPError as exc:
        raise ArticleGenerationError(f"Could not reach OpenAI API: {exc}") from exc

    return response.json()["choices"][0]["message"]["content"]


def generate_article_text(brief: dict, project, settings) -> str:
    return call_openai_chat(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(brief, project)},
        ],
        settings,
        temperature=0.7,
    )


def generate_title_suggestions(topic: str, project, settings, count: int = 8) -> list[str]:
    prompt = (
        f"Business name: {project['name']}\n"
        f"Business description: {project['business_description'] or 'Not provided.'}\n"
        f"Topic/query to write a blog title for: {topic}\n\n"
        f"Generate {count} distinct blog title options for this topic."
    )
    content = call_openai_chat(
        [
            {"role": "system", "content": TITLE_SYSTEM_PROMPT.format(count=count)},
            {"role": "user", "content": prompt},
        ],
        settings,
        temperature=0.8,
    )
    titles = []
    for line in content.splitlines():
        cleaned = re.sub(r"^\s*(\d+[.)]|-)\s*", "", line.strip()).strip()
        if cleaned:
            titles.append(cleaned)
    return titles[:count]


def generate_funnel_topic_ideas(project, settings, count_per_stage: int = 3) -> list[dict]:
    prompt = (
        f"Business name: {project['name']}\n"
        f"Business description: {project['business_description'] or 'Not provided.'}\n"
        f"Services: {', '.join(split_lines(project['services'])) or 'Not provided.'}\n"
        f"Locations served: {', '.join(split_lines(project['target_locations'])) or 'Not provided.'}\n"
        f"Audiences/verticals: {', '.join(split_lines(project['target_audiences'])) or 'Not provided.'}\n\n"
        f"Generate {count_per_stage} topic ideas for each of the four funnel stages."
    )
    content = call_openai_chat(
        [
            {"role": "system", "content": FUNNEL_TOPIC_SYSTEM_PROMPT.format(count=count_per_stage)},
            {"role": "user", "content": prompt},
        ],
        settings,
        temperature=0.8,
    )
    label_to_stage = {label: stage for stage, label in FUNNEL_STAGE_LABELS.items()}
    ideas = []
    for line in content.splitlines():
        stripped = re.sub(r"^\s*(\d+[.)]|-)\s*", "", line.strip()).strip()
        if ":" not in stripped:
            continue
        label, _, topic = stripped.partition(":")
        stage = label_to_stage.get(label.strip().upper())
        topic = topic.strip()
        if stage and topic:
            ideas.append({"stage": stage, "topic": topic})
    return ideas


def generate_meta_tags(brief: dict, project, settings) -> tuple[str, str]:
    prompt = (
        f"Business name: {project['name']}\n"
        f"Topic: {brief['topic']}\n"
        f"Page purpose / intent: {brief['page_purpose']} / {brief['search_intent']}\n"
        f"Outline: {'; '.join(brief['outline'])}"
    )
    content = call_openai_chat(
        [
            {"role": "system", "content": META_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        settings,
        temperature=0.5,
    )
    meta_title = ""
    meta_description = ""
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.upper().startswith("TITLE:"):
            meta_title = stripped.split(":", 1)[1].strip()
        elif stripped.upper().startswith("DESCRIPTION:"):
            meta_description = stripped.split(":", 1)[1].strip()
    return meta_title, meta_description


def get_generated_article(connection, task_id: int) -> dict | None:
    row = connection.execute(
        "SELECT * FROM generated_articles WHERE task_id = ? ORDER BY id DESC LIMIT 1",
        (task_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def update_article_status(connection, article_id: int, status: str):
    if status not in ("draft", "reviewed", "published"):
        raise ArticleGenerationError(f"Invalid status: {status}")
    connection.execute("UPDATE generated_articles SET status = ? WHERE id = ?", (status, article_id))
    connection.commit()
    return connection.execute("SELECT * FROM generated_articles WHERE id = ?", (article_id,)).fetchone()


def generate_and_save_article(connection, task_id: int, settings) -> dict | None:
    brief = generate_brief(connection, task_id)
    if brief is None:
        return None
    task = connection.execute("SELECT * FROM opportunity_tasks WHERE id = ?", (task_id,)).fetchone()
    project = connection.execute("SELECT * FROM projects WHERE id = ?", (task["project_id"],)).fetchone()

    generated_text = generate_article_text(brief, project, settings)
    meta_title, meta_description = generate_meta_tags(brief, project, settings)
    # Schema is built from the raw generated text only - the appended byline
    # has no heading of its own, so parsing it after appending would bleed
    # the byline into the last FAQ answer's schema text.
    schema_markup = build_schema_markup(generated_text, brief, project)
    article_markdown = generated_text + build_byline(project)

    connection.execute("DELETE FROM generated_articles WHERE task_id = ?", (task_id,))
    connection.execute(
        """
        INSERT INTO generated_articles (
          task_id, project_id, topic, article_markdown, model,
          meta_title, meta_description, schema_markup, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'draft')
        """,
        (
            task_id,
            project["id"],
            brief["topic"],
            article_markdown,
            settings.openai_model,
            meta_title,
            meta_description,
            schema_markup,
        ),
    )
    connection.commit()
    return get_generated_article(connection, task_id)
