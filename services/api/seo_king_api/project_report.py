from .content_analysis import load_json
from .execution_plan import analyze_execution_plan_for_run
from .facts_extraction import analyze_detected_facts_for_run
from .opportunities import analyze_opportunities_for_run
from .scoring import summarize_audit
from .tasks import list_tasks_for_project
from .topic_research import analyze_topic_research_for_run


def load_audit_findings(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM audit_findings WHERE crawl_run_id = ? ORDER BY severity, category",
        (crawl_run_id,),
    ).fetchall()
    return [
        {
            "category": row["category"],
            "finding_type": row["finding_type"],
            "severity": row["severity"],
            "url": row["url"],
            "title": row["title"],
            "evidence": row["evidence"],
            "recommendation": row["recommendation"],
        }
        for row in rows
    ]


def load_content_analyses(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM page_content_analysis WHERE crawl_run_id = ? ORDER BY url",
        (crawl_run_id,),
    ).fetchall()
    return [
        {
            "url": row["url"],
            "page_purpose": row["page_purpose"],
            "search_intent": row["search_intent"],
            "confidence": row["confidence"],
            "primary_topic": row["primary_topic"],
        }
        for row in rows
    ]


def load_answer_analyses(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM page_answer_analysis WHERE crawl_run_id = ? ORDER BY url",
        (crawl_run_id,),
    ).fetchall()
    return [
        {
            "url": row["url"],
            "answer_score": row["answer_score"],
            "answer_grade": row["answer_grade"],
            "direct_answer_present": bool(row["direct_answer_present"]),
            "recommendations": load_json(row["recommendations_json"], []),
        }
        for row in rows
    ]


def load_faq_analyses(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM page_faq_analysis WHERE crawl_run_id = ? ORDER BY url",
        (crawl_run_id,),
    ).fetchall()
    return [
        {
            "url": row["url"],
            "faq_score": row["faq_score"],
            "faq_grade": row["faq_grade"],
            "faq_schema_present": bool(row["faq_schema_present"]),
            "missing_questions": load_json(row["missing_questions_json"], []),
        }
        for row in rows
    ]


def load_entity_analyses(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM page_entity_analysis WHERE crawl_run_id = ? ORDER BY url",
        (crawl_run_id,),
    ).fetchall()
    return [
        {
            "url": row["url"],
            "entity_score": row["entity_score"],
            "entity_grade": row["entity_grade"],
            "primary_entity": row["primary_entity"],
            "missing_entities": load_json(row["missing_entities_json"], []),
        }
        for row in rows
    ]


def load_evidence_analyses(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM page_evidence_analysis WHERE crawl_run_id = ? ORDER BY url",
        (crawl_run_id,),
    ).fetchall()
    return [
        {
            "url": row["url"],
            "evidence_score": row["evidence_score"],
            "evidence_grade": row["evidence_grade"],
            "external_link_count": row["external_link_count"],
            "recommendations": load_json(row["recommendations_json"], []),
        }
        for row in rows
    ]


