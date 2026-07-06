from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    business_description: str = ""
    target_locations: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    competitors: list[str] = Field(default_factory=list)
    # Audience/vertical names (e.g. "salons", "dental clinics") the business
    # tailors its services to, so topic_research can detect the "service x
    # audience" page gap (SEO-131) distinct from plain service/location gaps.
    target_audiences: list[str] = Field(default_factory=list)
    # Real, verifiable facts (pricing, years in business, certifications) fed
    # into article generation as ground truth instead of letting the model
    # invent specifics. Author fields are appended as a fixed byline, not
    # generated, for a genuine E-E-A-T authorship signal.
    verified_facts: str = ""
    author_name: str = ""
    author_bio: str = ""

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        candidate = value if "://" in value else f"https://{value}"
        hostname = urlparse(candidate).hostname or ""
        if "." not in hostname:
            raise ValueError("domain must be a valid URL or hostname, e.g. https://example.com")
        return value


class Project(ProjectCreate):
    id: int
    created_at: str
    updated_at: str


class CrawlRunCreate(BaseModel):
    max_pages: int = Field(default=25, ge=1, le=500)
    max_depth: int = Field(default=2, ge=0, le=10)


class CrawlRun(BaseModel):
    id: int
    project_id: int
    status: str
    max_pages: int
    max_depth: int
    pages_discovered: int
    pages_fetched: int
    pages_skipped: int
    pages_errored: int
    started_at: str
    finished_at: str | None


class CrawlPage(BaseModel):
    id: int
    crawl_run_id: int
    requested_url: str
    final_url: str
    status_code: int | None
    content_type: str
    fetch_duration_ms: int
    depth: int
    title: str
    meta_description: str
    canonical_url: str
    meta_robots: str
    x_robots_tag: str
    headings: list[dict[str, str]]
    internal_links: list[str]
    external_links: list[str]
    image_alt_text: list[str]
    image_count: int
    images_missing_alt_count: int
    json_ld: list[dict]
    open_graph: dict[str, str]
    extracted_text: str
    word_count: int
    js_mount_point: str
    script_tag_count: int
    error: str
    skip_reason: str
    created_at: str


class AuditFinding(BaseModel):
    id: int
    crawl_run_id: int
    crawl_page_id: int | None
    category: str
    finding_type: str
    severity: str
    url: str
    title: str
    evidence: str
    recommendation: str
    created_at: str


class AuditScoreEvidence(BaseModel):
    category: str
    severity: str
    title: str
    url: str
    evidence: str
    penalty: int


class AuditCategoryScore(BaseModel):
    category: str
    score: int
    grade: str
    finding_count: int
    penalty: int
    severity_counts: dict[str, int]
    top_evidence: list[AuditScoreEvidence]


class AuditSummary(BaseModel):
    crawl_run_id: int
    project_id: int
    overall_score: int
    grade: str
    finding_count: int
    penalty: int
    pages_discovered: int
    pages_fetched: int
    pages_skipped: int
    pages_errored: int
    severity_counts: dict[str, int]
    category_scores: list[AuditCategoryScore]
    top_evidence: list[AuditScoreEvidence]


class PageContentAnalysis(BaseModel):
    id: int
    crawl_run_id: int
    crawl_page_id: int
    url: str
    page_purpose: str
    search_intent: str
    confidence: float
    primary_topic: str
    evidence: list[str]
    created_at: str


class PageAnswerAnalysis(BaseModel):
    id: int
    crawl_run_id: int
    crawl_page_id: int
    url: str
    answer_score: int
    answer_grade: str
    direct_answer_present: bool
    answer_location: str
    candidate_answer: str
    question_headings: list[str]
    evidence: list[str]
    recommendations: list[str]
    created_at: str


class PageFaqAnalysis(BaseModel):
    id: int
    crawl_run_id: int
    crawl_page_id: int
    url: str
    faq_score: int
    faq_grade: str
    faq_schema_present: bool
    question_count: int
    expected_questions: list[str]
    covered_questions: list[str]
    missing_questions: list[str]
    evidence: list[str]
    recommendations: list[str]
    created_at: str


class PageEntityAnalysis(BaseModel):
    id: int
    crawl_run_id: int
    crawl_page_id: int
    url: str
    entity_score: int
    entity_grade: str
    primary_entity: str
    matched_services: list[str]
    matched_locations: list[str]
    schema_types: list[str]
    topic_terms: list[str]
    missing_entities: list[str]
    evidence: list[str]
    recommendations: list[str]
    created_at: str


class PageEvidenceAnalysis(BaseModel):
    id: int
    crawl_run_id: int
    crawl_page_id: int
    url: str
    evidence_score: int
    evidence_grade: str
    stat_mentions: list[str]
    citation_phrases: list[str]
    proof_phrases: list[str]
    schema_signals: list[str]
    external_link_count: int
    evidence: list[str]
    recommendations: list[str]
    created_at: str


