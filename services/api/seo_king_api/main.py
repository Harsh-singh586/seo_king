import json

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import RedirectResponse

from .ai_crawler_analysis import analyze_ai_crawler_access, save_ai_crawler_access
from .answer_analysis import analyze_answer_readiness, save_answer_readiness
from .audit import analyze_audit_findings, save_audit_findings
from .config import get_settings
from .content_analysis import analyze_page_content, save_page_content_analysis
from .article_generation import (
    ArticleGenerationError,
    generate_and_save_article,
    generate_funnel_topic_ideas,
    generate_title_suggestions,
    get_generated_article,
    update_article_status,
)
from .content_brief import generate_brief, render_brief_markdown
from .crawler import run_crawl
from .database import connect, initialize_database, join_lines, row_to_dict, split_lines
from .entity_analysis import analyze_entity_clarity, save_entity_clarity
from .evidence_analysis import analyze_evidence, save_evidence_analysis
from .faq_analysis import analyze_faq_coverage, save_faq_coverage
from .llm_page_analysis import clear_cache_for_run
from .models import (
    AiCrawlerAccess,
    ArticleStatusUpdate,
    AuditFinding,
    AuditSummary,
    CrawlPage,
    CrawlRun,
    ContentBrief,
    CrawlRunCreate,
    DetectedFact,
    ExecutionPlan,
    FunnelTopicIdeasResponse,
    GeneratedArticle,
    GscAuthUrl,
    GscStatus,
    GscStrikingDistanceKeyword,
    LlmsTxtResult,
    Opportunity,
    OpportunityTask,
    PageAnswerAnalysis,
    PageContentAnalysis,
    PageEntityAnalysis,
    PageEvidenceAnalysis,
    PageFaqAnalysis,
    Project,
    ProjectCreate,
    ProjectGraph,
    ProjectReport,
    SearchBotAccess,
    TaskStatusUpdate,
    TitleSuggestionRequest,
    TitleSuggestionResponse,
    TopicResearch,
)
from .execution_plan import analyze_execution_plan_for_project, analyze_execution_plan_for_run
from .facts_extraction import analyze_detected_facts_for_project, analyze_detected_facts_for_run
from .llms_txt import build_llms_txt, render_llms_txt
from .gsc_integration import (
    GscError,
    build_auth_url,
    disconnect as gsc_disconnect,
    exchange_code_for_tokens,
    get_connection,
    list_striking_distance_keywords,
    save_connection,
    sync_striking_distance_keywords,
)
from .opportunities import analyze_opportunities_for_project, analyze_opportunities_for_run
from .project_graph import build_project_graph
from .project_report import build_project_report, render_report_html, render_report_markdown
from .tasks import list_tasks_for_project, sync_opportunity_tasks_for_run, update_task_status
from .robots_analysis import analyze_search_bot_access, build_search_bot_findings, save_search_bot_access
from .scoring import summarize_audit
from .topic_research import analyze_topic_research, analyze_topic_research_for_run

settings = get_settings()
initialize_database(settings.database_path)

app = FastAPI(title=settings.app_name)


def serialize_project(row) -> Project:
    data = row_to_dict(row)
    data["target_locations"] = split_lines(data.pop("target_locations"))
    data["services"] = split_lines(data.pop("services"))
    data["competitors"] = split_lines(data.pop("competitors"))
    data["target_audiences"] = split_lines(data.pop("target_audiences"))
    return Project(**data)


def serialize_crawl_run(row) -> CrawlRun:
    return CrawlRun(**row_to_dict(row))


def load_json(value: str, fallback):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def serialize_crawl_page(row) -> CrawlPage:
    data = row_to_dict(row)
    data["headings"] = load_json(data.pop("headings_json"), [])
    data["internal_links"] = load_json(data.pop("internal_links_json"), [])
    data["external_links"] = load_json(data.pop("external_links_json"), [])
    data["image_alt_text"] = load_json(data.pop("image_alt_text_json"), [])
    data["json_ld"] = load_json(data.pop("json_ld_json"), [])
    data["open_graph"] = load_json(data.pop("open_graph_json"), {})
    return CrawlPage(**data)


