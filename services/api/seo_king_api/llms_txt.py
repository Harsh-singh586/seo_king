from .audit import is_auditable_html_page, page_url

MAX_LLMS_TXT_PAGES = 20
MIN_CITATION_SCORE = 50


def citation_worthy_pages(connection, crawl_run_id: int) -> list[dict]:
    pages = connection.execute(
        "SELECT * FROM crawl_pages WHERE crawl_run_id = ? ORDER BY depth ASC, id ASC",
        (crawl_run_id,),
    ).fetchall()

    content_by_page = {
        row["crawl_page_id"]: row
        for row in connection.execute(
            "SELECT * FROM page_content_analysis WHERE crawl_run_id = ?", (crawl_run_id,)
        ).fetchall()
    }
    entity_by_page = {
        row["crawl_page_id"]: row
        for row in connection.execute(
            "SELECT * FROM page_entity_analysis WHERE crawl_run_id = ?", (crawl_run_id,)
        ).fetchall()
    }
    evidence_by_page = {
        row["crawl_page_id"]: row
        for row in connection.execute(
            "SELECT * FROM page_evidence_analysis WHERE crawl_run_id = ?", (crawl_run_id,)
        ).fetchall()
    }
    answer_by_page = {
        row["crawl_page_id"]: row
        for row in connection.execute(
            "SELECT * FROM page_answer_analysis WHERE crawl_run_id = ?", (crawl_run_id,)
        ).fetchall()
    }
    faq_by_page = {
        row["crawl_page_id"]: row
        for row in connection.execute(
            "SELECT * FROM page_faq_analysis WHERE crawl_run_id = ?", (crawl_run_id,)
        ).fetchall()
    }

    ranked = []
    for page in pages:
        if not is_auditable_html_page(page):
            continue

        # Citation-worthiness is the average of whichever per-page analyses
        # already ran for this page - entity clarity, evidence/proof, direct
        # answer readiness, and FAQ coverage all independently signal "an AI
        # engine could confidently cite this page," so no new scoring model
        # is needed, just an aggregate of scores that already exist.
        component_scores = []
        entity = entity_by_page.get(page["id"])
        evidence = evidence_by_page.get(page["id"])
        answer = answer_by_page.get(page["id"])
        faq = faq_by_page.get(page["id"])
        if entity is not None:
            component_scores.append(entity["entity_score"])
        if evidence is not None:
            component_scores.append(evidence["evidence_score"])
        if answer is not None:
            component_scores.append(answer["answer_score"])
        if faq is not None:
            component_scores.append(faq["faq_score"])

        if not component_scores:
            continue

        citation_score = round(sum(component_scores) / len(component_scores))
        if citation_score < MIN_CITATION_SCORE:
            continue

        content = content_by_page.get(page["id"])
        title = page["title"].strip() or page_url(page)
        description = (content["primary_topic"] if content is not None else "").strip()

        ranked.append(
            {
                "url": page_url(page),
                "title": title,
                "description": description,
                "citation_score": citation_score,
            }
        )

    ranked.sort(key=lambda item: (-item["citation_score"], item["title"]))
    return ranked[:MAX_LLMS_TXT_PAGES]


def build_llms_txt(connection, project_id: int) -> dict | None:
    project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if project is None:
        return None

    latest_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()

    if latest_run is None:
        return {
            "project_id": project_id,
            "project_name": project["name"],
            "domain": project["domain"],
            "crawl_run_id": None,
            "pages": [],
        }

    pages = citation_worthy_pages(connection, latest_run["id"])
    return {
        "project_id": project_id,
        "project_name": project["name"],
        "domain": project["domain"],
        "crawl_run_id": latest_run["id"],
        "pages": pages,
    }


def render_llms_txt(result: dict) -> str:
    lines = [f"# {result['project_name']}", ""]

    domain = result["domain"]
    lines.append(f"> {result['project_name']} ({domain})")
    lines.append("")

    if not result["pages"]:
        lines.append("No citation-worthy pages found yet - run a crawl and content/evidence/answer/FAQ analyses first.")
        lines.append("")
        return "\n".join(lines)

    lines.append("## Pages")
    lines.append("")
    for page in result["pages"]:
        note = page["description"] or f"Citation score: {page['citation_score']}/100"
        lines.append(f"- [{page['title']}]({page['url']}): {note}")
    lines.append("")
    return "\n".join(lines)
