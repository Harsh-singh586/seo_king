import React, { FormEvent, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  BarChart3,
  FileText,
  GitBranch,
  Globe2,
  ListChecks,
  Network,
  Search,
  Settings
} from "lucide-react";
import "./styles.css";

type Project = {
  id: number;
  name: string;
  domain: string;
  business_description: string;
  target_locations: string[];
  services: string[];
  competitors: string[];
  target_audiences: string[];
  verified_facts: string;
  author_name: string;
  author_bio: string;
  created_at: string;
  updated_at: string;
};

type ProjectForm = {
  name: string;
  domain: string;
  business_description: string;
  target_locations: string;
  services: string;
  competitors: string;
  target_audiences: string;
  verified_facts: string;
  author_name: string;
  author_bio: string;
};

type CrawlRun = {
  id: number;
  project_id: number;
  status: string;
  max_pages: number;
  max_depth: number;
  pages_discovered: number;
  pages_fetched: number;
  pages_skipped: number;
  pages_errored: number;
  started_at: string;
  finished_at: string | null;
};

type CrawlPage = {
  id: number;
  crawl_run_id: number;
  requested_url: string;
  final_url: string;
  status_code: number | null;
  content_type: string;
  fetch_duration_ms: number;
  depth: number;
  title: string;
  meta_description: string;
  canonical_url: string;
  meta_robots: string;
  x_robots_tag: string;
  headings: Array<{ level: string; text: string }>;
  internal_links: string[];
  external_links: string[];
  image_alt_text: string[];
  json_ld: Record<string, unknown>[];
  open_graph: Record<string, string>;
  extracted_text: string;
  word_count: number;
  error: string;
  skip_reason: string;
  created_at: string;
};

type AuditFinding = {
  id: number;
  crawl_run_id: number;
  crawl_page_id: number | null;
  category: string;
  finding_type: string;
  severity: "critical" | "high" | "medium" | "low" | string;
  url: string;
  title: string;
  evidence: string;
  recommendation: string;
  created_at: string;
};

type AuditScoreEvidence = {
  category: string;
  severity: string;
  title: string;
  url: string;
  evidence: string;
  penalty: number;
};

type AuditCategoryScore = {
  category: string;
  score: number;
  grade: string;
  finding_count: number;
  penalty: number;
  severity_counts: Record<string, number>;
  top_evidence: AuditScoreEvidence[];
};

type AuditSummary = {
  crawl_run_id: number;
  project_id: number;
  overall_score: number;
  grade: string;
  finding_count: number;
  penalty: number;
  pages_discovered: number;
  pages_fetched: number;
  pages_skipped: number;
  pages_errored: number;
  severity_counts: Record<string, number>;
  category_scores: AuditCategoryScore[];
  top_evidence: AuditScoreEvidence[];
};

type PageContentAnalysis = {
  id: number;
  crawl_run_id: number;
  crawl_page_id: number;
  url: string;
  page_purpose: string;
  search_intent: string;
  confidence: number;
  primary_topic: string;
  evidence: string[];
  created_at: string;
};

type PageAnswerAnalysis = {
  id: number;
  crawl_run_id: number;
  crawl_page_id: number;
  url: string;
  answer_score: number;
  answer_grade: string;
  direct_answer_present: boolean;
  answer_location: string;
  candidate_answer: string;
  question_headings: string[];
  evidence: string[];
  recommendations: string[];
  created_at: string;
};

type PageFaqAnalysis = {
  id: number;
  crawl_run_id: number;
  crawl_page_id: number;
  url: string;
  faq_score: number;
  faq_grade: string;
  faq_schema_present: boolean;
  question_count: number;
  expected_questions: string[];
  covered_questions: string[];
  missing_questions: string[];
  evidence: string[];
  recommendations: string[];
  created_at: string;
};

type PageEntityAnalysis = {
  id: number;
  crawl_run_id: number;
  crawl_page_id: number;
  url: string;
  entity_score: number;
  entity_grade: string;
  primary_entity: string;
  matched_services: string[];
  matched_locations: string[];
  schema_types: string[];
  topic_terms: string[];
  missing_entities: string[];
  evidence: string[];
  recommendations: string[];
  created_at: string;
};

type PageEvidenceAnalysis = {
  id: number;
  crawl_run_id: number;
  crawl_page_id: number;
  url: string;
  evidence_score: number;
  evidence_grade: string;
  stat_mentions: string[];
  citation_phrases: string[];
  proof_phrases: string[];
  schema_signals: string[];
  external_link_count: number;
  evidence: string[];
  recommendations: string[];
  created_at: string;
};

type AiCrawlerAccess = {
  id: number;
  crawl_run_id: number;
  domain: string;
  robots_txt_found: boolean;
  oai_searchbot_allowed: boolean;
  gptbot_allowed: boolean;
  chatgpt_user_allowed: boolean;
  claudebot_allowed: boolean;
  perplexitybot_allowed: boolean;
  evidence: string[];
  recommendations: string[];
  created_at: string;
};

type SearchBotAccess = {
  id: number;
  crawl_run_id: number;
  domain: string;
  robots_txt_found: boolean;
  googlebot_allowed: boolean;
  google_extended_allowed: boolean;
  bingbot_allowed: boolean;
  evidence: string[];
  recommendations: string[];
  created_at: string;
};

type ZeroCoverageTopic = {
  topic: string;
  topic_type: string;
  reason: string;
};

type TopicGap = {
  topic: string;
  missing_page_count: number;
  total_pages: number;
};

type QuestionGap = {
  question: string;
  missing_page_count: number;
  total_pages: number;
};

type TopicResearch = {
  project_id: number;
  crawl_run_id: number;
  zero_coverage_topics: ZeroCoverageTopic[];
  missing_entities: TopicGap[];
  missing_questions: QuestionGap[];
  audience_landing_page_gaps: ZeroCoverageTopic[];
  evidence: string[];
  recommendations: string[];
};

type FunnelTopicIdea = {
  stage: string;
  topic: string;
};

type FunnelTopicIdeasResponse = {
  ideas: FunnelTopicIdea[];
};

const FUNNEL_STAGE_LABELS: Record<string, string> = {
  pain_point: "Pain Point",
  how_to: "How-To",
  objection: "Objection",
  comparison: "Comparison"
};

type Opportunity = {
  task_type: string;
  category: string;
  title: string;
  impact: string;
  effort: string;
  evidence: string;
  target_url: string;
  source_finding_type: string;
};

type GraphNode = {
  id: string;
  type: string;
  label: string;
  url: string | null;
  status: string | null;
  impact: string | null;
};

type GraphEdge = {
  source: string;
  target: string;
  type: string;
};

type ProjectGraph = {
  project_id: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
};

const GRAPH_CENTER = 360;
const GRAPH_RING_RADIUS: Record<string, number> = { project: 0, topic: 170, page: 290, task: 410 };
const GRAPH_FILTERABLE_TYPES = ["topic", "page", "task"] as const;
const GRAPH_FILTER_LABELS: Record<string, string> = { topic: "Topics", page: "Pages", task: "Tasks" };

function graphFilterFor(filters: Record<number, Record<string, boolean>>, projectId: number): Record<string, boolean> {
  const projectFilters = filters[projectId] ?? {};
  return {
    topic: projectFilters.topic ?? true,
    page: projectFilters.page ?? true,
    task: projectFilters.task ?? true
  };
}

function filterGraph(graph: ProjectGraph, typeFilter: Record<string, boolean>): ProjectGraph {
  const visibleNodes = graph.nodes.filter((node) => node.type === "project" || typeFilter[node.type] !== false);
  const visibleIds = new Set(visibleNodes.map((node) => node.id));
  const visibleEdges = graph.edges.filter((edge) => visibleIds.has(edge.source) && visibleIds.has(edge.target));
  return { ...graph, nodes: visibleNodes, edges: visibleEdges };
}

function computeGraphLayout(graph: ProjectGraph): Record<string, { x: number; y: number }> {
  const byType: Record<string, GraphNode[]> = {};
  graph.nodes.forEach((node) => {
    (byType[node.type] ??= []).push(node);
  });
  const positions: Record<string, { x: number; y: number }> = {};
  Object.entries(byType).forEach(([type, nodesOfType]) => {
    const radius = GRAPH_RING_RADIUS[type] ?? 300;
    nodesOfType.forEach((node, index) => {
      if (radius === 0) {
        positions[node.id] = { x: GRAPH_CENTER, y: GRAPH_CENTER };
        return;
      }
      const angle = (index / nodesOfType.length) * Math.PI * 2;
      positions[node.id] = {
        x: GRAPH_CENTER + radius * Math.cos(angle),
        y: GRAPH_CENTER + radius * Math.sin(angle)
      };
    });
  });
  return positions;
}

type InternalLinkSuggestion = {
  url: string;
  reason: string;
};

type ContentBrief = {
  task_id: number;
  project_id: number;
  mode: string;
  target_url: string;
  topic: string;
  page_purpose: string;
  search_intent: string;
  outline: string[];
  questions_to_answer: string[];
  entities_to_include: string[];
  answer_block_suggestions: string[];
  schema_recommendations: string[];
  internal_link_suggestions: InternalLinkSuggestion[];
  evidence: string[];
  source_task_type: string;
  source_category: string;
  source_title: string;
  source_impact: string;
  source_effort: string;
};

type GeneratedArticle = {
  id: number;
  task_id: number;
  project_id: number;
  topic: string;
  article_markdown: string;
  model: string;
  meta_title: string;
  meta_description: string;
  schema_markup: string;
  status: string;
  created_at: string;
};

const ARTICLE_STATUSES = ["draft", "reviewed", "published"] as const;
const ARTICLE_STATUS_LABELS: Record<string, string> = {
  draft: "Draft",
  reviewed: "Reviewed",
  published: "Published"
};

type GscStatus = {
  connected: boolean;
  site_url: string | null;
};

type GscStrikingDistanceKeyword = {
  id: number;
  project_id: number;
  query: string;
  page: string;
  impressions: number;
  clicks: number;
  position: number;
  ctr: number;
  fetched_at: string;
};

type DetectedFact = {
  type: string;
  text: string;
  url: string;
};

const DETECTED_FACT_LABELS: Record<string, string> = {
  pricing: "Pricing",
  years_in_business: "Years in Business",
  credential: "Credential"
};

type OpportunityTask = {
  id: number;
  project_id: number;
  crawl_run_id: number;
  task_type: string;
  category: string;
  title: string;
  impact: string;
  effort: string;
  evidence: string;
  target_url: string;
  source_finding_type: string;
  status: string;
  created_at: string;
  updated_at: string;
};

const TASK_STATUSES = ["backlog", "in_progress", "done"] as const;
const TASK_STATUS_LABELS: Record<string, string> = {
  backlog: "Backlog",
  in_progress: "In Progress",
  done: "Done"
};

type TaskStatusCounts = {
  backlog: number;
  in_progress: number;
  done: number;
};

type ExecutionWeekSummary = {
  week: number;
  start_day: number;
  end_day: number;
  task_count: number;
};

type ProjectReport = {
  project_id: number;
  project_name: string;
  domain: string;
  crawl_run_id: number | null;
  has_crawl_data: boolean;
  audit_summary: AuditSummary | null;
  topic_research: TopicResearch | null;
  top_opportunities: Opportunity[];
  task_status_counts: TaskStatusCounts;
  execution_plan_weeks: ExecutionWeekSummary[];
};

type ScheduledOpportunity = Opportunity & { start_day: number };

type ExecutionWeek = {
  week: number;
  start_day: number;
  end_day: number;
  opportunities: ScheduledOpportunity[];
};