def serialize_audit_finding(row) -> AuditFinding:
    return AuditFinding(**row_to_dict(row))


def load_audit_finding_rows(connection, crawl_run_id: int):
    return connection.execute(
        """
        SELECT *
        FROM audit_findings
        WHERE crawl_run_id = ?
        ORDER BY
          CASE severity
            WHEN 'critical' THEN 1
            WHEN 'high' THEN 2
            WHEN 'medium' THEN 3
            WHEN 'low' THEN 4
            ELSE 5
          END,
          id ASC
        """,
        (crawl_run_id,),
    ).fetchall()


def latest_crawl_run_for_project(connection, project_id: int):
    return connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()


def serialize_audit_summary(crawl_run, finding_rows) -> AuditSummary:
    return AuditSummary(**summarize_audit(crawl_run, finding_rows))


def serialize_page_content_analysis(row) -> PageContentAnalysis:
    data = row_to_dict(row)
    data["evidence"] = load_json(data.pop("evidence_json"), [])
    return PageContentAnalysis(**data)


def serialize_page_answer_analysis(row) -> PageAnswerAnalysis:
    data = row_to_dict(row)
    data["direct_answer_present"] = bool(data["direct_answer_present"])
    data["question_headings"] = load_json(data.pop("question_headings_json"), [])
    data["evidence"] = load_json(data.pop("evidence_json"), [])
    data["recommendations"] = load_json(data.pop("recommendations_json"), [])
    return PageAnswerAnalysis(**data)


def serialize_page_faq_analysis(row) -> PageFaqAnalysis:
    data = row_to_dict(row)
    data["faq_schema_present"] = bool(data["faq_schema_present"])
    data["expected_questions"] = load_json(data.pop("expected_questions_json"), [])
    data["covered_questions"] = load_json(data.pop("covered_questions_json"), [])
    data["missing_questions"] = load_json(data.pop("missing_questions_json"), [])
    data["evidence"] = load_json(data.pop("evidence_json"), [])
    data["recommendations"] = load_json(data.pop("recommendations_json"), [])
    return PageFaqAnalysis(**data)


def serialize_page_entity_analysis(row) -> PageEntityAnalysis:
    data = row_to_dict(row)
    data["matched_services"] = load_json(data.pop("matched_services_json"), [])
    data["matched_locations"] = load_json(data.pop("matched_locations_json"), [])
    data["schema_types"] = load_json(data.pop("schema_types_json"), [])
    data["topic_terms"] = load_json(data.pop("topic_terms_json"), [])
    data["missing_entities"] = load_json(data.pop("missing_entities_json"), [])
    data["evidence"] = load_json(data.pop("evidence_json"), [])
    data["recommendations"] = load_json(data.pop("recommendations_json"), [])
    return PageEntityAnalysis(**data)


def serialize_page_evidence_analysis(row) -> PageEvidenceAnalysis:
    data = row_to_dict(row)
    data["stat_mentions"] = load_json(data.pop("stat_mentions_json"), [])
    data["citation_phrases"] = load_json(data.pop("citation_phrases_json"), [])
    data["proof_phrases"] = load_json(data.pop("proof_phrases_json"), [])
    data["schema_signals"] = load_json(data.pop("schema_signals_json"), [])
    data["evidence"] = load_json(data.pop("evidence_json"), [])
    data["recommendations"] = load_json(data.pop("recommendations_json"), [])
    return PageEvidenceAnalysis(**data)


def serialize_ai_crawler_access(row) -> AiCrawlerAccess:
    data = row_to_dict(row)
    data["robots_txt_found"] = bool(data["robots_txt_found"])
    data["oai_searchbot_allowed"] = bool(data["oai_searchbot_allowed"])
    data["gptbot_allowed"] = bool(data["gptbot_allowed"])
    data["chatgpt_user_allowed"] = bool(data["chatgpt_user_allowed"])
    data["claudebot_allowed"] = bool(data["claudebot_allowed"])
    data["perplexitybot_allowed"] = bool(data["perplexitybot_allowed"])
    data["evidence"] = load_json(data.pop("evidence_json"), [])
    data["recommendations"] = load_json(data.pop("recommendations_json"), [])
    return AiCrawlerAccess(**data)


