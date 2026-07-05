from pathlib import Path
import sqlite3
from typing import Iterable


SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS projects (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      domain TEXT NOT NULL,
      business_description TEXT NOT NULL DEFAULT '',
      target_locations TEXT NOT NULL DEFAULT '',
      services TEXT NOT NULL DEFAULT '',
      competitors TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS crawl_runs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      project_id INTEGER NOT NULL,
      status TEXT NOT NULL DEFAULT 'pending',
      max_pages INTEGER NOT NULL,
      max_depth INTEGER NOT NULL,
      pages_discovered INTEGER NOT NULL DEFAULT 0,
      pages_fetched INTEGER NOT NULL DEFAULT 0,
      pages_skipped INTEGER NOT NULL DEFAULT 0,
      pages_errored INTEGER NOT NULL DEFAULT 0,
      started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      finished_at TEXT,
      FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS crawl_pages (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      requested_url TEXT NOT NULL,
      final_url TEXT NOT NULL DEFAULT '',
      status_code INTEGER,
      content_type TEXT NOT NULL DEFAULT '',
      fetch_duration_ms INTEGER NOT NULL DEFAULT 0,
      depth INTEGER NOT NULL DEFAULT 0,
      title TEXT NOT NULL DEFAULT '',
      meta_description TEXT NOT NULL DEFAULT '',
      canonical_url TEXT NOT NULL DEFAULT '',
      meta_robots TEXT NOT NULL DEFAULT '',
      x_robots_tag TEXT NOT NULL DEFAULT '',
      headings_json TEXT NOT NULL DEFAULT '[]',
      internal_links_json TEXT NOT NULL DEFAULT '[]',
      external_links_json TEXT NOT NULL DEFAULT '[]',
      image_alt_text_json TEXT NOT NULL DEFAULT '[]',
      json_ld_json TEXT NOT NULL DEFAULT '[]',
      open_graph_json TEXT NOT NULL DEFAULT '{}',
      extracted_text TEXT NOT NULL DEFAULT '',
      word_count INTEGER NOT NULL DEFAULT 0,
      js_mount_point TEXT NOT NULL DEFAULT '',
      script_tag_count INTEGER NOT NULL DEFAULT 0,
      error TEXT NOT NULL DEFAULT '',
      skip_reason TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS crawl_links (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      source_url TEXT NOT NULL,
      target_url TEXT NOT NULL,
      anchor_text TEXT NOT NULL DEFAULT '',
      link_type TEXT NOT NULL,
      rel TEXT NOT NULL DEFAULT '',
      queued INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_findings (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      crawl_page_id INTEGER,
      category TEXT NOT NULL,
      finding_type TEXT NOT NULL,
      severity TEXT NOT NULL,
      url TEXT NOT NULL,
      title TEXT NOT NULL,
      evidence TEXT NOT NULL,
      recommendation TEXT NOT NULL,
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE,
      FOREIGN KEY(crawl_page_id) REFERENCES crawl_pages(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS page_content_analysis (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      crawl_page_id INTEGER NOT NULL,
      url TEXT NOT NULL,
      page_purpose TEXT NOT NULL,
      search_intent TEXT NOT NULL,
      confidence REAL NOT NULL,
      primary_topic TEXT NOT NULL DEFAULT '',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE,
      FOREIGN KEY(crawl_page_id) REFERENCES crawl_pages(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS page_answer_analysis (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      crawl_page_id INTEGER NOT NULL,
      url TEXT NOT NULL,
      answer_score INTEGER NOT NULL,
      answer_grade TEXT NOT NULL,
      direct_answer_present INTEGER NOT NULL DEFAULT 0,
      answer_location TEXT NOT NULL DEFAULT '',
      candidate_answer TEXT NOT NULL DEFAULT '',
      question_headings_json TEXT NOT NULL DEFAULT '[]',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      recommendations_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE,
      FOREIGN KEY(crawl_page_id) REFERENCES crawl_pages(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS page_faq_analysis (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      crawl_page_id INTEGER NOT NULL,
      url TEXT NOT NULL,
      faq_score INTEGER NOT NULL,
      faq_grade TEXT NOT NULL,
      faq_schema_present INTEGER NOT NULL DEFAULT 0,
      question_count INTEGER NOT NULL DEFAULT 0,
      expected_questions_json TEXT NOT NULL DEFAULT '[]',
      covered_questions_json TEXT NOT NULL DEFAULT '[]',
      missing_questions_json TEXT NOT NULL DEFAULT '[]',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      recommendations_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE,
      FOREIGN KEY(crawl_page_id) REFERENCES crawl_pages(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS page_entity_analysis (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      crawl_page_id INTEGER NOT NULL,
      url TEXT NOT NULL,
      entity_score INTEGER NOT NULL,
      entity_grade TEXT NOT NULL,
      primary_entity TEXT NOT NULL DEFAULT '',
      matched_services_json TEXT NOT NULL DEFAULT '[]',
      matched_locations_json TEXT NOT NULL DEFAULT '[]',
      schema_types_json TEXT NOT NULL DEFAULT '[]',
      topic_terms_json TEXT NOT NULL DEFAULT '[]',
      missing_entities_json TEXT NOT NULL DEFAULT '[]',
      evidence_json TEXT NOT NULL DEFAULT '[]',
      recommendations_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE,
      FOREIGN KEY(crawl_page_id) REFERENCES crawl_pages(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS page_evidence_analysis (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      crawl_page_id INTEGER NOT NULL,
      url TEXT NOT NULL,
      evidence_score INTEGER NOT NULL,
      evidence_grade TEXT NOT NULL,
      stat_mentions_json TEXT NOT NULL DEFAULT '[]',
      citation_phrases_json TEXT NOT NULL DEFAULT '[]',
      proof_phrases_json TEXT NOT NULL DEFAULT '[]',
      schema_signals_json TEXT NOT NULL DEFAULT '[]',
      external_link_count INTEGER NOT NULL DEFAULT 0,
      evidence_json TEXT NOT NULL DEFAULT '[]',
      recommendations_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE,
      FOREIGN KEY(crawl_page_id) REFERENCES crawl_pages(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS ai_crawler_access (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      domain TEXT NOT NULL,
      robots_txt_found INTEGER NOT NULL DEFAULT 0,
      oai_searchbot_allowed INTEGER NOT NULL DEFAULT 1,
      gptbot_allowed INTEGER NOT NULL DEFAULT 1,
      chatgpt_user_allowed INTEGER NOT NULL DEFAULT 1,
      evidence_json TEXT NOT NULL DEFAULT '[]',
      recommendations_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS search_bot_access (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      crawl_run_id INTEGER NOT NULL,
      domain TEXT NOT NULL,
      robots_txt_found INTEGER NOT NULL DEFAULT 0,
      googlebot_allowed INTEGER NOT NULL DEFAULT 1,
      google_extended_allowed INTEGER NOT NULL DEFAULT 1,
      bingbot_allowed INTEGER NOT NULL DEFAULT 1,
      evidence_json TEXT NOT NULL DEFAULT '[]',
      recommendations_json TEXT NOT NULL DEFAULT '[]',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS opportunity_tasks (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      project_id INTEGER NOT NULL,
      crawl_run_id INTEGER NOT NULL,
      task_type TEXT NOT NULL,
      category TEXT NOT NULL,
      title TEXT NOT NULL,
      impact TEXT NOT NULL,
      effort TEXT NOT NULL,
      evidence TEXT NOT NULL DEFAULT '',
      target_url TEXT NOT NULL DEFAULT '',
      source_finding_type TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'backlog',
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
      FOREIGN KEY(crawl_run_id) REFERENCES crawl_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS generated_articles (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      task_id INTEGER NOT NULL,
      project_id INTEGER NOT NULL,
      topic TEXT NOT NULL,
      article_markdown TEXT NOT NULL,
      model TEXT NOT NULL,
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(task_id) REFERENCES opportunity_tasks(id) ON DELETE CASCADE,
      FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS gsc_connections (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      project_id INTEGER NOT NULL UNIQUE,
      site_url TEXT NOT NULL,
      refresh_token TEXT NOT NULL,
      access_token TEXT NOT NULL DEFAULT '',
      access_token_expires_at TEXT,
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS gsc_striking_distance_keywords (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      project_id INTEGER NOT NULL,
      query TEXT NOT NULL,
      page TEXT NOT NULL,
      impressions INTEGER NOT NULL DEFAULT 0,
      clicks INTEGER NOT NULL DEFAULT 0,
      position REAL NOT NULL DEFAULT 0,
      ctr REAL NOT NULL DEFAULT 0,
      fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
    )
    """,
)


def connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


MIGRATIONS: tuple[tuple[str, str, str], ...] = (
    ("crawl_pages", "js_mount_point", "TEXT NOT NULL DEFAULT ''"),
    ("crawl_pages", "script_tag_count", "INTEGER NOT NULL DEFAULT 0"),
    # Real, verifiable facts to ground article generation instead of letting
    # the model invent pricing/timeline specifics. Author fields are appended
    # to generated articles as a fixed byline, not LLM-generated, to avoid
    # fabricating credentials.
    ("projects", "verified_facts", "TEXT NOT NULL DEFAULT ''"),
    ("projects", "author_name", "TEXT NOT NULL DEFAULT ''"),
    ("projects", "author_bio", "TEXT NOT NULL DEFAULT ''"),
    ("generated_articles", "meta_title", "TEXT NOT NULL DEFAULT ''"),
    ("generated_articles", "meta_description", "TEXT NOT NULL DEFAULT ''"),
    ("generated_articles", "schema_markup", "TEXT NOT NULL DEFAULT ''"),
    ("generated_articles", "status", "TEXT NOT NULL DEFAULT 'draft'"),
    # Newline-separated audience/vertical names (e.g. "salons", "dental clinics"),
    # same shape as services/target_locations, so topic_research can detect the
    # missing "service tailored to audience" page type (SEO-131).
    ("projects", "target_audiences", "TEXT NOT NULL DEFAULT ''"),
    # image_count/images_missing_alt_count let audit findings report "N of M
    # images missing alt text" - image_alt_text_json alone only ever stored
    # alt text that was actually present, so there was no way to know how many
    # images existed in total or how many were missing it (SEO-48).
    ("crawl_pages", "image_count", "INTEGER NOT NULL DEFAULT 0"),
    ("crawl_pages", "images_missing_alt_count", "INTEGER NOT NULL DEFAULT 0"),
    ("ai_crawler_access", "claudebot_allowed", "INTEGER NOT NULL DEFAULT 1"),
    ("ai_crawler_access", "perplexitybot_allowed", "INTEGER NOT NULL DEFAULT 1"),
)


def initialize_database(database_path: Path) -> None:
    with connect(database_path) as connection:
        for statement in SCHEMA:
            connection.execute(statement)
        for table, column, definition in MIGRATIONS:
            try:
                connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
            except sqlite3.OperationalError:
                pass
        connection.commit()


def row_to_dict(row: sqlite3.Row) -> dict:
    return {key: row[key] for key in row.keys()}


def split_lines(value: str) -> list[str]:
    return [item.strip() for item in value.splitlines() if item.strip()]


def join_lines(values: Iterable[str]) -> str:
    return "\n".join(item.strip() for item in values if item.strip())