type ExecutionPlan = {
  project_id: number;
  crawl_run_id: number;
  weeks: ExecutionWeek[];
  unscheduled: Opportunity[];
  evidence: string[];
  recommendations: string[];
};

type CrawlForm = {
  max_pages: number;
  max_depth: number;
};

const navItems = [
  { label: "Projects", icon: Globe2 },
  { label: "Dashboard", icon: Activity },
  { label: "Audit", icon: Search },
  { label: "Graph", icon: Network },
  { label: "Opportunities", icon: ListChecks },
  { label: "Content", icon: FileText },
  { label: "Backlinks", icon: GitBranch },
  { label: "Reports", icon: BarChart3 },
  { label: "Settings", icon: Settings }
];

// Audit and Opportunities are already part of the single project dashboard
// view (findings and opportunities render inside each project card), so
// they show the same workspace as Dashboard. Graph and Reports each have
// their own dedicated view. The rest map to epics that are still
// Backlog/parked and have no dedicated view built yet.
const BUILT_SECTIONS = new Set(["Dashboard", "Audit", "Opportunities", "Content", "Graph", "Reports"]);
const UNBUILT_SECTION_NOTES: Record<string, string> = {
  Backlinks: "Backlink and authority radar (SEO-9) is parked - see the SEO-91 spike findings in the decision log.",
  Settings: "No settings UI is scoped yet. Local configuration currently lives in the .env file."
};

const emptyForm: ProjectForm = {
  name: "",
  domain: "",
  business_description: "",
  target_locations: "",
  services: "",
  competitors: "",
  target_audiences: "",
  verified_facts: "",
  author_name: "",
  author_bio: ""
};

const defaultCrawlForm: CrawlForm = {
  max_pages: 25,
  max_depth: 2
};

function scoreTier(value: string): "green" | "amber" | "red" | null {
  const score = Number(value);
  if (Number.isNaN(score)) return null;
  if (score >= 80) return "green";
  if (score >= 50) return "amber";
  return "red";
}

function crawlStatusTier(status: string | undefined): "green" | "amber" | "red" | null {
  if (!status) return null;
  if (status === "completed") return "green";
  if (status === "failed" || status === "error") return "red";
  return "amber";
}

function splitTextarea(value: string) {
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

async function fetchProjects() {
  const response = await fetch("/api/projects");
  if (!response.ok) throw new Error("Could not load projects");
  return (await response.json()) as Project[];
}

async function fetchProjectCrawlRuns(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/crawl-runs`);
  if (!response.ok) throw new Error("Could not load crawl runs");
  return (await response.json()) as CrawlRun[];
}

async function fetchCrawlPages(crawlRunId: number) {
  const response = await fetch(`/api/crawl-runs/${crawlRunId}/pages`);
  if (!response.ok) throw new Error("Could not load crawl pages");
  return (await response.json()) as CrawlPage[];
}

async function fetchProjectAuditFindings(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/audit-findings`);
  if (!response.ok) throw new Error("Could not load audit findings");
  return (await response.json()) as AuditFinding[];
}

async function fetchProjectAuditSummary(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/audit-summary`);
  if (!response.ok) throw new Error("Could not load audit summary");
  return (await response.json()) as AuditSummary | null;
}

async function fetchProjectContentAnalysis(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/content-analysis`);
  if (!response.ok) throw new Error("Could not load content analysis");
  return (await response.json()) as PageContentAnalysis[];
}

async function fetchProjectAnswerAnalysis(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/answer-analysis`);
  if (!response.ok) throw new Error("Could not load answer analysis");
  return (await response.json()) as PageAnswerAnalysis[];
}

async function fetchProjectFaqAnalysis(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/faq-analysis`);
  if (!response.ok) throw new Error("Could not load FAQ analysis");
  return (await response.json()) as PageFaqAnalysis[];
}

async function fetchProjectEntityAnalysis(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/entity-analysis`);
  if (!response.ok) throw new Error("Could not load entity analysis");
  return (await response.json()) as PageEntityAnalysis[];
}

async function fetchProjectEvidenceAnalysis(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/evidence-analysis`);
  if (!response.ok) throw new Error("Could not load evidence analysis");
  return (await response.json()) as PageEvidenceAnalysis[];
}

async function fetchProjectAiCrawlerAccess(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/ai-crawler-access`);
  if (!response.ok) throw new Error("Could not load AI crawler access");
  return (await response.json()) as AiCrawlerAccess | null;
}

async function fetchProjectTopicResearch(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/topic-research`);
  if (!response.ok) throw new Error("Could not load topic research");
  return (await response.json()) as TopicResearch | null;
}

async function fetchProjectOpportunities(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/opportunities`);
  if (!response.ok) throw new Error("Could not load opportunities");
  return (await response.json()) as Opportunity[];
}

async function fetchProjectExecutionPlan(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/execution-plan`);
  if (!response.ok) throw new Error("Could not load execution plan");
  return (await response.json()) as ExecutionPlan | null;
}

async function fetchProjectTasks(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/tasks`);
  if (!response.ok) throw new Error("Could not load tasks");
  return (await response.json()) as OpportunityTask[];
}

async function fetchProjectReport(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/report`);
  if (!response.ok) throw new Error("Could not load project report");
  return (await response.json()) as ProjectReport;
}

async function fetchProjectGraph(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/graph`);
  if (!response.ok) throw new Error("Could not load graph");
  return (await response.json()) as ProjectGraph | null;
}

async function fetchTaskBrief(taskId: number) {
  const response = await fetch(`/api/tasks/${taskId}/brief`);
  if (!response.ok) throw new Error("Could not generate content brief");
  return (await response.json()) as ContentBrief;
}

async function fetchTaskArticle(taskId: number) {
  const response = await fetch(`/api/tasks/${taskId}/article`);
  if (!response.ok) throw new Error("Could not load generated article");
  return (await response.json()) as GeneratedArticle | null;
}

async function generateTaskArticle(taskId: number) {
  const response = await fetch(`/api/tasks/${taskId}/generate-article`, { method: "POST" });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Could not generate article");
  }
  return (await response.json()) as GeneratedArticle;
}

async function updateArticleStatus(articleId: number, status: string) {
  const response = await fetch(`/api/articles/${articleId}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status })
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Could not update article status");
  }
  return (await response.json()) as GeneratedArticle;
}

async function fetchDetectedFacts(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/detected-facts`);
  if (!response.ok) throw new Error("Could not load detected facts");
  return (await response.json()) as DetectedFact[];
}

async function fetchGscStatus(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/gsc/status`);
  if (!response.ok) throw new Error("Could not load Search Console status");
  return (await response.json()) as GscStatus;
}

async function fetchGscAuthUrl(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/gsc/auth-url`);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Could not get Search Console connect link");
  }
  return ((await response.json()) as { auth_url: string }).auth_url;
}

async function disconnectGsc(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/gsc/connection`, { method: "DELETE" });
  if (!response.ok) throw new Error("Could not disconnect Search Console");
}

async function syncGscStrikingDistance(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/gsc/sync`, { method: "POST" });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Could not sync Search Console data");
  }
  return (await response.json()) as GscStrikingDistanceKeyword[];
}

async function fetchGscStrikingDistance(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/gsc/striking-distance`);
  if (!response.ok) throw new Error("Could not load striking-distance keywords");
  return (await response.json()) as GscStrikingDistanceKeyword[];
}

async function suggestTitles(projectId: number, topic: string) {
  const response = await fetch(`/api/projects/${projectId}/title-suggestions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic })
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Could not generate title suggestions");
  }
  return ((await response.json()) as { topic: string; titles: string[] }).titles;
}

async function fetchFunnelTopicIdeas(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/funnel-topic-ideas`, { method: "POST" });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Could not generate funnel topic ideas");
  }
  return ((await response.json()) as FunnelTopicIdeasResponse).ideas;
}