def load_ai_crawler_access(connection, crawl_run_id: int) -> dict | None:
    row = connection.execute(
        "SELECT * FROM ai_crawler_access WHERE crawl_run_id = ?",
        (crawl_run_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "robots_txt_found": bool(row["robots_txt_found"]),
        "oai_searchbot_allowed": bool(row["oai_searchbot_allowed"]),
        "gptbot_allowed": bool(row["gptbot_allowed"]),
        "chatgpt_user_allowed": bool(row["chatgpt_user_allowed"]),
        "claudebot_allowed": bool(row["claudebot_allowed"]),
        "perplexitybot_allowed": bool(row["perplexitybot_allowed"]),
    }


def load_search_bot_access(connection, crawl_run_id: int) -> dict | None:
    row = connection.execute(
        "SELECT * FROM search_bot_access WHERE crawl_run_id = ?",
        (crawl_run_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "robots_txt_found": bool(row["robots_txt_found"]),
        "googlebot_allowed": bool(row["googlebot_allowed"]),
        "google_extended_allowed": bool(row["google_extended_allowed"]),
        "bingbot_allowed": bool(row["bingbot_allowed"]),
    }


def load_crawl_pages(connection, crawl_run_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT * FROM crawl_pages WHERE crawl_run_id = ? ORDER BY depth ASC, id ASC",
        (crawl_run_id,),
    ).fetchall()
    return [
        {
            "url": row["final_url"] or row["requested_url"],
            "status_code": row["status_code"],
            "title": row["title"],
            "word_count": row["word_count"],
            "depth": row["depth"],
        }
        for row in rows
    ]


def load_generated_articles(connection, project_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT generated_articles.*, opportunity_tasks.title AS task_title
        FROM generated_articles
        JOIN opportunity_tasks ON opportunity_tasks.id = generated_articles.task_id
        WHERE generated_articles.project_id = ?
        ORDER BY generated_articles.id DESC
        """,
        (project_id,),
    ).fetchall()
    return [
        {
            "task_title": row["task_title"],
            "topic": row["topic"],
            "status": row["status"],
            "meta_title": row["meta_title"],
            "meta_description": row["meta_description"],
            "article_markdown": row["article_markdown"],
            "schema_markup": row["schema_markup"],
            "model": row["model"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def load_gsc_keywords(connection, project_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT * FROM gsc_striking_distance_keywords
        WHERE project_id = ?
        ORDER BY impressions DESC
        """,
        (project_id,),
    ).fetchall()
    return [
        {
            "query": row["query"],
            "page": row["page"],
            "impressions": row["impressions"],
            "clicks": row["clicks"],
            "position": row["position"],
        }
        for row in rows
    ]


def build_project_report(connection, project_id: int) -> dict | None:
    project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if project is None:
        return None

    latest_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()

    empty_report = {
        "project_id": project_id,
        "project_name": project["name"],
        "domain": project["domain"],
        "crawl_run_id": None,
        "has_crawl_data": False,
        "audit_summary": None,
        "topic_research": None,
        "top_opportunities": [],
        "task_status_counts": {"backlog": 0, "in_progress": 0, "done": 0},
        "execution_plan_weeks": [],
    }

    # Content generated so far isn't tied to a crawl - surface it even if no
    # crawl has been run yet, so the exported report never silently drops it.
    generated_articles = load_generated_articles(connection, project_id)
    gsc_keywords = load_gsc_keywords(connection, project_id)
    empty_report["generated_articles"] = generated_articles
    empty_report["gsc_keywords"] = gsc_keywords

    if latest_run is None:
        return empty_report

    crawl_run_id = latest_run["id"]
    finding_rows = connection.execute(
        "SELECT * FROM audit_findings WHERE crawl_run_id = ?",
        (crawl_run_id,),
    ).fetchall()
    audit_summary = summarize_audit(latest_run, finding_rows)
    topic_research = analyze_topic_research_for_run(connection, crawl_run_id)
    opportunities = analyze_opportunities_for_run(connection, crawl_run_id)
    execution_plan = analyze_execution_plan_for_run(connection, crawl_run_id)
    task_rows = list_tasks_for_project(connection, project_id)

    task_status_counts = {"backlog": 0, "in_progress": 0, "done": 0}
    for row in task_rows:
        status = row["status"]
        if status in task_status_counts:
            task_status_counts[status] += 1

    execution_plan_weeks = [
        {
            "week": week["week"],
            "start_day": week["start_day"],
            "end_day": week["end_day"],
            "task_count": len(week["opportunities"]),
        }
        for week in (execution_plan["weeks"] if execution_plan else [])
    ]
    execution_plan_full = [
        {
            "week": week["week"],
            "start_day": week["start_day"],
            "end_day": week["end_day"],
            "opportunities": [
                {"title": item["title"], "impact": item["impact"], "effort": item["effort"]}
                for item in week["opportunities"]
            ],
        }
        for week in (execution_plan["weeks"] if execution_plan else [])
    ]

    return {
        "project_id": project_id,
        "project_name": project["name"],
        "domain": project["domain"],
        "crawl_run_id": crawl_run_id,
        "has_crawl_data": True,
        "audit_summary": audit_summary,
        "topic_research": topic_research,
        "top_opportunities": opportunities[:10],
        "task_status_counts": task_status_counts,
        "execution_plan_weeks": execution_plan_weeks,
        # Full-detail appendix data - not used by the on-screen summary widget,
        # only by the exported Markdown/HTML report, so the export doesn't
        # stay capped to the same short lists shown on screen.
        "audit_findings": load_audit_findings(connection, crawl_run_id),
        "content_analyses": load_content_analyses(connection, crawl_run_id),
        "answer_analyses": load_answer_analyses(connection, crawl_run_id),
        "faq_analyses": load_faq_analyses(connection, crawl_run_id),
        "entity_analyses": load_entity_analyses(connection, crawl_run_id),
        "evidence_analyses": load_evidence_analyses(connection, crawl_run_id),
        "ai_crawler_access": load_ai_crawler_access(connection, crawl_run_id),
        "search_bot_access": load_search_bot_access(connection, crawl_run_id),
        "detected_facts": analyze_detected_facts_for_run(connection, crawl_run_id),
        "all_opportunities": opportunities,
        "tasks": [
            {
                "title": row["title"],
                "status": row["status"],
                "impact": row["impact"],
                "effort": row["effort"],
                "target_url": row["target_url"],
            }
            for row in task_rows
        ],
        "execution_plan_full": execution_plan_full,
        "crawl_pages": load_crawl_pages(connection, crawl_run_id),
        "generated_articles": generated_articles,
        "gsc_keywords": gsc_keywords,
    }


def render_article_lines(articles: list[dict]) -> list[str]:
    lines = []
    for article in articles:
        lines.append(f"### {article['task_title']} ({article['status']})")
        lines.append("")
        lines.append(f"- Topic: {article['topic']}")
        lines.append(f"- Model: {article['model']}")
        if article["meta_title"]:
            lines.append(f"- Meta title: {article['meta_title']}")
        if article["meta_description"]:
            lines.append(f"- Meta description: {article['meta_description']}")
        lines.append("")
        lines.append("**Article:**")
        lines.append("")
        lines.append(article["article_markdown"])
        lines.append("")
        if article["schema_markup"]:
            lines.append("**Schema markup (paste into page `<head>`):**")
            lines.append("")
            lines.append("```html")
            lines.append(article["schema_markup"])
            lines.append("```")
            lines.append("")
    return lines


def render_report_markdown(report: dict) -> str:
    lines = [
        f"# SEO Report: {report['project_name']}",
        "",
        f"**Domain:** {report['domain']}",
    ]

    if not report["has_crawl_data"]:
        lines.extend(["", "No crawl has been run yet. Run a crawl to generate a full report.", ""])
        if report.get("generated_articles"):
            lines.extend(["## Generated Content", ""])
            lines.extend(render_article_lines(report["generated_articles"]))
        return "\n".join(lines)

    lines.extend([f"**Generated from crawl run:** #{report['crawl_run_id']}", ""])

    summary = report["audit_summary"]
    lines.extend(
        [
            "## Audit Summary",
            "",
            f"- Overall score: {summary['overall_score']} (Grade {summary['grade']})",
            f"- Findings: {summary['finding_count']} ({summary['penalty']} penalty point(s))",
            f"- Pages: {summary['pages_fetched']} fetched, {summary['pages_skipped']} skipped, "
            f"{summary['pages_errored']} errored",
            "",
        ]
    )
    if summary["category_scores"]:
        lines.append("### Category Scores")
        lines.append("")
        for category in summary["category_scores"]:
            lines.append(
                f"- {category['category']}: {category['score']} "
                f"(Grade {category['grade']}, {category['finding_count']} finding(s))"
            )
        lines.append("")

    if report["audit_findings"]:
        lines.append("### All Audit Findings")
        lines.append("")
        for finding in report["audit_findings"]:
            lines.append(f"- **[{finding['severity'].upper()}] {finding['category']}: {finding['title']}**")
            lines.append(f"  - URL: {finding['url']}")
            if finding["evidence"]:
                lines.append(f"  - Evidence: {finding['evidence']}")
            if finding["recommendation"]:
                lines.append(f"  - Recommendation: {finding['recommendation']}")
        lines.append("")

    topic_research = report["topic_research"]
    lines.extend(["## Topic & Question Gaps", ""])
    if topic_research and topic_research["zero_coverage_topics"]:
        lines.append("### Topics with Zero Page Coverage")
        lines.append("")
        for gap in topic_research["zero_coverage_topics"]:
            lines.append(f"- {gap['topic']} ({gap['topic_type']})")
        lines.append("")
    if topic_research and topic_research["missing_entities"]:
        lines.append("### Recurring Under-Covered Entities")
        lines.append("")
        for gap in topic_research["missing_entities"]:
            lines.append(f"- {gap['topic']} (missing on {gap['missing_page_count']}/{gap['total_pages']} page(s))")
        lines.append("")
    if topic_research and topic_research["missing_questions"]:
        lines.append("### Recurring Uncovered Questions")
        lines.append("")
        for gap in topic_research["missing_questions"]:
            lines.append(
                f"- {gap['question']} (missing on {gap['missing_page_count']}/{gap['total_pages']} page(s))"
            )
        lines.append("")
    if topic_research and topic_research["audience_landing_page_gaps"]:
        lines.append("### Missing Audience-Specific Landing Pages")
        lines.append("")
        for gap in topic_research["audience_landing_page_gaps"]:
            lines.append(f"- {gap['topic']} ({gap['topic_type']})")
        lines.append("")
    if not topic_research or not any(
        topic_research[key]
        for key in ("zero_coverage_topics", "missing_entities", "missing_questions", "audience_landing_page_gaps")
    ):
        lines.extend(["No significant topic or question gaps found.", ""])

    lines.extend(["## All Opportunities", ""])
    if report["all_opportunities"]:
        for index, opportunity in enumerate(report["all_opportunities"], start=1):
            lines.append(
                f"{index}. **{opportunity['title']}** - {opportunity['impact']} impact / "
                f"{opportunity['effort']} effort"
            )
            if opportunity.get("evidence"):
                lines.append(f"   - {opportunity['evidence']}")
    else:
        lines.append("No open opportunities found.")
    lines.append("")

    counts = report["task_status_counts"]
    lines.extend(
        [
            "## Task Board",
            "",
            f"- Backlog: {counts['backlog']}",
            f"- In Progress: {counts['in_progress']}",
            f"- Done: {counts['done']}",
            "",
        ]
    )
    if report["tasks"]:
        lines.append("### All Tasks")
        lines.append("")
        for task in report["tasks"]:
            lines.append(
                f"- [{task['status']}] **{task['title']}** ({task['impact']} impact / {task['effort']} effort)"
                + (f" - {task['target_url']}" if task["target_url"] else "")
            )
        lines.append("")

    if report["execution_plan_full"]:
        lines.append("## 30-Day Plan")
        lines.append("")
        for week in report["execution_plan_full"]:
            lines.append(f"### Week {week['week']} (day {week['start_day']}-{week['end_day']})")
            lines.append("")
            for item in week["opportunities"]:
                lines.append(f"- **{item['title']}** - {item['impact']} impact / {item['effort']} effort")
            lines.append("")

    if report["content_analyses"]:
        lines.append("## Content Intent by Page")
        lines.append("")
        for item in report["content_analyses"]:
            lines.append(
                f"- {item['url']} - {item['page_purpose']} / {item['search_intent']} "
                f"(confidence {item['confidence']}) - topic: {item['primary_topic']}"
            )
        lines.append("")

    if report["answer_analyses"]:
        lines.append("## Answer Readiness by Page")
        lines.append("")
        for item in report["answer_analyses"]:
            lines.append(
                f"- {item['url']} - {item['answer_score']} ({item['answer_grade']}), "
                f"direct answer: {'yes' if item['direct_answer_present'] else 'no'}"
            )
            for recommendation in item["recommendations"]:
                lines.append(f"  - {recommendation}")
        lines.append("")

    if report["faq_analyses"]:
        lines.append("## FAQ Coverage by Page")
        lines.append("")
        for item in report["faq_analyses"]:
            lines.append(
                f"- {item['url']} - {item['faq_score']} ({item['faq_grade']}), "
                f"schema: {'yes' if item['faq_schema_present'] else 'no'}"
            )
            for question in item["missing_questions"]:
                lines.append(f"  - Missing: {question}")
        lines.append("")

    if report["entity_analyses"]:
        lines.append("## Entity Clarity by Page")
        lines.append("")
        for item in report["entity_analyses"]:
            lines.append(
                f"- {item['url']} - {item['entity_score']} ({item['entity_grade']}), "
                f"primary entity: {item['primary_entity']}"
            )
            for entity in item["missing_entities"]:
                lines.append(f"  - Missing: {entity}")
        lines.append("")

    if report["evidence_analyses"]:
        lines.append("## Evidence & Citations by Page")
        lines.append("")
        for item in report["evidence_analyses"]:
            lines.append(
                f"- {item['url']} - {item['evidence_score']} ({item['evidence_grade']}), "
                f"{item['external_link_count']} outbound link(s)"
            )
            for recommendation in item["recommendations"]:
                lines.append(f"  - {recommendation}")
        lines.append("")

    if report["ai_crawler_access"]:
        access = report["ai_crawler_access"]
        lines.append("## AI Crawler Access")
        lines.append("")
        lines.append(f"- robots.txt found: {'yes' if access['robots_txt_found'] else 'no'}")
        lines.append(f"- OAI-SearchBot: {'allowed' if access['oai_searchbot_allowed'] else 'blocked'}")
        lines.append(f"- GPTBot: {'allowed' if access['gptbot_allowed'] else 'blocked'}")
        lines.append(f"- ChatGPT-User: {'allowed' if access['chatgpt_user_allowed'] else 'blocked'}")
        lines.append(f"- ClaudeBot: {'allowed' if access['claudebot_allowed'] else 'blocked'}")
        lines.append(f"- PerplexityBot: {'allowed' if access['perplexitybot_allowed'] else 'blocked'}")
        lines.append("")

    if report["search_bot_access"]:
        access = report["search_bot_access"]
        lines.append("## Search Engine Bot Access")
        lines.append("")
        lines.append(f"- robots.txt found: {'yes' if access['robots_txt_found'] else 'no'}")
        lines.append(f"- Googlebot: {'allowed' if access['googlebot_allowed'] else 'blocked'}")
        lines.append(f"- Google-Extended: {'allowed' if access['google_extended_allowed'] else 'blocked'}")
        lines.append(f"- Bingbot: {'allowed' if access['bingbot_allowed'] else 'blocked'}")
        lines.append("")

    if report["detected_facts"]:
        lines.append("## Detected Facts (review before adding to Verified Facts)")
        lines.append("")
        for fact in report["detected_facts"]:
            lines.append(f"- [{fact['type']}] {fact['text']} (source: {fact['url']})")
        lines.append("")

    if report["gsc_keywords"]:
        lines.append("## Search Console Striking-Distance Keywords")
        lines.append("")
        for keyword in report["gsc_keywords"]:
            lines.append(
                f"- \"{keyword['query']}\" -> {keyword['page']} "
                f"(position {keyword['position']:.1f}, {keyword['impressions']} impressions, "
                f"{keyword['clicks']} clicks)"
            )
        lines.append("")

    if report["generated_articles"]:
        lines.append("## Generated Content")
        lines.append("")
        lines.extend(render_article_lines(report["generated_articles"]))

    if report["crawl_pages"]:
        lines.append("## Crawled Page Inventory")
        lines.append("")
        for page in report["crawl_pages"]:
            lines.append(
                f"- {page['url']} - {page['status_code']} - {page['word_count']} word(s) - {page['title']}"
            )
        lines.append("")

    return "\n".join(lines)


def escape_html(value) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_article_html(articles: list[dict]) -> list[str]:
    parts = []
    for article in articles:
        parts.append(f"<h3>{escape_html(article['task_title'])} ({escape_html(article['status'])})</h3>")
        parts.append("<ul>")
        parts.append(f"<li>Topic: {escape_html(article['topic'])}</li>")
        parts.append(f"<li>Model: {escape_html(article['model'])}</li>")
        if article["meta_title"]:
            parts.append(f"<li>Meta title: {escape_html(article['meta_title'])}</li>")
        if article["meta_description"]:
            parts.append(f"<li>Meta description: {escape_html(article['meta_description'])}</li>")
        parts.append("</ul>")
        parts.append(f"<pre>{escape_html(article['article_markdown'])}</pre>")
        if article["schema_markup"]:
            parts.append("<p><strong>Schema markup (paste into page &lt;head&gt;):</strong></p>")
            parts.append(f"<pre>{escape_html(article['schema_markup'])}</pre>")
    return parts


def render_report_html(report: dict) -> str:
    body_parts = [f"<h1>SEO Report: {escape_html(report['project_name'])}</h1>"]
    body_parts.append(f"<p class='meta'><strong>Domain:</strong> {escape_html(report['domain'])}</p>")

    if not report["has_crawl_data"]:
        body_parts.append("<p>No crawl has been run yet. Run a crawl to generate a full report.</p>")
        if report.get("generated_articles"):
            body_parts.append("<h2>Generated Content</h2>")
            body_parts.extend(render_article_html(report["generated_articles"]))
        return wrap_report_html(report["project_name"], "\n".join(body_parts))

    body_parts.append(
        f"<p class='meta'><strong>Generated from crawl run:</strong> #{report['crawl_run_id']}</p>"
    )

    summary = report["audit_summary"]
    body_parts.append("<h2>Audit Summary</h2>")
    body_parts.append(
        f"<p class='score' data-grade='{summary['grade']}'>{summary['overall_score']} "
        f"<span>Grade {summary['grade']}</span></p>"
    )
    body_parts.append(
        f"<ul><li>Findings: {summary['finding_count']} ({summary['penalty']} penalty point(s))</li>"
        f"<li>Pages: {summary['pages_fetched']} fetched, {summary['pages_skipped']} skipped, "
        f"{summary['pages_errored']} errored</li></ul>"
    )
    if summary["category_scores"]:
        body_parts.append("<h3>Category Scores</h3><ul>")
        for category in summary["category_scores"]:
            body_parts.append(
                f"<li>{escape_html(category['category'])}: {category['score']} "
                f"(Grade {category['grade']}, {category['finding_count']} finding(s))</li>"
            )
        body_parts.append("</ul>")

    if report["audit_findings"]:
        body_parts.append("<h3>All Audit Findings</h3><ul>")
        for finding in report["audit_findings"]:
            body_parts.append(
                f"<li><strong>[{escape_html(finding['severity'].upper())}] "
                f"{escape_html(finding['category'])}: {escape_html(finding['title'])}</strong><br/>"
                f"URL: {escape_html(finding['url'])}"
                + (f"<br/>Evidence: {escape_html(finding['evidence'])}" if finding["evidence"] else "")
                + (
                    f"<br/>Recommendation: {escape_html(finding['recommendation'])}"
                    if finding["recommendation"]
                    else ""
                )
                + "</li>"
            )
        body_parts.append("</ul>")

    topic_research = report["topic_research"]
    body_parts.append("<h2>Topic &amp; Question Gaps</h2>")
    if topic_research and topic_research["zero_coverage_topics"]:
        body_parts.append("<h3>Topics with Zero Page Coverage</h3><ul>")
        for gap in topic_research["zero_coverage_topics"]:
            body_parts.append(f"<li>{escape_html(gap['topic'])} ({escape_html(gap['topic_type'])})</li>")
        body_parts.append("</ul>")
    if topic_research and topic_research["missing_entities"]:
        body_parts.append("<h3>Recurring Under-Covered Entities</h3><ul>")
        for gap in topic_research["missing_entities"]:
            body_parts.append(
                f"<li>{escape_html(gap['topic'])} "
                f"(missing on {gap['missing_page_count']}/{gap['total_pages']} page(s))</li>"
            )
        body_parts.append("</ul>")
    if topic_research and topic_research["missing_questions"]:
        body_parts.append("<h3>Recurring Uncovered Questions</h3><ul>")
        for gap in topic_research["missing_questions"]:
            body_parts.append(
                f"<li>{escape_html(gap['question'])} "
                f"(missing on {gap['missing_page_count']}/{gap['total_pages']} page(s))</li>"
            )
        body_parts.append("</ul>")
    if topic_research and topic_research["audience_landing_page_gaps"]:
        body_parts.append("<h3>Missing Audience-Specific Landing Pages</h3><ul>")
        for gap in topic_research["audience_landing_page_gaps"]:
            body_parts.append(f"<li>{escape_html(gap['topic'])} ({escape_html(gap['topic_type'])})</li>")
        body_parts.append("</ul>")
    if not topic_research or not any(
        topic_research[key]
        for key in ("zero_coverage_topics", "missing_entities", "missing_questions", "audience_landing_page_gaps")
    ):
        body_parts.append("<p>No significant topic or question gaps found.</p>")

    body_parts.append("<h2>All Opportunities</h2>")
    if report["all_opportunities"]:
        body_parts.append("<ol>")
        for opportunity in report["all_opportunities"]:
            body_parts.append(
                f"<li><strong>{escape_html(opportunity['title'])}</strong> - "
                f"{opportunity['impact']} impact / {opportunity['effort']} effort"
                + (f"<br/>{escape_html(opportunity['evidence'])}" if opportunity.get("evidence") else "")
                + "</li>"
            )
        body_parts.append("</ol>")
    else:
        body_parts.append("<p>No open opportunities found.</p>")

    counts = report["task_status_counts"]
    body_parts.append("<h2>Task Board</h2>")
    body_parts.append(
        f"<ul><li>Backlog: {counts['backlog']}</li>"
        f"<li>In Progress: {counts['in_progress']}</li>"
        f"<li>Done: {counts['done']}</li></ul>"
    )
    if report["tasks"]:
        body_parts.append("<h3>All Tasks</h3><ul>")
        for task in report["tasks"]:
            body_parts.append(
                f"<li>[{escape_html(task['status'])}] <strong>{escape_html(task['title'])}</strong> "
                f"({task['impact']} impact / {task['effort']} effort)"
                + (f" - {escape_html(task['target_url'])}" if task["target_url"] else "")
                + "</li>"
            )
        body_parts.append("</ul>")

    if report["execution_plan_full"]:
        body_parts.append("<h2>30-Day Plan</h2>")
        for week in report["execution_plan_full"]:
            body_parts.append(f"<h3>Week {week['week']} (day {week['start_day']}-{week['end_day']})</h3><ul>")
            for item in week["opportunities"]:
                body_parts.append(
                    f"<li><strong>{escape_html(item['title'])}</strong> - "
                    f"{item['impact']} impact / {item['effort']} effort</li>"
                )
            body_parts.append("</ul>")

    if report["content_analyses"]:
        body_parts.append("<h2>Content Intent by Page</h2><ul>")
        for item in report["content_analyses"]:
            body_parts.append(
                f"<li>{escape_html(item['url'])} - {escape_html(item['page_purpose'])} / "
                f"{escape_html(item['search_intent'])} (confidence {item['confidence']}) - "
                f"topic: {escape_html(item['primary_topic'])}</li>"
            )
        body_parts.append("</ul>")

    if report["answer_analyses"]:
        body_parts.append("<h2>Answer Readiness by Page</h2><ul>")
        for item in report["answer_analyses"]:
            recs = "".join(f"<br/>- {escape_html(r)}" for r in item["recommendations"])
            body_parts.append(
                f"<li>{escape_html(item['url'])} - {item['answer_score']} ({escape_html(item['answer_grade'])}), "
                f"direct answer: {'yes' if item['direct_answer_present'] else 'no'}{recs}</li>"
            )
        body_parts.append("</ul>")

    if report["faq_analyses"]:
        body_parts.append("<h2>FAQ Coverage by Page</h2><ul>")
        for item in report["faq_analyses"]:
            missing = "".join(f"<br/>- Missing: {escape_html(q)}" for q in item["missing_questions"])
            body_parts.append(
                f"<li>{escape_html(item['url'])} - {item['faq_score']} ({escape_html(item['faq_grade'])}), "
                f"schema: {'yes' if item['faq_schema_present'] else 'no'}{missing}</li>"
            )
        body_parts.append("</ul>")

    if report["entity_analyses"]:
        body_parts.append("<h2>Entity Clarity by Page</h2><ul>")
        for item in report["entity_analyses"]:
            missing = "".join(f"<br/>- Missing: {escape_html(e)}" for e in item["missing_entities"])
            body_parts.append(
                f"<li>{escape_html(item['url'])} - {item['entity_score']} ({escape_html(item['entity_grade'])}), "
                f"primary entity: {escape_html(item['primary_entity'])}{missing}</li>"
            )
        body_parts.append("</ul>")

    if report["evidence_analyses"]:
        body_parts.append("<h2>Evidence &amp; Citations by Page</h2><ul>")
        for item in report["evidence_analyses"]:
            recs = "".join(f"<br/>- {escape_html(r)}" for r in item["recommendations"])
            body_parts.append(
                f"<li>{escape_html(item['url'])} - {item['evidence_score']} "
                f"({escape_html(item['evidence_grade'])}), {item['external_link_count']} outbound link(s){recs}</li>"
            )
        body_parts.append("</ul>")

    if report["ai_crawler_access"]:
        access = report["ai_crawler_access"]
        body_parts.append("<h2>AI Crawler Access</h2><ul>")
        body_parts.append(f"<li>robots.txt found: {'yes' if access['robots_txt_found'] else 'no'}</li>")
        body_parts.append(f"<li>OAI-SearchBot: {'allowed' if access['oai_searchbot_allowed'] else 'blocked'}</li>")
        body_parts.append(f"<li>GPTBot: {'allowed' if access['gptbot_allowed'] else 'blocked'}</li>")
        body_parts.append(f"<li>ChatGPT-User: {'allowed' if access['chatgpt_user_allowed'] else 'blocked'}</li>")
        body_parts.append(f"<li>ClaudeBot: {'allowed' if access['claudebot_allowed'] else 'blocked'}</li>")
        body_parts.append(f"<li>PerplexityBot: {'allowed' if access['perplexitybot_allowed'] else 'blocked'}</li>")
        body_parts.append("</ul>")

    if report["search_bot_access"]:
        access = report["search_bot_access"]
        body_parts.append("<h2>Search Engine Bot Access</h2><ul>")
        body_parts.append(f"<li>robots.txt found: {'yes' if access['robots_txt_found'] else 'no'}</li>")
        body_parts.append(f"<li>Googlebot: {'allowed' if access['googlebot_allowed'] else 'blocked'}</li>")
        body_parts.append(
            f"<li>Google-Extended: {'allowed' if access['google_extended_allowed'] else 'blocked'}</li>"
        )
        body_parts.append(f"<li>Bingbot: {'allowed' if access['bingbot_allowed'] else 'blocked'}</li>")
        body_parts.append("</ul>")

    if report["detected_facts"]:
        body_parts.append("<h2>Detected Facts (review before adding to Verified Facts)</h2><ul>")
        for fact in report["detected_facts"]:
            body_parts.append(
                f"<li>[{escape_html(fact['type'])}] {escape_html(fact['text'])} "
                f"(source: {escape_html(fact['url'])})</li>"
            )
        body_parts.append("</ul>")

    if report["gsc_keywords"]:
        body_parts.append("<h2>Search Console Striking-Distance Keywords</h2><ul>")
        for keyword in report["gsc_keywords"]:
            body_parts.append(
                f"<li>&quot;{escape_html(keyword['query'])}&quot; -&gt; {escape_html(keyword['page'])} "
                f"(position {keyword['position']:.1f}, {keyword['impressions']} impressions, "
                f"{keyword['clicks']} clicks)</li>"
            )
        body_parts.append("</ul>")

    if report["generated_articles"]:
        body_parts.append("<h2>Generated Content</h2>")
        body_parts.extend(render_article_html(report["generated_articles"]))

    if report["crawl_pages"]:
        body_parts.append("<h2>Crawled Page Inventory</h2><ul>")
        for page in report["crawl_pages"]:
            body_parts.append(
                f"<li>{escape_html(page['url'])} - {page['status_code']} - "
                f"{page['word_count']} word(s) - {escape_html(page['title'])}</li>"
            )
        body_parts.append("</ul>")

    return wrap_report_html(report["project_name"], "\n".join(body_parts))


def wrap_report_html(project_name: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>SEO Report: {escape_html(project_name)}</title>
<style>
  body {{ background: #f7f9fa; color: #172026; font-family: -apple-system, "Segoe UI", sans-serif;
         margin: 0; padding: 32px; }}
  main {{ background: #ffffff; border: 1px solid #dfe7e9; border-radius: 12px;
          margin: 0 auto; max-width: 860px; padding: 32px 40px; }}
  h1 {{ font-size: 24px; margin-bottom: 4px; }}
  h2 {{ border-top: 1px solid #dfe7e9; font-size: 16px; margin-top: 28px; padding-top: 16px;
        text-transform: uppercase; color: #3a5056; }}
  h3 {{ font-size: 13px; text-transform: uppercase; color: #5c6f76; }}
  p.meta {{ color: #5c6f76; font-size: 13px; margin: 2px 0; }}
  p.score {{ font-size: 40px; font-weight: 800; margin: 8px 0; }}
  p.score span {{ color: #5c6f76; font-size: 14px; font-weight: 700; margin-left: 8px;
                  text-transform: uppercase; vertical-align: middle; }}
  ul, ol {{ color: #4d5f65; font-size: 14px; line-height: 1.5; padding-left: 20px; }}
  li {{ margin-bottom: 8px; }}
</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""