class AiCrawlerAccess(BaseModel):
    id: int
    crawl_run_id: int
    domain: str
    robots_txt_found: bool
    oai_searchbot_allowed: bool
    gptbot_allowed: bool
    chatgpt_user_allowed: bool
    claudebot_allowed: bool
    perplexitybot_allowed: bool
    evidence: list[str]
    recommendations: list[str]
    created_at: str


class SearchBotAccess(BaseModel):
    id: int
    crawl_run_id: int
    domain: str
    robots_txt_found: bool
    googlebot_allowed: bool
    google_extended_allowed: bool
    bingbot_allowed: bool
    evidence: list[str]
    recommendations: list[str]
    created_at: str


class ZeroCoverageTopic(BaseModel):
    topic: str
    topic_type: str
    reason: str


class TopicGap(BaseModel):
    topic: str
    missing_page_count: int
    total_pages: int


class QuestionGap(BaseModel):
    question: str
    missing_page_count: int
    total_pages: int


class TopicResearch(BaseModel):
    project_id: int
    crawl_run_id: int
    zero_coverage_topics: list[ZeroCoverageTopic]
    missing_entities: list[TopicGap]
    missing_questions: list[QuestionGap]
    audience_landing_page_gaps: list[ZeroCoverageTopic]
    evidence: list[str]
    recommendations: list[str]


class Opportunity(BaseModel):
    task_type: str
    category: str
    title: str
    impact: str
    effort: str
    evidence: str
    target_url: str
    source_finding_type: str


class ScheduledOpportunity(Opportunity):
    start_day: int


class ExecutionWeek(BaseModel):
    week: int
    start_day: int
    end_day: int
    opportunities: list[ScheduledOpportunity]


class ExecutionPlan(BaseModel):
    project_id: int
    crawl_run_id: int
    weeks: list[ExecutionWeek]
    unscheduled: list[Opportunity]
    evidence: list[str]
    recommendations: list[str]


class OpportunityTask(BaseModel):
    id: int
    project_id: int
    crawl_run_id: int
    task_type: str
    category: str
    title: str
    impact: str
    effort: str
    evidence: str
    target_url: str
    source_finding_type: str
    status: str
    created_at: str
    updated_at: str


class TaskStatusUpdate(BaseModel):
    status: str


class TaskStatusCounts(BaseModel):
    backlog: int
    in_progress: int
    done: int


class ExecutionWeekSummary(BaseModel):
    week: int
    start_day: int
    end_day: int
    task_count: int


class ProjectReport(BaseModel):
    project_id: int
    project_name: str
    domain: str
    crawl_run_id: int | None
    has_crawl_data: bool
    audit_summary: AuditSummary | None
    topic_research: TopicResearch | None
    top_opportunities: list[Opportunity]
    task_status_counts: TaskStatusCounts
    execution_plan_weeks: list[ExecutionWeekSummary]


class DetectedFact(BaseModel):
    type: str
    text: str
    url: str


class GraphNode(BaseModel):
    id: str
    type: str
    label: str
    url: str | None = None
    status: str | None = None
    impact: str | None = None


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str


class ProjectGraph(BaseModel):
    project_id: int
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class InternalLinkSuggestion(BaseModel):
    url: str
    reason: str


class ContentBrief(BaseModel):
    task_id: int
    project_id: int
    mode: str
    target_url: str
    topic: str
    page_purpose: str
    search_intent: str
    outline: list[str]
    questions_to_answer: list[str]
    entities_to_include: list[str]
    answer_block_suggestions: list[str]
    schema_recommendations: list[str]
    internal_link_suggestions: list[InternalLinkSuggestion]
    evidence: list[str]
    source_task_type: str
    source_category: str
    source_title: str
    source_impact: str
    source_effort: str


class GeneratedArticle(BaseModel):
    id: int
    task_id: int
    project_id: int
    topic: str
    article_markdown: str
    model: str
    meta_title: str
    meta_description: str
    schema_markup: str
    status: str
    created_at: str


class ArticleStatusUpdate(BaseModel):
    status: str


class TitleSuggestionRequest(BaseModel):
    topic: str


class TitleSuggestionResponse(BaseModel):
    topic: str
    titles: list[str]


class LlmsTxtPage(BaseModel):
    url: str
    title: str
    description: str
    citation_score: int


class LlmsTxtResult(BaseModel):
    project_id: int
    project_name: str
    domain: str
    crawl_run_id: int | None
    pages: list[LlmsTxtPage]


class FunnelTopicIdea(BaseModel):
    stage: str
    topic: str


class FunnelTopicIdeasResponse(BaseModel):
    ideas: list[FunnelTopicIdea]


class GscStatus(BaseModel):
    connected: bool
    site_url: str | None = None


class GscAuthUrl(BaseModel):
    auth_url: str


class GscStrikingDistanceKeyword(BaseModel):
    id: int
    project_id: int
    query: str
    page: str
    impressions: int
    clicks: int
    position: float
    ctr: float
    fetched_at: str
