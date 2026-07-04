import json
import re

from .database import split_lines

HEADING_PATTERN = re.compile(r"^#{1,6}\s+(.*)")


def parse_markdown_sections(markdown: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    for line in markdown.splitlines():
        heading_match = HEADING_PATTERN.match(line)
        if heading_match:
            if current_heading is not None:
                sections.append((current_heading, "\n".join(current_lines).strip()))
            current_heading = heading_match.group(1).strip()
            current_lines = []
        else:
            current_lines.append(line)
    if current_heading is not None:
        sections.append((current_heading, "\n".join(current_lines).strip()))
    return sections


def build_faq_schema(sections: list[tuple[str, str]]) -> dict | None:
    # Reuses the real generated answer text for each question-style heading -
    # no separate LLM call, and no risk of the schema saying something the
    # visible article text doesn't.
    qa_pairs = [
        {
            "@type": "Question",
            "name": heading,
            "acceptedAnswer": {"@type": "Answer", "text": body[:1000]},
        }
        for heading, body in sections
        if heading.strip().endswith("?") and body
    ]
    if not qa_pairs:
        return None
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": qa_pairs}


def build_service_schema(brief: dict, project) -> dict:
    schema: dict = {
        "@context": "https://schema.org",
        "@type": "Service",
        "serviceType": brief["topic"],
        "provider": {"@type": "Organization", "name": project["name"]},
        "description": project["business_description"] or brief["topic"],
    }
    locations = split_lines(project["target_locations"])
    if locations:
        schema["areaServed"] = locations
    return schema


def build_schema_markup(article_markdown: str, brief: dict, project) -> str:
    sections = parse_markdown_sections(article_markdown)
    blocks = []
    if "FAQPage" in brief["schema_recommendations"]:
        faq_schema = build_faq_schema(sections)
        if faq_schema:
            blocks.append(faq_schema)
    if "Service" in brief["schema_recommendations"]:
        blocks.append(build_service_schema(brief, project))

    if not blocks:
        return ""
    return "\n\n".join(
        f'<script type="application/ld+json">\n{json.dumps(block, indent=2)}\n</script>' for block in blocks
    )
