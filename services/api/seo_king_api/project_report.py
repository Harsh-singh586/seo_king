from .execution_plan import analyze_execution_plan_for_run
from .opportunities import analyze_opportunities_for_run
from .scoring import summarize_audit
from .tasks import list_tasks_for_project
from .topic_research import analyze_topic_research_for_run


def build_project_report(connection, project_id: int) -> dict | None:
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
            "has_crawl_data": False,
            "audit_summary": None,
            "topic_research": None,
            "top_opportunities": [],
            "task_status_counts": {"backlog": 0, "in_progress": 0, "done": 0},
            "execution_plan_weeks": [],
        }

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
    }


def render_report_markdown(report: dict) -> str:
    lines = [
        f"# SEO Report: {report['project_name']}",
        "",
        f"**Domain:** {report['domain']}",
    ]

    if not report["has_crawl_data"]:
        lines.extend(["", "No crawl has been run yet. Run a crawl to generate a full report.", ""])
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

    topic_research = report["topic_research"]
    lines.extend(["## Topic & Question Gaps", ""])
    if topic_research and topic_research["zero_coverage_topics"]:
        lines.append("### Topics with Zero Page Coverage")
        lines.append("")
        for gap in topic_research["zero_coverage_topics"]:
            lines.append(f"- {gap['topic']} ({gap['topic_type']})")
        lines.append("")
    if topic_research and topic_research["missing_questions"]:
        lines.append("### Recurring Uncovered Questions")
        lines.append("")
        for gap in topic_research["missing_questions"][:5]:
            lines.append(
                f"- {gap['question']} (missing on {gap['missing_page_count']}/{gap['total_pages']} page(s))"
            )
        lines.append("")
    if not topic_research or (
        not topic_research["zero_coverage_topics"] and not topic_research["missing_questions"]
    ):
        lines.extend(["No significant topic or question gaps found.", ""])

    lines.extend(["## Top Opportunities", ""])
    if report["top_opportunities"]:
        for index, opportunity in enumerate(report["top_opportunities"], start=1):
            lines.append(
                f"{index}. **{opportunity['title']}** - {opportunity['impact']} impact / "
                f"{opportunity['effort']} effort"
            )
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

    if report["execution_plan_weeks"]:
        lines.append("## 30-Day Plan Overview")
        lines.append("")
        for week in report["execution_plan_weeks"]:
            lines.append(f"- Week {week['week']} (day {week['start_day']}-{week['end_day']}): {week['task_count']} task(s)")
        lines.append("")

    return "\n".join(lines)


def escape_html(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_report_html(report: dict) -> str:
    body_parts = [f"<h1>SEO Report: {escape_html(report['project_name'])}</h1>"]
    body_parts.append(f"<p class='meta'><strong>Domain:</strong> {escape_html(report['domain'])}</p>")

    if not report["has_crawl_data"]:
        body_parts.append("<p>No crawl has been run yet. Run a crawl to generate a full report.</p>")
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

    topic_research = report["topic_research"]
    body_parts.append("<h2>Topic &amp; Question Gaps</h2>")
    if topic_research and topic_research["zero_coverage_topics"]:
        body_parts.append("<h3>Topics with Zero Page Coverage</h3><ul>")
        for gap in topic_research["zero_coverage_topics"]:
            body_parts.append(f"<li>{escape_html(gap['topic'])} ({escape_html(gap['topic_type'])})</li>")
        body_parts.append("</ul>")
    if topic_research and topic_research["missing_questions"]:
        body_parts.append("<h3>Recurring Uncovered Questions</h3><ul>")
        for gap in topic_research["missing_questions"][:5]:
            body_parts.append(
                f"<li>{escape_html(gap['question'])} "
                f"(missing on {gap['missing_page_count']}/{gap['total_pages']} page(s))</li>"
            )
        body_parts.append("</ul>")
    if not topic_research or (
        not topic_research["zero_coverage_topics"] and not topic_research["missing_questions"]
    ):
        body_parts.append("<p>No significant topic or question gaps found.</p>")

    body_parts.append("<h2>Top Opportunities</h2>")
    if report["top_opportunities"]:
        body_parts.append("<ol>")
        for opportunity in report["top_opportunities"]:
            body_parts.append(
                f"<li><strong>{escape_html(opportunity['title'])}</strong> - "
                f"{opportunity['impact']} impact / {opportunity['effort']} effort</li>"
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

    if report["execution_plan_weeks"]:
        body_parts.append("<h2>30-Day Plan Overview</h2><ul>")
        for week in report["execution_plan_weeks"]:
            body_parts.append(
                f"<li>Week {week['week']} (day {week['start_day']}-{week['end_day']}): "
                f"{week['task_count']} task(s)</li>"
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
          margin: 0 auto; max-width: 760px; padding: 32px 40px; }}
  h1 {{ font-size: 24px; margin-bottom: 4px; }}
  h2 {{ border-top: 1px solid #dfe7e9; font-size: 16px; margin-top: 28px; padding-top: 16px;
        text-transform: uppercase; color: #3a5056; }}
  h3 {{ font-size: 13px; text-transform: uppercase; color: #5c6f76; }}
  p.meta {{ color: #5c6f76; font-size: 13px; margin: 2px 0; }}
  p.score {{ font-size: 40px; font-weight: 800; margin: 8px 0; }}
  p.score span {{ color: #5c6f76; font-size: 14px; font-weight: 700; margin-left: 8px;
                  text-transform: uppercase; vertical-align: middle; }}
  ul, ol {{ color: #4d5f65; font-size: 14px; line-height: 1.5; padding-left: 20px; }}
  li {{ margin-bottom: 4px; }}
</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""
