import re

import httpx

from .content_brief import generate_brief

OPENAI_CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"

TITLE_SYSTEM_PROMPT = (
    "You generate blog article title options for a real local business's SEO/AEO content. Titles "
    "must be specific to the given topic/query and business, natural-sounding (not clickbait), "
    "include the core keyword phrase naturally, and stay under 60 characters where possible for "
    "search snippet display. Return exactly {count} titles as a plain numbered list, one per line, "
    "with no extra commentary."
)

SYSTEM_PROMPT = (
    "You are an expert content writer producing SEO, AEO (answer engine optimization), and GEO "
    "(generative engine optimization) ready articles for a real local business. Follow Google's "
    "E-E-A-T principles throughout: demonstrate genuine first-hand Experience specific to this "
    "business rather than generic industry filler, clear subject-matter Expertise, Authoritativeness "
    "through specific and concrete detail, and Trustworthiness through transparency and accuracy - "
    "never invent statistics, certifications, awards, or customer stories that were not provided. "
    "Open with a direct 2-3 sentence answer to the primary question before elaborating. Write in "
    "Markdown with proper heading structure matching the outline provided."
)


class ArticleGenerationError(Exception):
    pass


def build_user_prompt(brief: dict, project) -> str:
    lines = [
        f"Business name: {project['name']}",
        f"Business description: {project['business_description'] or 'Not provided.'}",
        f"Topic: {brief['topic']}",
        f"Page purpose / intent: {brief['page_purpose']} / {brief['search_intent']}",
        "",
        "Outline to follow (as headings, in this order):",
    ]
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


def get_generated_article(connection, task_id: int) -> dict | None:
    row = connection.execute(
        "SELECT * FROM generated_articles WHERE task_id = ? ORDER BY id DESC LIMIT 1",
        (task_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def generate_and_save_article(connection, task_id: int, settings) -> dict | None:
    brief = generate_brief(connection, task_id)
    if brief is None:
        return None
    task = connection.execute("SELECT * FROM opportunity_tasks WHERE id = ?", (task_id,)).fetchone()
    project = connection.execute("SELECT * FROM projects WHERE id = ?", (task["project_id"],)).fetchone()

    article_markdown = generate_article_text(brief, project, settings)

    connection.execute("DELETE FROM generated_articles WHERE task_id = ?", (task_id,))
    connection.execute(
        """
        INSERT INTO generated_articles (task_id, project_id, topic, article_markdown, model)
        VALUES (?, ?, ?, ?, ?)
        """,
        (task_id, project["id"], brief["topic"], article_markdown, settings.openai_model),
    )
    connection.commit()
    return get_generated_article(connection, task_id)