async function updateTaskStatus(taskId: number, status: string) {
  const response = await fetch(`/api/tasks/${taskId}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status })
  });
  if (!response.ok) throw new Error("Could not update task status");
  return (await response.json()) as OpportunityTask;
}

async function fetchProjectSearchBotAccess(projectId: number) {
  const response = await fetch(`/api/projects/${projectId}/search-bot-access`);
  if (!response.ok) throw new Error("Could not load search bot access");
  return (await response.json()) as SearchBotAccess | null;
}

function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [form, setForm] = useState<ProjectForm>(emptyForm);
  const [crawlForms, setCrawlForms] = useState<Record<number, CrawlForm>>({});
  const [crawlRuns, setCrawlRuns] = useState<Record<number, CrawlRun[]>>({});
  const [crawlPages, setCrawlPages] = useState<Record<number, CrawlPage[]>>({});
  const [auditFindings, setAuditFindings] = useState<Record<number, AuditFinding[]>>({});
  const [auditSummaries, setAuditSummaries] = useState<Record<number, AuditSummary | null>>({});
  const [contentAnalyses, setContentAnalyses] = useState<Record<number, PageContentAnalysis[]>>({});
  const [answerAnalyses, setAnswerAnalyses] = useState<Record<number, PageAnswerAnalysis[]>>({});
  const [faqAnalyses, setFaqAnalyses] = useState<Record<number, PageFaqAnalysis[]>>({});
  const [entityAnalyses, setEntityAnalyses] = useState<Record<number, PageEntityAnalysis[]>>({});
  const [evidenceAnalyses, setEvidenceAnalyses] = useState<Record<number, PageEvidenceAnalysis[]>>({});
  const [aiCrawlerAccess, setAiCrawlerAccess] = useState<Record<number, AiCrawlerAccess | null>>({});
  const [searchBotAccess, setSearchBotAccess] = useState<Record<number, SearchBotAccess | null>>({});
  const [topicResearch, setTopicResearch] = useState<Record<number, TopicResearch | null>>({});
  const [opportunities, setOpportunities] = useState<Record<number, Opportunity[]>>({});
  const [executionPlans, setExecutionPlans] = useState<Record<number, ExecutionPlan | null>>({});
  const [tasks, setTasks] = useState<Record<number, OpportunityTask[]>>({});
  const [activeBriefTaskId, setActiveBriefTaskId] = useState<Record<number, number | null>>({});
  const [briefs, setBriefs] = useState<Record<number, ContentBrief>>({});
  const [briefLoading, setBriefLoading] = useState<number | null>(null);
  const [articles, setArticles] = useState<Record<number, GeneratedArticle>>({});
  const [articleLoading, setArticleLoading] = useState<number | null>(null);
  const [articleError, setArticleError] = useState<Record<number, string>>({});
  const [gscStatuses, setGscStatuses] = useState<Record<number, GscStatus | null>>({});
  const [gscKeywords, setGscKeywords] = useState<Record<number, GscStrikingDistanceKeyword[]>>({});
  const [gscSyncing, setGscSyncing] = useState<number | null>(null);
  const [gscMessage, setGscMessage] = useState<string | null>(null);
  const [funnelTopicIdeas, setFunnelTopicIdeas] = useState<Record<number, FunnelTopicIdea[]>>({});
  const [funnelIdeasLoading, setFunnelIdeasLoading] = useState<number | null>(null);
  const [editingFactsProjectId, setEditingFactsProjectId] = useState<number | null>(null);
  const [factsForm, setFactsForm] = useState<{ verified_facts: string; author_name: string; author_bio: string }>({
    verified_facts: "",
    author_name: "",
    author_bio: ""
  });
  const [savingFacts, setSavingFacts] = useState(false);
  const [detectedFacts, setDetectedFacts] = useState<Record<number, DetectedFact[]>>({});
  const [titleSuggestions, setTitleSuggestions] = useState<Record<string, string[]>>({});
  const [titleLoading, setTitleLoading] = useState<string | null>(null);
  const [graphs, setGraphs] = useState<Record<number, ProjectGraph | null>>({});
  const [selectedGraphNodeId, setSelectedGraphNodeId] = useState<Record<number, string | null>>({});
  const [graphTypeFilters, setGraphTypeFilters] = useState<Record<number, Record<string, boolean>>>({});
  const [reports, setReports] = useState<Record<number, ProjectReport | null>>({});
  const [crawlingProjectId, setCrawlingProjectId] = useState<number | null>(null);
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({});
  const [activeSection, setActiveSection] = useState<string>("Dashboard");
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null);
  const showAudit = activeSection === "Dashboard" || activeSection === "Audit";
  const showOpportunities = activeSection === "Dashboard" || activeSection === "Opportunities";
  const showGraph = activeSection === "Graph";
  const showReports = activeSection === "Reports";
  const showContent = activeSection === "Content";
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Scoped to the single selected project (not all projects) - the metrics
  // grid shows data for whichever project the project-selector navbar has
  // chosen, not an aggregate across every saved project.
  const latestRuns = useMemo(
    () => (selectedProjectId != null ? (crawlRuns[selectedProjectId] ?? []).slice(0, 1) : []),
    [crawlRuns, selectedProjectId]
  );
  const latestSummaries = useMemo(() => {
    if (selectedProjectId == null) return [];
    const summary = auditSummaries[selectedProjectId];
    return summary ? [summary] : [];
  }, [auditSummaries, selectedProjectId]);
  const averageAuditScore = useMemo(() => {
    if (!latestSummaries.length) return "n/a";
    const total = latestSummaries.reduce((sum, summary) => sum + summary.overall_score, 0);
    return String(Math.round(total / latestSummaries.length));
  }, [latestSummaries]);
  const latestAnswerAnalyses = useMemo(
    () => (selectedProjectId != null ? answerAnalyses[selectedProjectId] ?? [] : []),
    [answerAnalyses, selectedProjectId]
  );
  const averageAnswerScore = useMemo(() => {
    if (!latestAnswerAnalyses.length) return "n/a";
    const total = latestAnswerAnalyses.reduce((sum, analysis) => sum + analysis.answer_score, 0);
    return String(Math.round(total / latestAnswerAnalyses.length));
  }, [latestAnswerAnalyses]);
  const latestFaqAnalyses = useMemo(
    () => (selectedProjectId != null ? faqAnalyses[selectedProjectId] ?? [] : []),
    [faqAnalyses, selectedProjectId]
  );
  const averageFaqScore = useMemo(() => {
    if (!latestFaqAnalyses.length) return "n/a";
    const total = latestFaqAnalyses.reduce((sum, analysis) => sum + analysis.faq_score, 0);
    return String(Math.round(total / latestFaqAnalyses.length));
  }, [latestFaqAnalyses]);
  const latestEntityAnalyses = useMemo(
    () => (selectedProjectId != null ? entityAnalyses[selectedProjectId] ?? [] : []),
    [entityAnalyses, selectedProjectId]
  );
  const averageEntityScore = useMemo(() => {
    if (!latestEntityAnalyses.length) return "n/a";
    const total = latestEntityAnalyses.reduce((sum, analysis) => sum + analysis.entity_score, 0);
    return String(Math.round(total / latestEntityAnalyses.length));
  }, [latestEntityAnalyses]);
  const latestEvidenceAnalyses = useMemo(
    () => (selectedProjectId != null ? evidenceAnalyses[selectedProjectId] ?? [] : []),
    [evidenceAnalyses, selectedProjectId]
  );
  const averageEvidenceScore = useMemo(() => {
    if (!latestEvidenceAnalyses.length) return "n/a";
    const total = latestEvidenceAnalyses.reduce((sum, analysis) => sum + analysis.evidence_score, 0);
    return String(Math.round(total / latestEvidenceAnalyses.length));
  }, [latestEvidenceAnalyses]);

  const metrics = useMemo(
    () => [
      { label: "Total Projects", value: String(projects.length), tier: null },
      { label: "Crawl Status", value: latestRuns[0]?.status ?? "n/a", tier: crawlStatusTier(latestRuns[0]?.status) },
      {
        label: "Pages Fetched",
        value: String(latestRuns.reduce((total, run) => total + run.pages_fetched, 0)),
        tier: null
      },
      { label: "Audit Score", value: averageAuditScore, tier: scoreTier(averageAuditScore) },
      { label: "Answer Score", value: averageAnswerScore, tier: scoreTier(averageAnswerScore) },
      { label: "FAQ Score", value: averageFaqScore, tier: scoreTier(averageFaqScore) },
      { label: "Entity Score", value: averageEntityScore, tier: scoreTier(averageEntityScore) },
      { label: "Evidence Score", value: averageEvidenceScore, tier: scoreTier(averageEvidenceScore) }
    ],
    [
      averageAnswerScore,
      averageAuditScore,
      averageEntityScore,
      averageEvidenceScore,
      averageFaqScore,
      latestRuns,
      projects.length
    ]
  );

  const selectedProject = useMemo(
    () => projects.find((project) => project.id === selectedProjectId) ?? null,
    [projects, selectedProjectId]
  );
  // The Projects tab manages/shows every saved project; every other tab
  // scopes the same project-card rendering down to just the one selected
  // via the project-switcher navbar, so all tab content updates together.
  const visibleProjects = useMemo(
    () => (activeSection === "Projects" ? projects : selectedProject ? [selectedProject] : []),
    [activeSection, projects, selectedProject]
  );

  useEffect(() => {
    fetchProjects()
      .then(async (items) => {
        setProjects(items);
        setSelectedProjectId((current) => current ?? items[0]?.id ?? null);
        setCrawlForms(
          Object.fromEntries(items.map((project) => [project.id, { ...defaultCrawlForm }]))
        );
        await loadCrawlData(items);
        setError(null);
      })
      .catch((caught: unknown) => {
        setError(caught instanceof Error ? caught.message : "Could not load projects");
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const connectedProjectId = params.get("gsc_connected");
    const gscError = params.get("gsc_error");
    if (connectedProjectId) {
      setGscMessage("Search Console connected.");
      fetchGscStatus(Number(connectedProjectId)).then((status) => {
        setGscStatuses((current) => ({ ...current, [Number(connectedProjectId)]: status }));
      });
    } else if (gscError) {
      setGscMessage(`Search Console connection failed: ${gscError}`);
    }
    if (connectedProjectId || gscError) {
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, []);

  useEffect(() => {
    if (activeSection !== "Content" || selectedProjectId == null) return;
    const projectTasks = tasks[selectedProjectId] ?? [];
    const missing = projectTasks.filter((task) => !(task.id in articles));
    if (!missing.length) return;
    let cancelled = false;
    Promise.all(
      missing.map(async (task) => [task.id, await fetchTaskArticle(task.id)] as const)
    ).then((entries) => {
      if (cancelled) return;
      const found = entries.filter((entry): entry is [number, GeneratedArticle] => Boolean(entry[1]));
      if (found.length) {
        setArticles((current) => ({ ...current, ...Object.fromEntries(found) }));
      }
    });
    return () => {
      cancelled = true;
    };
  }, [activeSection, selectedProjectId, tasks, articles]);

  async function loadCrawlData(items: Project[]) {
    const runEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectCrawlRuns(project.id)] as const)
    );
    const runsByProject = Object.fromEntries(runEntries);
    setCrawlRuns(runsByProject);

    const latestRunEntries = runEntries
      .map(([projectId, runs]) => [projectId, runs[0]] as const)
      .filter((entry): entry is readonly [number, CrawlRun] => Boolean(entry[1]));
    const pageEntries = await Promise.all(
      latestRunEntries.map(async ([projectId, run]) => [
        projectId,
        await fetchCrawlPages(run.id)
      ] as const)
    );
    setCrawlPages(Object.fromEntries(pageEntries));

    const findingEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectAuditFindings(project.id)] as const)
    );
    setAuditFindings(Object.fromEntries(findingEntries));

    const summaryEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectAuditSummary(project.id)] as const)
    );
    setAuditSummaries(Object.fromEntries(summaryEntries));

    const contentEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectContentAnalysis(project.id)] as const)
    );
    setContentAnalyses(Object.fromEntries(contentEntries));

    const answerEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectAnswerAnalysis(project.id)] as const)
    );
    setAnswerAnalyses(Object.fromEntries(answerEntries));

    const faqEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectFaqAnalysis(project.id)] as const)
    );
    setFaqAnalyses(Object.fromEntries(faqEntries));

    const entityEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectEntityAnalysis(project.id)] as const)
    );
    setEntityAnalyses(Object.fromEntries(entityEntries));

    const evidenceEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectEvidenceAnalysis(project.id)] as const)
    );
    setEvidenceAnalyses(Object.fromEntries(evidenceEntries));

    const aiCrawlerEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectAiCrawlerAccess(project.id)] as const)
    );
    setAiCrawlerAccess(Object.fromEntries(aiCrawlerEntries));

    const searchBotEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectSearchBotAccess(project.id)] as const)
    );
    setSearchBotAccess(Object.fromEntries(searchBotEntries));

    const topicResearchEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectTopicResearch(project.id)] as const)
    );
    setTopicResearch(Object.fromEntries(topicResearchEntries));

    const opportunityEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectOpportunities(project.id)] as const)
    );
    setOpportunities(Object.fromEntries(opportunityEntries));

    const executionPlanEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectExecutionPlan(project.id)] as const)
    );
    setExecutionPlans(Object.fromEntries(executionPlanEntries));

    const taskEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectTasks(project.id)] as const)
    );
    setTasks(Object.fromEntries(taskEntries));

    const graphEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectGraph(project.id)] as const)
    );
    setGraphs(Object.fromEntries(graphEntries));

    const reportEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchProjectReport(project.id)] as const)
    );
    setReports(Object.fromEntries(reportEntries));

    const gscStatusEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchGscStatus(project.id)] as const)
    );
    setGscStatuses(Object.fromEntries(gscStatusEntries));

    const gscKeywordEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchGscStrikingDistance(project.id)] as const)
    );
    setGscKeywords(Object.fromEntries(gscKeywordEntries));

    const detectedFactEntries = await Promise.all(
      items.map(async (project) => [project.id, await fetchDetectedFacts(project.id)] as const)
    );
    setDetectedFacts(Object.fromEntries(detectedFactEntries));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);

    try {
      const response = await fetch("/api/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: form.name.trim(),
          domain: form.domain.trim(),
          business_description: form.business_description.trim(),
          target_locations: splitTextarea(form.target_locations),
          services: splitTextarea(form.services),
          competitors: splitTextarea(form.competitors),
          target_audiences: splitTextarea(form.target_audiences),
          verified_facts: form.verified_facts.trim(),
          author_name: form.author_name.trim(),
          author_bio: form.author_bio.trim()
        })
      });

      if (!response.ok) throw new Error("Could not save project");

      const project = (await response.json()) as Project;
      setProjects((current) => [project, ...current]);
      setSelectedProjectId(project.id);
      setCrawlForms((current) => ({ ...current, [project.id]: { ...defaultCrawlForm } }));
      setForm(emptyForm);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not save project");
    } finally {
      setSaving(false);
    }
  }

  function handleStartEditFacts(project: Project) {
    setEditingFactsProjectId(project.id);
    setFactsForm({
      verified_facts: project.verified_facts,
      author_name: project.author_name,
      author_bio: project.author_bio
    });
  }

  async function handleSaveFacts(project: Project) {
    setSavingFacts(true);
    setError(null);
    try {
      const response = await fetch(`/api/projects/${project.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: project.name,
          domain: project.domain,
          business_description: project.business_description,
          target_locations: project.target_locations,
          services: project.services,
          competitors: project.competitors,
          target_audiences: project.target_audiences,
          verified_facts: factsForm.verified_facts.trim(),
          author_name: factsForm.author_name.trim(),
          author_bio: factsForm.author_bio.trim()
        })
      });
      if (!response.ok) throw new Error("Could not save business facts");
      const updated = (await response.json()) as Project;
      setProjects((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      setEditingFactsProjectId(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not save business facts");
    } finally {
      setSavingFacts(false);
    }
  }

  function handleAddDetectedFact(fact: DetectedFact) {
    setFactsForm((current) => ({
      ...current,
      verified_facts: current.verified_facts
        ? `${current.verified_facts}\n${fact.text} (source: ${fact.url})`
        : `${fact.text} (source: ${fact.url})`
    }));
  }

  async function handleStartCrawl(project: Project) {
    setCrawlingProjectId(project.id);
    setError(null);
    const crawlForm = crawlForms[project.id] ?? defaultCrawlForm;

    try {
      const response = await fetch(`/api/projects/${project.id}/crawl-runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(crawlForm)
      });
      if (!response.ok) throw new Error("Could not start crawl");

      const run = (await response.json()) as CrawlRun;
      const pages = await fetchCrawlPages(run.id);
      const findings = await fetchProjectAuditFindings(project.id);
      const summary = await fetchProjectAuditSummary(project.id);
      const contentAnalysis = await fetchProjectContentAnalysis(project.id);
      const answerAnalysis = await fetchProjectAnswerAnalysis(project.id);
      const faqAnalysis = await fetchProjectFaqAnalysis(project.id);
      const entityAnalysis = await fetchProjectEntityAnalysis(project.id);
      const evidenceAnalysis = await fetchProjectEvidenceAnalysis(project.id);
      const aiCrawlerAccessResult = await fetchProjectAiCrawlerAccess(project.id);
      const searchBotAccessResult = await fetchProjectSearchBotAccess(project.id);
      const topicResearchResult = await fetchProjectTopicResearch(project.id);
      const opportunitiesResult = await fetchProjectOpportunities(project.id);
      const executionPlanResult = await fetchProjectExecutionPlan(project.id);
      const tasksResult = await fetchProjectTasks(project.id);
      const graphResult = await fetchProjectGraph(project.id);
      const reportResult = await fetchProjectReport(project.id);
      const detectedFactsResult = await fetchDetectedFacts(project.id);
      setCrawlRuns((current) => ({ ...current, [project.id]: [run, ...(current[project.id] ?? [])] }));
      setCrawlPages((current) => ({ ...current, [project.id]: pages }));
      setAuditFindings((current) => ({ ...current, [project.id]: findings }));
      setAuditSummaries((current) => ({ ...current, [project.id]: summary }));
      setContentAnalyses((current) => ({ ...current, [project.id]: contentAnalysis }));
      setAnswerAnalyses((current) => ({ ...current, [project.id]: answerAnalysis }));
      setFaqAnalyses((current) => ({ ...current, [project.id]: faqAnalysis }));
      setEntityAnalyses((current) => ({ ...current, [project.id]: entityAnalysis }));
      setEvidenceAnalyses((current) => ({ ...current, [project.id]: evidenceAnalysis }));
      setAiCrawlerAccess((current) => ({ ...current, [project.id]: aiCrawlerAccessResult }));
      setSearchBotAccess((current) => ({ ...current, [project.id]: searchBotAccessResult }));
      setTopicResearch((current) => ({ ...current, [project.id]: topicResearchResult }));
      setOpportunities((current) => ({ ...current, [project.id]: opportunitiesResult }));
      setExecutionPlans((current) => ({ ...current, [project.id]: executionPlanResult }));
      setTasks((current) => ({ ...current, [project.id]: tasksResult }));
      setGraphs((current) => ({ ...current, [project.id]: graphResult }));
      setReports((current) => ({ ...current, [project.id]: reportResult }));
      setDetectedFacts((current) => ({ ...current, [project.id]: detectedFactsResult }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not start crawl");
    } finally {
      setCrawlingProjectId(null);
    }
  }

  async function handleTaskStatusChange(projectId: number, taskId: number, status: string) {
    try {
      const updated = await updateTaskStatus(taskId, status);
      setTasks((current) => ({
        ...current,
        [projectId]: (current[projectId] ?? []).map((task) => (task.id === taskId ? updated : task))
      }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not update task status");
    }
  }

  async function handleGenerateBrief(projectId: number, taskId: number) {
    setBriefLoading(taskId);
    setError(null);
    try {
      const brief = await fetchTaskBrief(taskId);
      setBriefs((current) => ({ ...current, [taskId]: brief }));
      setActiveBriefTaskId((current) => ({ ...current, [projectId]: taskId }));
      const existingArticle = await fetchTaskArticle(taskId);
      if (existingArticle) {
        setArticles((current) => ({ ...current, [taskId]: existingArticle }));
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not generate content brief");
    } finally {
      setBriefLoading(null);
    }
  }

  async function handleGenerateArticle(taskId: number) {
    setArticleLoading(taskId);
    setArticleError((current) => {
      const next = { ...current };
      delete next[taskId];
      return next;
    });
    try {
      const article = await generateTaskArticle(taskId);
      setArticles((current) => ({ ...current, [taskId]: article }));
    } catch (caught) {
      setArticleError((current) => ({
        ...current,
        [taskId]: caught instanceof Error ? caught.message : "Could not generate article"
      }));
    } finally {
      setArticleLoading(null);
    }
  }

  async function handleUpdateArticleStatus(taskId: number, articleId: number, status: string) {
    try {
      const updated = await updateArticleStatus(articleId, status);
      setArticles((current) => ({ ...current, [taskId]: updated }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not update article status");
    }
  }

  async function handleConnectGsc(projectId: number) {
    setError(null);
    try {
      const authUrl = await fetchGscAuthUrl(projectId);
      window.location.href = authUrl;
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not start Search Console connection");
    }
  }

  async function handleDisconnectGsc(projectId: number) {
    setError(null);
    try {
      await disconnectGsc(projectId);
      setGscStatuses((current) => ({ ...current, [projectId]: { connected: false, site_url: null } }));
      setGscKeywords((current) => ({ ...current, [projectId]: [] }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not disconnect Search Console");
    }
  }

  async function handleSyncGsc(projectId: number) {
    setGscSyncing(projectId);
    setError(null);
    try {
      const keywords = await syncGscStrikingDistance(projectId);
      setGscKeywords((current) => ({ ...current, [projectId]: keywords }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not sync Search Console data");
    } finally {
      setGscSyncing(null);
    }
  }

  async function handleSuggestTitles(projectId: number, key: string, topic: string) {
    setTitleLoading(key);
    try {
      const titles = await suggestTitles(projectId, topic);
      setTitleSuggestions((current) => ({ ...current, [key]: titles }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not generate title suggestions");
    } finally {
      setTitleLoading(null);
    }
  }

  async function handleGenerateFunnelIdeas(projectId: number) {
    setFunnelIdeasLoading(projectId);
    try {
      const ideas = await fetchFunnelTopicIdeas(projectId);
      setFunnelTopicIdeas((current) => ({ ...current, [projectId]: ideas }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not generate funnel topic ideas");
    } finally {
      setFunnelIdeasLoading(null);
    }
  }

  function toggleSection(key: string) {
    setExpandedSections((current) => ({ ...current, [key]: !current[key] }));
  }

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Primary navigation">
        <div className="brand">
          <div className="brand-mark">SK</div>
          <div>
            <strong>SEO King</strong>
            <span>Local console</span>
          </div>
        </div>
        <nav>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button
                className={item.label === activeSection ? "nav-item active" : "nav-item"}
                key={item.label}
                onClick={() => setActiveSection(item.label)}
                type="button"
              >
                <Icon size={18} aria-hidden="true" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div>
            <p className="eyebrow">Sprint 1</p>
            <h1>Local SEO Command Center</h1>
          </div>
          <button className="primary-action" onClick={() => setActiveSection("Projects")} type="button">
            <Globe2 size={18} aria-hidden="true" />
            New Project
          </button>
        </header>

        {activeSection !== "Projects" ? (
          <nav className="project-switcher" aria-label="Select project">
            {projects.map((project) => (
              <button
                className={project.id === selectedProjectId ? "project-switch-item active" : "project-switch-item"}
                key={project.id}
                onClick={() => setSelectedProjectId(project.id)}
                type="button"
              >
                {project.name}
              </button>
            ))}
            {!loading && projects.length === 0 ? (
              <span className="empty-state">No projects yet - add one from the Projects tab.</span>
            ) : null}
          </nav>
        ) : null}

        {!BUILT_SECTIONS.has(activeSection) && activeSection !== "Projects" ? (
          <section className="workspace">
            <div className="panel">
              <div className="panel-heading">
                <h2>{activeSection}</h2>
              </div>
              <p className="empty-state">{UNBUILT_SECTION_NOTES[activeSection]}</p>
            </div>
          </section>
        ) : (
          <>
        {activeSection !== "Projects" ? (
        <section className="metrics-grid" aria-label="Project metrics">
          {metrics.map((metric) => (
            <article className="metric-card" key={metric.label}>
              {metric.tier ? <span className={`metric-dot ${metric.tier}`} aria-hidden="true" /> : null}
              <span>{metric.label}</span>
              <strong>{metric.value}</strong>
            </article>
          ))}
        </section>
        ) : null}

        <section className="workspace">
          {activeSection === "Projects" ? (
          <div className="panel" id="new-project">
            <div className="panel-heading">
              <h2>New Project</h2>
              <span>SEO-21</span>
            </div>
            <form className="project-form" onSubmit={handleSubmit}>
              <label>
                <span>Project Name</span>
                <input
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  placeholder="Acme Roofing SEO"
                  required
                />
              </label>
              <label>
                <span>Domain</span>
                <input
                  value={form.domain}
                  onChange={(event) => setForm({ ...form, domain: event.target.value })}
                  placeholder="https://example.com"
                  required
                />
              </label>
              <label>
                <span>Business Description</span>
                <textarea
                  value={form.business_description}
                  onChange={(event) =>
                    setForm({ ...form, business_description: event.target.value })
                  }
                  placeholder="What the business does, who it serves, and what makes it credible."
                  rows={4}
                />
              </label>
              <div className="form-grid">
                <label>
                  <span>Target Locations</span>
                  <textarea
                    value={form.target_locations}
                    onChange={(event) => setForm({ ...form, target_locations: event.target.value })}
                    placeholder={"New York\nBrooklyn\nQueens"}
                    rows={4}
                  />
                </label>
                <label>
                  <span>Services / Products</span>
                  <textarea
                    value={form.services}
                    onChange={(event) => setForm({ ...form, services: event.target.value })}
                    placeholder={"Emergency roof repair\nFlat roof installation"}
                    rows={4}
                  />
                </label>
              </div>
              <label>
                <span>Competitors</span>
                <textarea
                  value={form.competitors}
                  onChange={(event) => setForm({ ...form, competitors: event.target.value })}
                  placeholder={"competitor-one.com\ncompetitor-two.com"}
                  rows={3}
                />
              </label>
              <label>
                <span>Target Audiences / Verticals (optional)</span>
                <textarea
                  value={form.target_audiences}
                  onChange={(event) => setForm({ ...form, target_audiences: event.target.value })}
                  placeholder={"Salons\nDental Clinics"}
                  rows={3}
                />
                <small className="field-hint">
                  Distinct from services and locations - lets gap detection flag a missing
                  audience-specific landing page (e.g. "Website Design for Salons") for a service
                  you already cover.
                </small>
              </label>
              <label>
                <span>Verified Facts (real pricing, years in business, certifications)</span>
                <textarea
                  value={form.verified_facts}
                  onChange={(event) => setForm({ ...form, verified_facts: event.target.value })}
                  placeholder={"Roof repair starts at $250.\nIn business since 2012.\nLicensed and insured."}
                  rows={4}
                />
                <small className="field-hint">
                  Used as ground truth for AI-generated articles so they never invent pricing or
                  credentials - leave blank and generated content will avoid stating any specifics.
                </small>
              </label>
              <div className="form-grid">
                <label>
                  <span>Author Name (optional)</span>
                  <input
                    value={form.author_name}
                    onChange={(event) => setForm({ ...form, author_name: event.target.value })}
                    placeholder="Jamie Rivera"
                  />
                </label>
                <label>
                  <span>Author Bio (optional)</span>
                  <input
                    value={form.author_bio}
                    onChange={(event) => setForm({ ...form, author_bio: event.target.value })}
                    placeholder="Owner, 15 years in residential roofing."
                  />
                </label>
              </div>
              {error ? <p className="form-error">{error}</p> : null}
              <button className="primary-action form-submit" disabled={saving} type="submit">
                <Globe2 size={18} aria-hidden="true" />
                {saving ? "Saving..." : "Save Project"}
              </button>
            </form>
          </div>
          ) : null}

          <div className="panel">
            <div className="panel-heading">
              <h2>{activeSection === "Projects" ? "Saved Projects" : selectedProject?.name ?? "Workspace"}</h2>
              <span>
                {activeSection === "Projects" ? (loading ? "Loading" : `${projects.length} total`) : null}
              </span>
            </div>
            {loading ? <p className="empty-state">Loading local projects...</p> : null}
            {!loading && projects.length === 0 ? (
              <p className="empty-state">No projects yet. Add the first business to begin.</p>
            ) : null}
            {!loading && projects.length > 0 && activeSection !== "Projects" && !selectedProject ? (
              <p className="empty-state">Select a project above to view its workspace.</p>
            ) : null}
            <div className="project-list">
              {visibleProjects.map((project) => {
                const auditSummary = auditSummaries[project.id];
                return (
                <article className="project-card" key={project.id}>
                <div className="project-columns">
                <div className="project-col-left">
                  <div className="project-card-header">
                    <h3>{project.name}</h3>
                    <a href={project.domain} target="_blank" rel="noreferrer">
                      {project.domain}
                    </a>
                    {activeSection === "Projects" ? (
                      <button
                        className="brief-button"
                        onClick={() => {
                          setSelectedProjectId(project.id);
                          setActiveSection("Dashboard");
                        }}
                        type="button"
                      >
                        View Workspace
                      </button>
                    ) : null}
                  </div>
                  {project.business_description ? <p>{project.business_description}</p> : null}
                  <dl className="project-meta">
                    <div>
                      <dt>Locations</dt>
                      <dd>{project.target_locations.length || "None"}</dd>
                    </div>
                    <div>
                      <dt>Services</dt>
                      <dd>{project.services.length || "None"}</dd>
                    </div>
                    <div>
                      <dt>Competitors</dt>
                      <dd>{project.competitors.length || "None"}</dd>
                    </div>
                    <div>
                      <dt>Audiences</dt>
                      <dd>{project.target_audiences.length || "None"}</dd>
                    </div>
                  </dl>
                  {editingFactsProjectId === project.id ? (
                    <div className="facts-editor">
                      {detectedFacts[project.id]?.length ? (
                        <div className="detected-facts">
                          <strong>Detected from your site - review before adding</strong>
                          <ul>
                            {detectedFacts[project.id].map((fact, index) => (
                              <li key={index}>
                                <span className="detected-fact-type">{DETECTED_FACT_LABELS[fact.type] ?? fact.type}</span>
                                <span className="detected-fact-text">{fact.text}</span>
                                <button
                                  className="brief-button"
                                  onClick={() => handleAddDetectedFact(fact)}
                                  type="button"
                                >
                                  Add
                                </button>
                              </li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                      <label>
                        <span>Verified Facts (real pricing, years in business, certifications)</span>
                        <textarea
                          value={factsForm.verified_facts}
                          onChange={(event) =>
                            setFactsForm((current) => ({ ...current, verified_facts: event.target.value }))
                          }
                          rows={4}
                        />
                      </label>
                      <div className="form-grid">
                        <label>
                          <span>Author Name</span>
                          <input
                            value={factsForm.author_name}
                            onChange={(event) =>
                              setFactsForm((current) => ({ ...current, author_name: event.target.value }))
                            }
                          />
                        </label>
                        <label>
                          <span>Author Bio</span>
                          <input
                            value={factsForm.author_bio}
                            onChange={(event) =>
                              setFactsForm((current) => ({ ...current, author_bio: event.target.value }))
                            }
                          />
                        </label>
                      </div>
                      <div className="facts-editor-actions">
                        <button
                          className="brief-button"
                          disabled={savingFacts}
                          onClick={() => handleSaveFacts(project)}
                          type="button"
                        >
                          {savingFacts ? "Saving..." : "Save Facts"}
                        </button>
                        <button
                          className="brief-close"
                          onClick={() => setEditingFactsProjectId(null)}
                          type="button"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <button
                      className="brief-close facts-edit-toggle"
                      onClick={() => handleStartEditFacts(project)}
                      type="button"
                    >
                      {project.verified_facts ? "Edit Business Facts" : "Add Business Facts"}
                    </button>
                  )}
                  <div className="crawl-controls" aria-label={`Crawl controls for ${project.name}`}>
                    <label>
                      <span>Max pages</span>
                      <input
                        min={1}
                        max={500}
                        type="number"
                        value={(crawlForms[project.id] ?? defaultCrawlForm).max_pages}
                        onChange={(event) =>
                          setCrawlForms((current) => ({
                            ...current,
                            [project.id]: {
                              ...(current[project.id] ?? defaultCrawlForm),
                              max_pages: Number(event.target.value)
                            }
                          }))
                        }
                      />
                    </label>
                    <label>
                      <span>Max depth</span>
                      <input
                        min={0}
                        max={10}
                        type="number"
                        value={(crawlForms[project.id] ?? defaultCrawlForm).max_depth}
                        onChange={(event) =>
                          setCrawlForms((current) => ({
                            ...current,
                            [project.id]: {
                              ...(current[project.id] ?? defaultCrawlForm),
                              max_depth: Number(event.target.value)
                            }
                          }))
                        }
                      />
                    </label>
                    <button
                      className="secondary-action"
                      disabled={crawlingProjectId === project.id}
                      onClick={() => void handleStartCrawl(project)}
                      type="button"
                    >
                      <Search size={16} aria-hidden="true" />
                      {crawlingProjectId === project.id ? "Crawling..." : "Start Crawl"}
                    </button>
                  </div>
                  {crawlRuns[project.id]?.[0] ? (
                    <div className="crawl-summary">
                      <span>{crawlRuns[project.id][0].status}</span>
                      <span>{crawlRuns[project.id][0].pages_fetched} fetched</span>
                      <span>{crawlRuns[project.id][0].pages_skipped} skipped</span>
                      <span>{crawlRuns[project.id][0].pages_errored} errors</span>
                    </div>
                  ) : null}
                  {showAudit && auditFindings[project.id]?.length ? (
                    <div className="audit-findings">
                      <div className="section-label">
                        <strong>Audit Findings</strong>
                        <span>{auditFindings[project.id].length}</span>
                      </div>
                      {(expandedSections[`findings-${project.id}`]
                        ? auditFindings[project.id]
                        : auditFindings[project.id].slice(0, 8)
                      ).map((finding) => (
                        <article className="finding-row" data-severity={finding.severity} key={finding.id}>
                          <div>
                            <span>{finding.severity}</span>
                            <strong>{finding.category}: {finding.title}</strong>
                          </div>
                          <p>{finding.evidence}</p>
                          <small>{finding.recommendation}</small>
                        </article>
                      ))}
                      {auditFindings[project.id].length > 8 ? (
                        <button
                          className="more-link"
                          onClick={() => toggleSection(`findings-${project.id}`)}
                          type="button"
                        >
                          {expandedSections[`findings-${project.id}`]
                            ? "Show fewer findings"
                            : `+${auditFindings[project.id].length - 8} more findings`}
                        </button>
                      ) : null}
                    </div>
                  ) : showAudit && crawlRuns[project.id]?.[0] ? (
                    <p className="empty-state">No audit findings for the latest crawl.</p>
                  ) : null}
                </div>
                {showAudit || showOpportunities ? (
                  <div className="project-col-right">
                    {showAudit && auditSummary ? (
                      <div className="score-panel">
                        <div className="score-main">
                          <div className="score-ring" data-grade={auditSummary.grade}>
                            <strong>{auditSummary.overall_score}</strong>
                            <span className="grade-badge">Grade {auditSummary.grade}</span>
                          </div>
                        </div>
                        <small>
                          {auditSummary.finding_count} finding(s), {auditSummary.penalty} penalty point(s)
                        </small>
                        {auditSummary.top_evidence[0] ? (
                          <p>{auditSummary.top_evidence[0].severity}: {auditSummary.top_evidence[0].title}</p>
                        ) : (
                          <p>No scored issues found in the latest crawl.</p>
                        )}
                        {auditSummary.category_scores.length ? (
                          <div className="category-score-bars">
                            {auditSummary.category_scores.slice(0, 4).map((categoryScore) => (
                              <div className="bar-row" key={categoryScore.category}>
                                <div className="bar-top">
                                  <span className="label">{categoryScore.category}</span>
                                  <span className="value">{categoryScore.score}</span>
                                </div>
                                <div className="bar-track">
                                  <div
                                    className="bar-fill"
                                    style={{ width: `${Math.max(0, Math.min(100, categoryScore.score))}%` }}
                                  />
                                </div>
                              </div>
                            ))}
                          </div>
                        ) : null}
                      </div>
                    ) : null}
                    {showOpportunities && opportunities[project.id]?.length ? (
                      <div className="opportunity-list">
                        <div className="section-label">
                          <strong>Top Opportunities</strong>
                          <span>{opportunities[project.id].length}</span>
                        </div>
                        {opportunities[project.id].slice(0, 5).map((opportunity, index) => (
                          <article
                            className="opportunity-row"
                            data-impact={opportunity.impact}
                            key={`${opportunity.source_finding_type}-${opportunity.title}-${index}`}
                          >
                            <div>
                              <span data-impact={opportunity.impact}>{opportunity.impact} impact</span>
                              <span data-effort={opportunity.effort}>{opportunity.effort} effort</span>
                              <span>{opportunity.category}</span>
                            </div>
                            <strong>{opportunity.title}</strong>
                            <p>{opportunity.evidence}</p>
                            {opportunity.target_url ? <small>{opportunity.target_url}</small> : null}
                          </article>
                        ))}
                      </div>
                    ) : showOpportunities && crawlRuns[project.id]?.[0] ? (
                      <p className="empty-state">No opportunities found for the latest crawl.</p>
                    ) : null}
                  </div>
                ) : null}
                </div>
                  {showAudit ? (
                    <>
                  {contentAnalyses[project.id]?.length ? (
                    <div className="content-analysis">
                      <div className="section-label">
                        <strong>Content Intent</strong>
                        <span>{contentAnalyses[project.id].length}</span>
                      </div>
                      {(expandedSections[`content-${project.id}`]
                        ? contentAnalyses[project.id]
                        : contentAnalyses[project.id].slice(0, 4)
                      ).map((analysis) => (
                        <article className="intent-row" key={analysis.id}>
                          <div>
                            <span>{analysis.page_purpose}</span>
                            <span>{analysis.search_intent}</span>
                            <span>{Math.round(analysis.confidence * 100)}%</span>
                          </div>
                          <strong>{analysis.primary_topic}</strong>
                          <small>{analysis.url}</small>
                        </article>
                      ))}
                      {contentAnalyses[project.id].length > 4 ? (
                        <button
                          className="more-link"
                          onClick={() => toggleSection(`content-${project.id}`)}
                          type="button"
                        >
                          {expandedSections[`content-${project.id}`]
                            ? "Show fewer pages"
                            : `+${contentAnalyses[project.id].length - 4} more pages`}
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                  {answerAnalyses[project.id]?.length ? (
                    <div className="answer-analysis">
                      <div className="section-label">
                        <strong>Answer Readiness</strong>
                        <span>{answerAnalyses[project.id].length}</span>
                      </div>
                      {(expandedSections[`answer-${project.id}`]
                        ? answerAnalyses[project.id]
                        : answerAnalyses[project.id].slice(0, 4)
                      ).map((analysis) => (
                        <article className="answer-row" data-grade={analysis.answer_grade} key={analysis.id}>
                          <div>
                            <span>{analysis.answer_score}</span>
                            <span>{analysis.answer_grade}</span>
                            <span>{analysis.answer_location}</span>
                          </div>
                          <strong>{analysis.direct_answer_present ? "Direct answer found" : "Direct answer missing"}</strong>
                          <p>{analysis.candidate_answer || analysis.recommendations[0]}</p>
                          <small>{analysis.url}</small>
                        </article>
                      ))}
                      {answerAnalyses[project.id].length > 4 ? (
                        <button
                          className="more-link"
                          onClick={() => toggleSection(`answer-${project.id}`)}
                          type="button"
                        >
                          {expandedSections[`answer-${project.id}`]
                            ? "Show fewer pages"
                            : `+${answerAnalyses[project.id].length - 4} more pages`}
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                  {faqAnalyses[project.id]?.length ? (
                    <div className="faq-analysis">
                      <div className="section-label">
                        <strong>FAQ Coverage</strong>
                        <span>{faqAnalyses[project.id].length}</span>
                      </div>
                      {(expandedSections[`faq-${project.id}`]
                        ? faqAnalyses[project.id]
                        : faqAnalyses[project.id].slice(0, 4)
                      ).map((analysis) => (
                        <article className="faq-row" data-grade={analysis.faq_grade} key={analysis.id}>
                          <div>
                            <span>{analysis.faq_score}</span>
                            <span>{analysis.faq_grade}</span>
                            <span>{analysis.question_count} Qs</span>
                            <span>{analysis.faq_schema_present ? "schema" : "no schema"}</span>
                          </div>
                          <strong>
                            {analysis.covered_questions.length}/{analysis.expected_questions.length} expected questions covered
                          </strong>
                          <p>{analysis.missing_questions[0] || analysis.recommendations[0]}</p>
                          <small>{analysis.url}</small>
                        </article>
                      ))}
                      {faqAnalyses[project.id].length > 4 ? (
                        <button
                          className="more-link"
                          onClick={() => toggleSection(`faq-${project.id}`)}
                          type="button"
                        >
                          {expandedSections[`faq-${project.id}`]
                            ? "Show fewer pages"
                            : `+${faqAnalyses[project.id].length - 4} more pages`}
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                  {entityAnalyses[project.id]?.length ? (
                    <div className="entity-analysis">
                      <div className="section-label">
                        <strong>Entity Clarity</strong>
                        <span>{entityAnalyses[project.id].length}</span>
                      </div>
                      {(expandedSections[`entity-${project.id}`]
                        ? entityAnalyses[project.id]
                        : entityAnalyses[project.id].slice(0, 4)
                      ).map((analysis) => (
                        <article className="entity-row" data-grade={analysis.entity_grade} key={analysis.id}>
                          <div>
                            <span>{analysis.entity_score}</span>
                            <span>{analysis.entity_grade}</span>
                            <span>{analysis.schema_types.length} schema</span>
                          </div>
                          <strong>{analysis.primary_entity}</strong>
                          <p>
                            {analysis.missing_entities[0]
                              ? `Missing: ${analysis.missing_entities.slice(0, 2).join(", ")}`
                              : `Topics: ${analysis.topic_terms.slice(0, 4).join(", ")}`}
                          </p>
                          <small>{analysis.url}</small>
                        </article>
                      ))}
                      {entityAnalyses[project.id].length > 4 ? (
                        <button
                          className="more-link"
                          onClick={() => toggleSection(`entity-${project.id}`)}
                          type="button"
                        >
                          {expandedSections[`entity-${project.id}`]
                            ? "Show fewer pages"
                            : `+${entityAnalyses[project.id].length - 4} more pages`}
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                  {evidenceAnalyses[project.id]?.length ? (
                    <div className="evidence-analysis">
                      <div className="section-label">
                        <strong>Evidence & Citations</strong>
                        <span>{evidenceAnalyses[project.id].length}</span>
                      </div>
                      {(expandedSections[`evidence-${project.id}`]
                        ? evidenceAnalyses[project.id]
                        : evidenceAnalyses[project.id].slice(0, 4)
                      ).map((analysis) => (
                        <article className="evidence-row" data-grade={analysis.evidence_grade} key={analysis.id}>
                          <div>
                            <span>{analysis.evidence_score}</span>
                            <span>{analysis.evidence_grade}</span>
                            <span>{analysis.stat_mentions.length} stats</span>
                            <span>{analysis.external_link_count} outbound links</span>
                          </div>
                          <strong>
                            {analysis.proof_phrases.length || analysis.citation_phrases.length
                              ? `Proof signals: ${[...analysis.proof_phrases, ...analysis.citation_phrases]
                                  .slice(0, 3)
                                  .join(", ")}`
                              : "No original proof or citation signals found"}
                          </strong>
                          <p>{analysis.recommendations[0]}</p>
                          <small>{analysis.url}</small>
                        </article>
                      ))}
                      {evidenceAnalyses[project.id].length > 4 ? (
                        <button
                          className="more-link"
                          onClick={() => toggleSection(`evidence-${project.id}`)}
                          type="button"
                        >
                          {expandedSections[`evidence-${project.id}`]
                            ? "Show fewer pages"
                            : `+${evidenceAnalyses[project.id].length - 4} more pages`}
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                  {aiCrawlerAccess[project.id] ? (
                    <div className="ai-crawler-access">
                      <div className="section-label">
                        <strong>AI Crawler Access</strong>
                        <span>{aiCrawlerAccess[project.id]!.robots_txt_found ? "robots.txt found" : "no robots.txt"}</span>
                      </div>
                      <div className="ai-crawler-bots">
                        <span data-allowed={aiCrawlerAccess[project.id]!.oai_searchbot_allowed}>
                          OAI-SearchBot {aiCrawlerAccess[project.id]!.oai_searchbot_allowed ? "allowed" : "blocked"}
                        </span>
                        <span data-allowed={aiCrawlerAccess[project.id]!.gptbot_allowed}>
                          GPTBot {aiCrawlerAccess[project.id]!.gptbot_allowed ? "allowed" : "blocked"}
                        </span>
                        <span data-allowed={aiCrawlerAccess[project.id]!.chatgpt_user_allowed}>
                          ChatGPT-User {aiCrawlerAccess[project.id]!.chatgpt_user_allowed ? "allowed" : "blocked"}
                        </span>
                        <span data-allowed={aiCrawlerAccess[project.id]!.claudebot_allowed}>
                          ClaudeBot {aiCrawlerAccess[project.id]!.claudebot_allowed ? "allowed" : "blocked"}
                        </span>
                        <span data-allowed={aiCrawlerAccess[project.id]!.perplexitybot_allowed}>
                          PerplexityBot {aiCrawlerAccess[project.id]!.perplexitybot_allowed ? "allowed" : "blocked"}
                        </span>
                      </div>
                      <p>{aiCrawlerAccess[project.id]!.recommendations[0]}</p>
                    </div>
                  ) : crawlRuns[project.id]?.[0] ? (
                    <p className="empty-state">No AI crawler access data for the latest crawl.</p>
                  ) : null}
                  {searchBotAccess[project.id] ? (
                    <div className="search-bot-access">
                      <div className="section-label">
                        <strong>Search Engine Bot Access</strong>
                        <span>{searchBotAccess[project.id]!.robots_txt_found ? "robots.txt found" : "no robots.txt"}</span>
                      </div>
                      <div className="search-bot-list">
                        <span data-allowed={searchBotAccess[project.id]!.googlebot_allowed}>
                          Googlebot {searchBotAccess[project.id]!.googlebot_allowed ? "allowed" : "blocked"}
                        </span>
                        <span data-allowed={searchBotAccess[project.id]!.bingbot_allowed}>
                          Bingbot {searchBotAccess[project.id]!.bingbot_allowed ? "allowed" : "blocked"}
                        </span>
                        <span data-allowed={searchBotAccess[project.id]!.google_extended_allowed}>
                          Google-Extended {searchBotAccess[project.id]!.google_extended_allowed ? "allowed" : "blocked"}
                        </span>
                      </div>
                      <p>{searchBotAccess[project.id]!.recommendations[0]}</p>
                    </div>
                  ) : crawlRuns[project.id]?.[0] ? (
                    <p className="empty-state">No search engine bot access data for the latest crawl.</p>
                  ) : null}
                    </>
                  ) : null}
                  {showOpportunities ? (
                    <>
                  {topicResearch[project.id] &&
                  (topicResearch[project.id]!.zero_coverage_topics.length ||
                    topicResearch[project.id]!.missing_entities.length ||
                    topicResearch[project.id]!.missing_questions.length ||
                    topicResearch[project.id]!.audience_landing_page_gaps.length) ? (
                    <div className="topic-research">
                      <div className="section-label">
                        <strong>Topic &amp; Question Gaps</strong>
                        <span>
                          {topicResearch[project.id]!.zero_coverage_topics.length +
                            topicResearch[project.id]!.missing_entities.length +
                            topicResearch[project.id]!.missing_questions.length +
                            topicResearch[project.id]!.audience_landing_page_gaps.length}
                        </span>
                      </div>
                      {topicResearch[project.id]!.zero_coverage_topics.length ? (
                        <div className="topic-gap-group">
                          <strong>Topics with zero page coverage</strong>
                          <ul>
                            {topicResearch[project.id]!.zero_coverage_topics.map((gap) => {
                              const titleKey = `gap-${project.id}-${gap.topic}`;
                              return (
                                <li key={gap.topic}>
                                  <div className="topic-gap-row">
                                    <span>
                                      {gap.topic} <span className="topic-gap-type">{gap.topic_type}</span>
                                    </span>
                                    <button
                                      className="brief-button"
                                      disabled={titleLoading === titleKey}
                                      onClick={() => handleSuggestTitles(project.id, titleKey, gap.topic)}
                                      type="button"
                                    >
                                      {titleLoading === titleKey ? "Generating..." : "Suggest Titles"}
                                    </button>
                                  </div>
                                  {titleSuggestions[titleKey]?.length ? (
                                    <ul className="gsc-titles">
                                      {titleSuggestions[titleKey].map((title, index) => (
                                        <li key={index}>{title}</li>
                                      ))}
                                    </ul>
                                  ) : null}
                                </li>
                              );
                            })}
                          </ul>
                        </div>
                      ) : null}
                      {topicResearch[project.id]!.missing_entities.length ? (
                        <div className="topic-gap-group">
                          <strong>Recurring under-covered entities</strong>
                          <ul>
                            {topicResearch[project.id]!.missing_entities.slice(0, 6).map((gap) => (
                              <li key={gap.topic}>
                                {gap.topic} — missing on {gap.missing_page_count}/{gap.total_pages} pages
                              </li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                      {topicResearch[project.id]!.missing_questions.length ? (
                        <div className="topic-gap-group">
                          <strong>Recurring uncovered questions</strong>
                          <ul>
                            {topicResearch[project.id]!.missing_questions.slice(0, 6).map((gap) => (
                              <li key={gap.question}>
                                {gap.question} — missing on {gap.missing_page_count}/{gap.total_pages} pages
                              </li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                      {topicResearch[project.id]!.audience_landing_page_gaps.length ? (
                        <div className="topic-gap-group">
                          <strong>Missing audience-specific landing pages</strong>
                          <ul>
                            {topicResearch[project.id]!.audience_landing_page_gaps.map((gap) => {
                              const titleKey = `gap-${project.id}-${gap.topic}`;
                              return (
                                <li key={gap.topic}>
                                  <div className="topic-gap-row">
                                    <span>
                                      {gap.topic} <span className="topic-gap-type">{gap.topic_type}</span>
                                    </span>
                                    <button
                                      className="brief-button"
                                      disabled={titleLoading === titleKey}
                                      onClick={() => handleSuggestTitles(project.id, titleKey, gap.topic)}
                                      type="button"
                                    >
                                      {titleLoading === titleKey ? "Generating..." : "Suggest Titles"}
                                    </button>
                                  </div>
                                  {titleSuggestions[titleKey]?.length ? (
                                    <ul className="gsc-titles">
                                      {titleSuggestions[titleKey].map((title, index) => (
                                        <li key={index}>{title}</li>
                                      ))}
                                    </ul>
                                  ) : null}
                                </li>
                              );
                            })}
                          </ul>
                        </div>
                      ) : null}
                      <p>{topicResearch[project.id]!.recommendations[0]}</p>
                    </div>
                  ) : null}
                  <div className="topic-research">
                    <div className="section-label">
                      <strong>Funnel-Stage Topic Ideas</strong>
                      <button
                        className="brief-button"
                        disabled={funnelIdeasLoading === project.id}
                        onClick={() => handleGenerateFunnelIdeas(project.id)}
                        type="button"
                      >
                        {funnelIdeasLoading === project.id ? "Generating..." : "Generate Ideas"}
                      </button>
                    </div>
                    {funnelTopicIdeas[project.id]?.length ? (
                      <ul>
                        {funnelTopicIdeas[project.id].map((idea, index) => (
                          <li key={index}>
                            <span className="topic-gap-type">
                              {FUNNEL_STAGE_LABELS[idea.stage] ?? idea.stage}
                            </span>{" "}
                            {idea.topic}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="empty-state">
                        Generate pain-point, how-to, objection, and comparison blog topic ideas
                        grounded in this project's services, locations, and audiences.
                      </p>
                    )}
                  </div>
                  <div className="gsc-panel">
                    <div className="section-label">
                      <strong>Search Console Quick Wins</strong>
                      {gscStatuses[project.id]?.connected ? (
                        <span>{gscStatuses[project.id]!.site_url}</span>
                      ) : null}
                    </div>
                    {gscMessage ? <p className="gsc-message">{gscMessage}</p> : null}
                    {gscStatuses[project.id]?.connected ? (
                      <>
                        <div className="gsc-actions">
                          <button
                            className="brief-button"
                            disabled={gscSyncing === project.id}
                            onClick={() => handleSyncGsc(project.id)}
                            type="button"
                          >
                            {gscSyncing === project.id ? "Syncing..." : "Sync Now"}
                          </button>
                          <button
                            className="brief-close"
                            onClick={() => handleDisconnectGsc(project.id)}
                            type="button"
                          >
                            Disconnect
                          </button>
                        </div>
                        {gscKeywords[project.id]?.length ? (
                          gscKeywords[project.id].slice(0, 10).map((keyword) => (
                            <article className="gsc-row" key={keyword.id}>
                              <div>
                                <span>Position {keyword.position.toFixed(1)}</span>
                                <span>{keyword.impressions} impressions</span>
                                <span>{keyword.clicks} clicks</span>
                              </div>
                              <strong>{keyword.query}</strong>
                              <small>{keyword.page}</small>
                              <button
                                className="brief-button"
                                disabled={titleLoading === `gsc-${keyword.id}`}
                                onClick={() => handleSuggestTitles(project.id, `gsc-${keyword.id}`, keyword.query)}
                                type="button"
                              >
                                {titleLoading === `gsc-${keyword.id}` ? "Generating..." : "Suggest Titles"}
                              </button>
                              {titleSuggestions[`gsc-${keyword.id}`]?.length ? (
                                <ul className="gsc-titles">
                                  {titleSuggestions[`gsc-${keyword.id}`].map((title, index) => (
                                    <li key={index}>{title}</li>
                                  ))}
                                </ul>
                              ) : null}
                            </article>
                          ))
                        ) : (
                          <p className="empty-state">
                            No striking-distance keywords yet - click Sync Now, or none of your
                            queries currently rank position 11-20.
                          </p>
                        )}
                      </>
                    ) : (
                      <>
                        <p className="empty-state">
                          Connect Search Console to find queries you already rank position 11-20
                          for - real quick-win topics backed by your own ranking data.
                        </p>
                        <button
                          className="brief-button"
                          onClick={() => handleConnectGsc(project.id)}
                          type="button"
                        >
                          Connect Search Console
                        </button>
                      </>
                    )}
                  </div>
                  {executionPlans[project.id] ? (
                    <div className="execution-plan">
                      <div className="section-label">
                        <strong>30-Day Plan</strong>
                        <span>{executionPlans[project.id]!.unscheduled.length} unscheduled</span>
                      </div>
                      {executionPlans[project.id]!.weeks
                        .filter((week) => week.opportunities.length)
                        .map((week) => (
                          <div className="execution-week" key={week.week}>
                            <strong>
                              Week {week.week} (day {week.start_day}-{week.end_day})
                            </strong>
                            <ul>
                              {week.opportunities.map((opportunity, index) => (
                                <li key={`${opportunity.source_finding_type}-${opportunity.title}-${index}`}>
                                  Day {opportunity.start_day}: {opportunity.title}{" "}
                                  <span data-impact={opportunity.impact}>{opportunity.impact}</span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        ))}
                      <p>{executionPlans[project.id]!.recommendations[0]}</p>
                    </div>
                  ) : null}
                  {tasks[project.id]?.length ? (
                    <div className="task-board">
                      <div className="section-label">
                        <strong>Task Board</strong>
                        <span>{tasks[project.id].length}</span>
                      </div>
                      <div className="task-board-columns">
                        {TASK_STATUSES.map((status) => (
                          <div className="task-column" key={status}>
                            <div className="task-column-heading">
                              <span>{TASK_STATUS_LABELS[status]}</span>
                              <span>{tasks[project.id].filter((task) => task.status === status).length}</span>
                            </div>
                            {tasks[project.id]
                              .filter((task) => task.status === status)
                              .map((task) => (
                                <article className="task-card" data-impact={task.impact} key={task.id}>
                                  <div>
                                    <span data-impact={task.impact}>{task.impact} impact</span>
                                    <span data-effort={task.effort}>{task.effort} effort</span>
                                  </div>
                                  <strong>{task.title}</strong>
                                  {task.target_url ? <small>{task.target_url}</small> : null}
                                  <select
                                    value={task.status}
                                    onChange={(event) =>
                                      handleTaskStatusChange(project.id, task.id, event.target.value)
                                    }
                                  >
                                    {TASK_STATUSES.map((option) => (
                                      <option key={option} value={option}>
                                        {TASK_STATUS_LABELS[option]}
                                      </option>
                                    ))}
                                  </select>
                                  <button
                                    className="brief-button"
                                    disabled={briefLoading === task.id}
                                    onClick={() => handleGenerateBrief(project.id, task.id)}
                                    type="button"
                                  >
                                    {briefLoading === task.id ? "Generating..." : "Generate Brief"}
                                  </button>
                                </article>
                              ))}
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}
                  {activeBriefTaskId[project.id] && briefs[activeBriefTaskId[project.id]!] ? (
                    <div className="content-brief">
                      <div className="section-label">
                        <strong>Content Brief</strong>
                        <span className="brief-actions">
                          <a
                            className="brief-export"
                            href={`/api/tasks/${activeBriefTaskId[project.id]}/brief.md`}
                          >
                            Export Markdown
                          </a>
                          <button
                            className="brief-close"
                            onClick={() =>
                              setActiveBriefTaskId((current) => ({ ...current, [project.id]: null }))
                            }
                            type="button"
                          >
                            Close
                          </button>
                        </span>
                      </div>
                      <p className="brief-source">
                        From task: {briefs[activeBriefTaskId[project.id]!].source_title} (
                        {briefs[activeBriefTaskId[project.id]!].source_impact} impact,{" "}
                        {briefs[activeBriefTaskId[project.id]!].source_effort} effort)
                      </p>
                      <strong>{briefs[activeBriefTaskId[project.id]!].topic}</strong>
                      <small>
                        {briefs[activeBriefTaskId[project.id]!].mode === "new_page"
                          ? "New page"
                          : `Refresh: ${briefs[activeBriefTaskId[project.id]!].target_url}`}{" "}
                        · {briefs[activeBriefTaskId[project.id]!].page_purpose} /{" "}
                        {briefs[activeBriefTaskId[project.id]!].search_intent}
                      </small>
                      <div className="brief-section">
                        <strong>Outline</strong>
                        <ul>
                          {briefs[activeBriefTaskId[project.id]!].outline.map((heading, index) => (
                            <li key={index}>{heading}</li>
                          ))}
                        </ul>
                      </div>
                      <div className="brief-section">
                        <strong>Entities to include</strong>
                        <p>{briefs[activeBriefTaskId[project.id]!].entities_to_include.join(", ") || "None"}</p>
                      </div>
                      <div className="brief-section">
                        <strong>Answer block suggestions</strong>
                        <ul>
                          {briefs[activeBriefTaskId[project.id]!].answer_block_suggestions.map((item, index) => (
                            <li key={index}>{item}</li>
                          ))}
                        </ul>
                      </div>
                      <div className="brief-section">
                        <strong>Schema recommendations</strong>
                        <p>{briefs[activeBriefTaskId[project.id]!].schema_recommendations.join(", ")}</p>
                      </div>
                      {briefs[activeBriefTaskId[project.id]!].internal_link_suggestions.length ? (
                        <div className="brief-section">
                          <strong>Internal link suggestions</strong>
                          <ul>
                            {briefs[activeBriefTaskId[project.id]!].internal_link_suggestions.map((link) => (
                              <li key={link.url}>
                                {link.url} — {link.reason}
                              </li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                      <div className="brief-section article-generation">
                        <strong>Full Article (OpenAI, E-E-A-T guided)</strong>
                        <button
                          className="brief-button"
                          disabled={articleLoading === activeBriefTaskId[project.id]}
                          onClick={() => handleGenerateArticle(activeBriefTaskId[project.id]!)}
                          type="button"
                        >
                          {articleLoading === activeBriefTaskId[project.id]
                            ? "Generating..."
                            : articles[activeBriefTaskId[project.id]!]
                              ? "Regenerate Article"
                              : "Generate Full Article"}
                        </button>
                        {articleError[activeBriefTaskId[project.id]!] ? (
                          <p className="article-error">{articleError[activeBriefTaskId[project.id]!]}</p>
                        ) : null}
                        {articles[activeBriefTaskId[project.id]!] ? (
                          <div className="generated-article">
                            <div className="section-label">
                              <span>Model: {articles[activeBriefTaskId[project.id]!].model}</span>
                              <span className="brief-actions">
                                <select
                                  value={articles[activeBriefTaskId[project.id]!].status}
                                  onChange={(event) =>
                                    handleUpdateArticleStatus(
                                      activeBriefTaskId[project.id]!,
                                      articles[activeBriefTaskId[project.id]!].id,
                                      event.target.value
                                    )
                                  }
                                >
                                  {ARTICLE_STATUSES.map((status) => (
                                    <option key={status} value={status}>
                                      {ARTICLE_STATUS_LABELS[status]}
                                    </option>
                                  ))}
                                </select>
                                <a
                                  className="brief-export"
                                  href={`/api/tasks/${activeBriefTaskId[project.id]}/article.md`}
                                >
                                  Export Markdown
                                </a>
                              </span>
                            </div>
                            {articles[activeBriefTaskId[project.id]!].meta_title ? (
                              <div className="meta-tags">
                                <p>
                                  <strong>Meta title:</strong> {articles[activeBriefTaskId[project.id]!].meta_title}{" "}
                                  <small>({articles[activeBriefTaskId[project.id]!].meta_title.length} chars)</small>
                                </p>
                                <p>
                                  <strong>Meta description:</strong>{" "}
                                  {articles[activeBriefTaskId[project.id]!].meta_description}{" "}
                                  <small>
                                    ({articles[activeBriefTaskId[project.id]!].meta_description.length} chars)
                                  </small>
                                </p>
                              </div>
                            ) : null}
                            <pre className="article-text">
                              {articles[activeBriefTaskId[project.id]!].article_markdown}
                            </pre>
                            {articles[activeBriefTaskId[project.id]!].schema_markup ? (
                              <details className="schema-markup">
                                <summary>Schema markup (paste into page &lt;head&gt;)</summary>
                                <pre className="article-text">
                                  {articles[activeBriefTaskId[project.id]!].schema_markup}
                                </pre>
                              </details>
                            ) : null}
                          </div>
                        ) : null}
                      </div>
                    </div>
                  ) : null}
                    </>
                  ) : null}
                  {showGraph && graphs[project.id] ? (
                    <div className="project-graph">
                      <div className="section-label">
                        <strong>Knowledge Graph</strong>
                        <span className="brief-actions">
                          <a className="brief-export" href={`/api/projects/${project.id}/graph.json`}>
                            Export JSON
                          </a>
                        </span>
                      </div>
                      <div className="graph-filters">
                        {GRAPH_FILTERABLE_TYPES.map((type) => {
                          const currentFilter = graphFilterFor(graphTypeFilters, project.id);
                          return (
                            <label key={type}>
                              <input
                                checked={currentFilter[type]}
                                onChange={(event) =>
                                  setGraphTypeFilters((current) => ({
                                    ...current,
                                    [project.id]: { ...graphFilterFor(current, project.id), [type]: event.target.checked }
                                  }))
                                }
                                type="checkbox"
                              />
                              {GRAPH_FILTER_LABELS[type]}
                            </label>
                          );
                        })}
                      </div>
                      {(() => {
                        const graph = filterGraph(graphs[project.id]!, graphFilterFor(graphTypeFilters, project.id));
                        const positions = computeGraphLayout(graph);
                        const selectedId = selectedGraphNodeId[project.id] ?? null;
                        const selectedNode = graph.nodes.find((node) => node.id === selectedId) ?? null;
                        const connectedEdges = selectedId
                          ? graph.edges.filter((edge) => edge.source === selectedId || edge.target === selectedId)
                          : [];
                        const nodeById = new Map(graph.nodes.map((node) => [node.id, node]));
                        return (
                          <>
                            <svg className="graph-canvas" viewBox="0 0 720 720">
                              {graph.edges.map((edge, index) => {
                                const source = positions[edge.source];
                                const target = positions[edge.target];
                                if (!source || !target) return null;
                                return (
                                  <line
                                    className="graph-edge"
                                    data-type={edge.type}
                                    key={index}
                                    x1={source.x}
                                    y1={source.y}
                                    x2={target.x}
                                    y2={target.y}
                                  />
                                );
                              })}
                              {graph.nodes.map((node) => {
                                const position = positions[node.id];
                                if (!position) return null;
                                const radius = node.type === "project" ? 16 : node.type === "task" ? 7 : 11;
                                return (
                                  <g
                                    className="graph-node-group"
                                    key={node.id}
                                    onClick={() =>
                                      setSelectedGraphNodeId((current) => ({ ...current, [project.id]: node.id }))
                                    }
                                  >
                                    <circle
                                      cx={position.x}
                                      cy={position.y}
                                      data-selected={node.id === selectedId}
                                      data-type={node.type}
                                      r={radius}
                                    />
                                    <text className="graph-node-label" x={position.x} y={position.y + radius + 11}>
                                      {node.label.length > 22 ? `${node.label.slice(0, 22)}...` : node.label}
                                    </text>
                                  </g>
                                );
                              })}
                            </svg>
                            {selectedNode ? (
                              <div className="graph-detail">
                                <strong>{selectedNode.label}</strong>
                                <small>
                                  {selectedNode.type}
                                  {selectedNode.status ? ` · ${selectedNode.status}` : ""}
                                  {selectedNode.impact ? ` · ${selectedNode.impact} impact` : ""}
                                </small>
                                <ul>
                                  {connectedEdges.map((edge, index) => {
                                    const otherId = edge.source === selectedId ? edge.target : edge.source;
                                    const otherNode = nodeById.get(otherId);
                                    const direction = edge.source === selectedId ? "→" : "←";
                                    return (
                                      <li key={index}>
                                        {edge.type} {direction} {otherNode ? otherNode.label : otherId}
                                      </li>
                                    );
                                  })}
                                </ul>
                              </div>
                            ) : (
                              <p className="empty-state">Click a node to inspect its relationships.</p>
                            )}
                          </>
                        );
                      })()}
                    </div>
                  ) : showGraph ? (
                    <p className="empty-state">No graph data yet - add project details or run a crawl.</p>
                  ) : null}
                  {showReports && reports[project.id] ? (
                    <div className="project-report">
                      <div className="section-label">
                        <strong>Project Report</strong>
                        <span className="brief-actions">
                          <a
                            className="brief-export"
                            href={`/api/projects/${project.id}/report.html`}
                            rel="noreferrer"
                            target="_blank"
                          >
                            View HTML Report
                          </a>
                          <a className="brief-export" href={`/api/projects/${project.id}/report.md`}>
                            Export Markdown
                          </a>
                          <a className="brief-export" href={`/api/projects/${project.id}/llms.txt`}>
                            Export llms.txt
                          </a>
                        </span>
                      </div>
                      {reports[project.id]!.has_crawl_data ? (
                        <>
                          <p className="report-line">
                            Crawl run #{reports[project.id]!.crawl_run_id} · Score{" "}
                            {reports[project.id]!.audit_summary!.overall_score} (Grade{" "}
                            {reports[project.id]!.audit_summary!.grade})
                          </p>
                          <div className="report-section">
                            <strong>Task Board</strong>
                            <p>
                              Backlog {reports[project.id]!.task_status_counts.backlog} · In Progress{" "}
                              {reports[project.id]!.task_status_counts.in_progress} · Done{" "}
                              {reports[project.id]!.task_status_counts.done}
                            </p>
                          </div>
                          <div className="report-section">
                            <strong>Top Opportunities</strong>
                            <ul>
                              {reports[project.id]!.top_opportunities.slice(0, 5).map((opportunity, index) => (
                                <li key={index}>
                                  {opportunity.title} — {opportunity.impact} impact / {opportunity.effort} effort
                                </li>
                              ))}
                            </ul>
                          </div>
                          <div className="report-section">
                            <strong>30-Day Plan</strong>
                            <ul>
                              {reports[project.id]!.execution_plan_weeks.map((week) => (
                                <li key={week.week}>
                                  Week {week.week} (day {week.start_day}-{week.end_day}): {week.task_count} task(s)
                                </li>
                              ))}
                            </ul>
                          </div>
                        </>
                      ) : (
                        <p className="empty-state">No crawl has been run yet. Run a crawl to generate a full report.</p>
                      )}
                    </div>
                  ) : showReports ? (
                    <p className="empty-state">No report data yet.</p>
                  ) : null}
                  {showContent ? (
                    <div className="generated-content">
                      <div className="section-label">
                        <strong>Generated Content</strong>
                        <span>{(tasks[project.id] ?? []).filter((task) => articles[task.id]).length}</span>
                      </div>
                      {(tasks[project.id] ?? []).filter((task) => articles[task.id]).length ? (
                        (tasks[project.id] ?? [])
                          .filter((task) => articles[task.id])
                          .map((task) => {
                            const article = articles[task.id];
                            const expandKey = `article-${task.id}`;
                            return (
                              <article className="content-card" key={task.id}>
                                <div className="section-label">
                                  <strong>{article.meta_title || task.title}</strong>
                                  <span className="brief-actions">
                                    <select
                                      value={article.status}
                                      onChange={(event) =>
                                        handleUpdateArticleStatus(task.id, article.id, event.target.value)
                                      }
                                    >
                                      {ARTICLE_STATUSES.map((status) => (
                                        <option key={status} value={status}>
                                          {ARTICLE_STATUS_LABELS[status]}
                                        </option>
                                      ))}
                                    </select>
                                    <a className="brief-export" href={`/api/tasks/${task.id}/article.md`}>
                                      Export Markdown
                                    </a>
                                  </span>
                                </div>
                                {article.meta_title ? (
                                  <div className="meta-tags">
                                    <p>
                                      <strong>Meta title:</strong> {article.meta_title}{" "}
                                      <small>({article.meta_title.length} chars)</small>
                                    </p>
                                    <p>
                                      <strong>Meta description:</strong> {article.meta_description}{" "}
                                      <small>({article.meta_description.length} chars)</small>
                                    </p>
                                  </div>
                                ) : null}
                                <button
                                  className="more-link"
                                  onClick={() => toggleSection(expandKey)}
                                  type="button"
                                >
                                  {expandedSections[expandKey] ? "Hide full article" : "View full article"}
                                </button>
                                {expandedSections[expandKey] ? (
                                  <div className="generated-article">
                                    <pre className="article-text">{article.article_markdown}</pre>
                                    {article.schema_markup ? (
                                      <details className="schema-markup">
                                        <summary>Schema markup (paste into page &lt;head&gt;)</summary>
                                        <pre className="article-text">{article.schema_markup}</pre>
                                      </details>
                                    ) : null}
                                  </div>
                                ) : null}
                              </article>
                            );
                          })
                      ) : (
                        <p className="empty-state">
                          No content generated yet for this project - generate a brief and article from a task
                          on the Opportunities tab.
                        </p>
                      )}
                    </div>
                  ) : null}
                  {showAudit ? (
                    <>
                  {crawlPages[project.id]?.length ? (
                    <div className="page-inventory">
                      <div className="section-label">
                        <strong>Page Inventory</strong>
                        <span>{crawlPages[project.id].length}</span>
                      </div>
                      {crawlPages[project.id].slice(0, 5).map((page) => (
                        <div className="page-row" key={page.id}>
                          <span>{page.status_code ?? "skip"}</span>
                          <div>
                            <strong>{page.title || page.final_url || page.requested_url}</strong>
                            <small>
                              {page.final_url || page.requested_url} · depth {page.depth} ·{" "}
                              {page.word_count} words
                            </small>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : null}
                    </>
                  ) : null}
                </article>
                );
              })}
            </div>
          </div>
        </section>
          </>
        )}
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