def serialize_search_bot_access(row) -> SearchBotAccess:
    data = row_to_dict(row)
    data["robots_txt_found"] = bool(data["robots_txt_found"])
    data["googlebot_allowed"] = bool(data["googlebot_allowed"])
    data["google_extended_allowed"] = bool(data["google_extended_allowed"])
    data["bingbot_allowed"] = bool(data["bingbot_allowed"])
    data["evidence"] = load_json(data.pop("evidence_json"), [])
    data["recommendations"] = load_json(data.pop("recommendations_json"), [])
    return SearchBotAccess(**data)


def load_page_content_analysis_rows(connection, crawl_run_id: int):
    return connection.execute(
        """
        SELECT *
        FROM page_content_analysis
        WHERE crawl_run_id = ?
        ORDER BY confidence DESC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()


def load_page_answer_analysis_rows(connection, crawl_run_id: int):
    return connection.execute(
        """
        SELECT *
        FROM page_answer_analysis
        WHERE crawl_run_id = ?
        ORDER BY answer_score ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()


def load_page_faq_analysis_rows(connection, crawl_run_id: int):
    return connection.execute(
        """
        SELECT *
        FROM page_faq_analysis
        WHERE crawl_run_id = ?
        ORDER BY faq_score ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()


def load_page_entity_analysis_rows(connection, crawl_run_id: int):
    return connection.execute(
        """
        SELECT *
        FROM page_entity_analysis
        WHERE crawl_run_id = ?
        ORDER BY entity_score ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()


def load_page_evidence_analysis_rows(connection, crawl_run_id: int):
    return connection.execute(
        """
        SELECT *
        FROM page_evidence_analysis
        WHERE crawl_run_id = ?
        ORDER BY evidence_score ASC, id ASC
        """,
        (crawl_run_id,),
    ).fetchall()


def load_ai_crawler_access_row(connection, crawl_run_id: int):
    return connection.execute(
        "SELECT * FROM ai_crawler_access WHERE crawl_run_id = ? ORDER BY id DESC LIMIT 1",
        (crawl_run_id,),
    ).fetchone()


def load_search_bot_access_row(connection, crawl_run_id: int):
    return connection.execute(
        "SELECT * FROM search_bot_access WHERE crawl_run_id = ? ORDER BY id DESC LIMIT 1",
        (crawl_run_id,),
    ).fetchone()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.get("/projects", response_model=list[Project])
def list_projects() -> list[Project]:
    with connect(settings.database_path) as connection:
        rows = connection.execute("SELECT * FROM projects ORDER BY updated_at DESC, id DESC").fetchall()
    return [serialize_project(row) for row in rows]


@app.post("/projects", response_model=Project, status_code=201)
def create_project(payload: ProjectCreate) -> Project:
    with connect(settings.database_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO projects (
              name,
              domain,
              business_description,
              target_locations,
              services,
              competitors,
              verified_facts,
              author_name,
              author_bio,
              target_audiences
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.name,
                payload.domain,
                payload.business_description,
                join_lines(payload.target_locations),
                join_lines(payload.services),
                join_lines(payload.competitors),
                payload.verified_facts,
                payload.author_name,
                payload.author_bio,
                join_lines(payload.target_audiences),
            ),
        )
        connection.commit()
        row = connection.execute("SELECT * FROM projects WHERE id = ?", (cursor.lastrowid,)).fetchone()

    if row is None:
        raise HTTPException(status_code=500, detail="Project was not saved")
    return serialize_project(row)


@app.patch("/projects/{project_id}", response_model=Project)
def update_project(project_id: int, payload: ProjectCreate) -> Project:
    with connect(settings.database_path) as connection:
        existing = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Project not found")
        connection.execute(
            """
            UPDATE projects
            SET name = ?, domain = ?, business_description = ?, target_locations = ?,
                services = ?, competitors = ?, verified_facts = ?, author_name = ?, author_bio = ?,
                target_audiences = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                payload.name,
                payload.domain,
                payload.business_description,
                join_lines(payload.target_locations),
                join_lines(payload.services),
                join_lines(payload.competitors),
                payload.verified_facts,
                payload.author_name,
                payload.author_bio,
                join_lines(payload.target_audiences),
                project_id,
            ),
        )
        connection.commit()
        row = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return serialize_project(row)


@app.post("/projects/{project_id}/crawl-runs", response_model=CrawlRun, status_code=201)
def create_crawl_run(project_id: int, payload: CrawlRunCreate) -> CrawlRun:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")

        crawl_run_id = run_crawl(
            connection,
            project_id=project_id,
            start_url=project["domain"],
            max_pages=payload.max_pages,
            max_depth=payload.max_depth,
        )
        search_bot_access = analyze_search_bot_access(connection, crawl_run_id)
        save_search_bot_access(connection, crawl_run_id, search_bot_access)
        findings = analyze_audit_findings(connection, crawl_run_id)
        findings.extend(build_search_bot_findings(search_bot_access))
        save_audit_findings(connection, crawl_run_id, findings)
        try:
            content_analyses = analyze_page_content(connection, crawl_run_id, settings)
            save_page_content_analysis(connection, crawl_run_id, content_analyses)
            answer_analyses = analyze_answer_readiness(connection, crawl_run_id, settings)
            save_answer_readiness(connection, crawl_run_id, answer_analyses)
            faq_analyses = analyze_faq_coverage(connection, crawl_run_id, settings)
            save_faq_coverage(connection, crawl_run_id, faq_analyses)
            entity_analyses = analyze_entity_clarity(connection, crawl_run_id, settings)
            save_entity_clarity(connection, crawl_run_id, entity_analyses)
        except ArticleGenerationError as exc:
            raise HTTPException(status_code=502, detail=f"Page analysis failed: {exc}")
        finally:
            clear_cache_for_run(crawl_run_id)
        evidence_analyses = analyze_evidence(connection, crawl_run_id)
        save_evidence_analysis(connection, crawl_run_id, evidence_analyses)
        ai_crawler_access = analyze_ai_crawler_access(connection, crawl_run_id)
        save_ai_crawler_access(connection, crawl_run_id, ai_crawler_access)
        sync_opportunity_tasks_for_run(connection, project_id, crawl_run_id)
        connection.commit()
        row = connection.execute("SELECT * FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()

    if row is None:
        raise HTTPException(status_code=500, detail="Crawl run was not saved")
    return serialize_crawl_run(row)


@app.get("/projects/{project_id}/crawl-runs", response_model=list[CrawlRun])
def list_project_crawl_runs(project_id: int) -> list[CrawlRun]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        rows = connection.execute(
            "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC",
            (project_id,),
        ).fetchall()
    return [serialize_crawl_run(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}", response_model=CrawlRun)
def get_crawl_run(crawl_run_id: int) -> CrawlRun:
    with connect(settings.database_path) as connection:
        row = connection.execute("SELECT * FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Crawl run not found")
    return serialize_crawl_run(row)


@app.get("/crawl-runs/{crawl_run_id}/pages", response_model=list[CrawlPage])
def list_crawl_pages(crawl_run_id: int) -> list[CrawlPage]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = connection.execute(
            """
            SELECT * FROM crawl_pages
            WHERE crawl_run_id = ?
            ORDER BY depth ASC, id ASC
            """,
            (crawl_run_id,),
        ).fetchall()
    return [serialize_crawl_page(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}/content-analysis", response_model=list[PageContentAnalysis])
def list_crawl_content_analysis(crawl_run_id: int) -> list[PageContentAnalysis]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = load_page_content_analysis_rows(connection, crawl_run_id)
    return [serialize_page_content_analysis(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}/answer-analysis", response_model=list[PageAnswerAnalysis])
def list_crawl_answer_analysis(crawl_run_id: int) -> list[PageAnswerAnalysis]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = load_page_answer_analysis_rows(connection, crawl_run_id)
    return [serialize_page_answer_analysis(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}/faq-analysis", response_model=list[PageFaqAnalysis])
def list_crawl_faq_analysis(crawl_run_id: int) -> list[PageFaqAnalysis]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = load_page_faq_analysis_rows(connection, crawl_run_id)
    return [serialize_page_faq_analysis(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}/entity-analysis", response_model=list[PageEntityAnalysis])
def list_crawl_entity_analysis(crawl_run_id: int) -> list[PageEntityAnalysis]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = load_page_entity_analysis_rows(connection, crawl_run_id)
    return [serialize_page_entity_analysis(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}/evidence-analysis", response_model=list[PageEvidenceAnalysis])
def list_crawl_evidence_analysis(crawl_run_id: int) -> list[PageEvidenceAnalysis]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = load_page_evidence_analysis_rows(connection, crawl_run_id)
    return [serialize_page_evidence_analysis(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}/ai-crawler-access", response_model=AiCrawlerAccess | None)
def get_crawl_ai_crawler_access(crawl_run_id: int) -> AiCrawlerAccess | None:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        row = load_ai_crawler_access_row(connection, crawl_run_id)
    return serialize_ai_crawler_access(row) if row else None


@app.get("/crawl-runs/{crawl_run_id}/topic-research", response_model=TopicResearch | None)
def get_crawl_topic_research(crawl_run_id: int) -> TopicResearch | None:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        result = analyze_topic_research_for_run(connection, crawl_run_id)
    return TopicResearch(**result) if result else None


@app.get("/crawl-runs/{crawl_run_id}/opportunities", response_model=list[Opportunity])
def list_crawl_opportunities(crawl_run_id: int) -> list[Opportunity]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        opportunities = analyze_opportunities_for_run(connection, crawl_run_id)
    return [Opportunity(**opportunity) for opportunity in opportunities]


@app.get("/crawl-runs/{crawl_run_id}/execution-plan", response_model=ExecutionPlan | None)
def get_crawl_execution_plan(crawl_run_id: int) -> ExecutionPlan | None:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        plan = analyze_execution_plan_for_run(connection, crawl_run_id)
    return ExecutionPlan(**plan) if plan else None


@app.get("/crawl-runs/{crawl_run_id}/search-bot-access", response_model=SearchBotAccess | None)
def get_crawl_search_bot_access(crawl_run_id: int) -> SearchBotAccess | None:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        row = load_search_bot_access_row(connection, crawl_run_id)
    return serialize_search_bot_access(row) if row else None


@app.get("/crawl-runs/{crawl_run_id}/audit-findings", response_model=list[AuditFinding])
def list_crawl_audit_findings(crawl_run_id: int) -> list[AuditFinding]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = load_audit_finding_rows(connection, crawl_run_id)
    return [serialize_audit_finding(row) for row in rows]


@app.get("/crawl-runs/{crawl_run_id}/audit-summary", response_model=AuditSummary)
def get_crawl_audit_summary(crawl_run_id: int) -> AuditSummary:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute(
            "SELECT * FROM crawl_runs WHERE id = ?",
            (crawl_run_id,),
        ).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        rows = load_audit_finding_rows(connection, crawl_run_id)
    return serialize_audit_summary(crawl_run, rows)


@app.get("/projects/{project_id}/audit-findings", response_model=list[AuditFinding])
def list_project_audit_findings(project_id: int) -> list[AuditFinding]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return []
        rows = load_audit_finding_rows(connection, latest_run["id"])
    return [serialize_audit_finding(row) for row in rows]


@app.get("/projects/{project_id}/audit-summary", response_model=AuditSummary | None)
def get_project_audit_summary(project_id: int) -> AuditSummary | None:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return None
        rows = load_audit_finding_rows(connection, latest_run["id"])
    return serialize_audit_summary(latest_run, rows)


@app.get("/projects/{project_id}/content-analysis", response_model=list[PageContentAnalysis])
def list_project_content_analysis(project_id: int) -> list[PageContentAnalysis]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return []
        rows = load_page_content_analysis_rows(connection, latest_run["id"])
    return [serialize_page_content_analysis(row) for row in rows]


@app.get("/projects/{project_id}/answer-analysis", response_model=list[PageAnswerAnalysis])
def list_project_answer_analysis(project_id: int) -> list[PageAnswerAnalysis]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return []
        rows = load_page_answer_analysis_rows(connection, latest_run["id"])
    return [serialize_page_answer_analysis(row) for row in rows]


@app.get("/projects/{project_id}/faq-analysis", response_model=list[PageFaqAnalysis])
def list_project_faq_analysis(project_id: int) -> list[PageFaqAnalysis]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return []
        rows = load_page_faq_analysis_rows(connection, latest_run["id"])
    return [serialize_page_faq_analysis(row) for row in rows]


@app.get("/projects/{project_id}/entity-analysis", response_model=list[PageEntityAnalysis])
def list_project_entity_analysis(project_id: int) -> list[PageEntityAnalysis]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return []
        rows = load_page_entity_analysis_rows(connection, latest_run["id"])
    return [serialize_page_entity_analysis(row) for row in rows]


@app.get("/projects/{project_id}/evidence-analysis", response_model=list[PageEvidenceAnalysis])
def list_project_evidence_analysis(project_id: int) -> list[PageEvidenceAnalysis]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return []
        rows = load_page_evidence_analysis_rows(connection, latest_run["id"])
    return [serialize_page_evidence_analysis(row) for row in rows]


@app.get("/projects/{project_id}/ai-crawler-access", response_model=AiCrawlerAccess | None)
def get_project_ai_crawler_access(project_id: int) -> AiCrawlerAccess | None:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return None
        row = load_ai_crawler_access_row(connection, latest_run["id"])
    return serialize_ai_crawler_access(row) if row else None


@app.get("/projects/{project_id}/search-bot-access", response_model=SearchBotAccess | None)
def get_project_search_bot_access(project_id: int) -> SearchBotAccess | None:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        latest_run = latest_crawl_run_for_project(connection, project_id)
        if latest_run is None:
            return None
        row = load_search_bot_access_row(connection, latest_run["id"])
    return serialize_search_bot_access(row) if row else None


@app.get("/projects/{project_id}/topic-research", response_model=TopicResearch | None)
def get_project_topic_research(project_id: int) -> TopicResearch | None:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        result = analyze_topic_research(connection, project_id)
    return TopicResearch(**result) if result else None


@app.get("/crawl-runs/{crawl_run_id}/detected-facts", response_model=list[DetectedFact])
def list_crawl_detected_facts(crawl_run_id: int) -> list[DetectedFact]:
    with connect(settings.database_path) as connection:
        crawl_run = connection.execute("SELECT id FROM crawl_runs WHERE id = ?", (crawl_run_id,)).fetchone()
        if crawl_run is None:
            raise HTTPException(status_code=404, detail="Crawl run not found")
        facts = analyze_detected_facts_for_run(connection, crawl_run_id)
    return [DetectedFact(**fact) for fact in facts]


@app.get("/projects/{project_id}/detected-facts", response_model=list[DetectedFact])
def list_project_detected_facts(project_id: int) -> list[DetectedFact]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        facts = analyze_detected_facts_for_project(connection, project_id)
    return [DetectedFact(**fact) for fact in facts]


@app.get("/projects/{project_id}/opportunities", response_model=list[Opportunity])
def list_project_opportunities(project_id: int) -> list[Opportunity]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        opportunities = analyze_opportunities_for_project(connection, project_id)
    return [Opportunity(**opportunity) for opportunity in opportunities]


@app.get("/projects/{project_id}/execution-plan", response_model=ExecutionPlan | None)
def get_project_execution_plan(project_id: int) -> ExecutionPlan | None:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        plan = analyze_execution_plan_for_project(connection, project_id)
    return ExecutionPlan(**plan) if plan else None


@app.get("/projects/{project_id}/tasks", response_model=list[OpportunityTask])
def list_project_tasks(project_id: int) -> list[OpportunityTask]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        rows = list_tasks_for_project(connection, project_id)
    return [OpportunityTask(**row_to_dict(row)) for row in rows]


@app.patch("/tasks/{task_id}/status", response_model=OpportunityTask)
def patch_task_status(task_id: int, payload: TaskStatusUpdate) -> OpportunityTask:
    with connect(settings.database_path) as connection:
        existing = connection.execute("SELECT id FROM opportunity_tasks WHERE id = ?", (task_id,)).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Task not found")
        try:
            row = update_task_status(connection, task_id, payload.status)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        connection.commit()
    return OpportunityTask(**row_to_dict(row))


@app.get("/tasks/{task_id}/brief", response_model=ContentBrief)
def get_task_brief(task_id: int) -> ContentBrief:
    with connect(settings.database_path) as connection:
        brief = generate_brief(connection, task_id)
    if brief is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return ContentBrief(**brief)


@app.get("/projects/{project_id}/graph", response_model=ProjectGraph | None)
def get_project_graph(project_id: int) -> ProjectGraph | None:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        graph = build_project_graph(connection, project_id)
    return ProjectGraph(**graph) if graph else None


@app.get("/projects/{project_id}/graph.json")
def get_project_graph_export(project_id: int) -> Response:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        graph = build_project_graph(connection, project_id)
    if graph is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return Response(
        content=ProjectGraph(**graph).model_dump_json(indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="project-{project_id}-graph.json"'},
    )


@app.get("/projects/{project_id}/report", response_model=ProjectReport)
def get_project_report(project_id: int) -> ProjectReport:
    with connect(settings.database_path) as connection:
        report = build_project_report(connection, project_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectReport(**report)


@app.get("/projects/{project_id}/report.md")
def get_project_report_markdown(project_id: int) -> Response:
    with connect(settings.database_path) as connection:
        report = build_project_report(connection, project_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Project not found")
    markdown = render_report_markdown(report)
    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="project-{project_id}-report.md"'},
    )


@app.get("/projects/{project_id}/report.html")
def get_project_report_html(project_id: int) -> Response:
    with connect(settings.database_path) as connection:
        report = build_project_report(connection, project_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return Response(content=render_report_html(report), media_type="text/html")


@app.get("/projects/{project_id}/llms-txt", response_model=LlmsTxtResult)
def get_project_llms_txt(project_id: int) -> LlmsTxtResult:
    with connect(settings.database_path) as connection:
        result = build_llms_txt(connection, project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return LlmsTxtResult(**result)


@app.get("/projects/{project_id}/llms.txt")
def get_project_llms_txt_file(project_id: int) -> Response:
    with connect(settings.database_path) as connection:
        result = build_llms_txt(connection, project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return Response(
        content=render_llms_txt(result),
        media_type="text/plain",
        headers={"Content-Disposition": 'attachment; filename="llms.txt"'},
    )


@app.get("/projects/{project_id}/gsc/auth-url", response_model=GscAuthUrl)
def get_gsc_auth_url(project_id: int) -> GscAuthUrl:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
    try:
        auth_url = build_auth_url(project_id, settings)
    except GscError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return GscAuthUrl(auth_url=auth_url)


@app.get("/gsc/callback")
def get_gsc_callback(code: str, state: str) -> RedirectResponse:
    project_id = int(state)
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        try:
            tokens = exchange_code_for_tokens(code, settings)
            site_url = project["domain"] if project["domain"].endswith("/") else f"{project['domain']}/"
            save_connection(connection, project_id, site_url, tokens)
        except GscError as exc:
            return RedirectResponse(url=f"{settings.frontend_base_url}/?gsc_error={exc}")
    return RedirectResponse(url=f"{settings.frontend_base_url}/?gsc_connected={project_id}")


@app.get("/projects/{project_id}/gsc/status", response_model=GscStatus)
def get_gsc_status(project_id: int) -> GscStatus:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        row = get_connection(connection, project_id)
    return GscStatus(connected=row is not None, site_url=row["site_url"] if row else None)


@app.delete("/projects/{project_id}/gsc/connection", status_code=204)
def delete_gsc_connection(project_id: int) -> None:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        gsc_disconnect(connection, project_id)


@app.post("/projects/{project_id}/gsc/sync", response_model=list[GscStrikingDistanceKeyword])
def post_gsc_sync(project_id: int) -> list[GscStrikingDistanceKeyword]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        try:
            keywords = sync_striking_distance_keywords(connection, project_id, settings)
        except GscError as exc:
            raise HTTPException(status_code=502, detail=str(exc))
    return [GscStrikingDistanceKeyword(**keyword) for keyword in keywords]


@app.get("/projects/{project_id}/gsc/striking-distance", response_model=list[GscStrikingDistanceKeyword])
def list_gsc_striking_distance(project_id: int) -> list[GscStrikingDistanceKeyword]:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        keywords = list_striking_distance_keywords(connection, project_id)
    return [GscStrikingDistanceKeyword(**keyword) for keyword in keywords]


@app.post("/projects/{project_id}/title-suggestions", response_model=TitleSuggestionResponse)
def post_title_suggestions(project_id: int, payload: TitleSuggestionRequest) -> TitleSuggestionResponse:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        try:
            titles = generate_title_suggestions(payload.topic, project, settings)
        except ArticleGenerationError as exc:
            raise HTTPException(status_code=502, detail=str(exc))
    return TitleSuggestionResponse(topic=payload.topic, titles=titles)


@app.post("/projects/{project_id}/funnel-topic-ideas", response_model=FunnelTopicIdeasResponse)
def post_funnel_topic_ideas(project_id: int) -> FunnelTopicIdeasResponse:
    with connect(settings.database_path) as connection:
        project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        try:
            ideas = generate_funnel_topic_ideas(project, settings)
        except ArticleGenerationError as exc:
            raise HTTPException(status_code=502, detail=str(exc))
    return FunnelTopicIdeasResponse(ideas=ideas)


@app.get("/tasks/{task_id}/brief.md")
def get_task_brief_markdown(task_id: int) -> Response:
    with connect(settings.database_path) as connection:
        brief = generate_brief(connection, task_id)
    if brief is None:
        raise HTTPException(status_code=404, detail="Task not found")
    markdown = render_brief_markdown(brief)
    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="brief-task-{task_id}.md"'},
    )


@app.post("/tasks/{task_id}/generate-article", response_model=GeneratedArticle, status_code=201)
def post_generate_article(task_id: int) -> GeneratedArticle:
    with connect(settings.database_path) as connection:
        task = connection.execute("SELECT id FROM opportunity_tasks WHERE id = ?", (task_id,)).fetchone()
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        try:
            article = generate_and_save_article(connection, task_id, settings)
        except ArticleGenerationError as exc:
            raise HTTPException(status_code=502, detail=str(exc))
    if article is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return GeneratedArticle(**article)


@app.get("/tasks/{task_id}/article", response_model=GeneratedArticle | None)
def get_task_article(task_id: int) -> GeneratedArticle | None:
    with connect(settings.database_path) as connection:
        task = connection.execute("SELECT id FROM opportunity_tasks WHERE id = ?", (task_id,)).fetchone()
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        article = get_generated_article(connection, task_id)
    return GeneratedArticle(**article) if article else None


@app.get("/tasks/{task_id}/article.md")
def get_task_article_markdown(task_id: int) -> Response:
    with connect(settings.database_path) as connection:
        article = get_generated_article(connection, task_id)
    if article is None:
        raise HTTPException(status_code=404, detail="No generated article for this task")
    content = article["article_markdown"]
    if article["schema_markup"]:
        content += f"\n\n<!-- Schema markup - paste into the page <head> -->\n\n{article['schema_markup']}\n"
    return Response(
        content=content,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="article-task-{task_id}.md"'},
    )


@app.patch("/articles/{article_id}/status", response_model=GeneratedArticle)
def patch_article_status(article_id: int, payload: ArticleStatusUpdate) -> GeneratedArticle:
    with connect(settings.database_path) as connection:
        existing = connection.execute("SELECT id FROM generated_articles WHERE id = ?", (article_id,)).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Article not found")
        try:
            row = update_article_status(connection, article_id, payload.status)
        except ArticleGenerationError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    return GeneratedArticle(**dict(row))
