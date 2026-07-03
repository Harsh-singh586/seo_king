from .opportunities import analyze_opportunities_for_run

TASK_STATUSES = ("backlog", "in_progress", "done")
STATUS_RANK = {"backlog": 0, "in_progress": 1, "done": 2}
IMPACT_RANK = {"high": 0, "medium": 1, "low": 2}
EFFORT_RANK = {"low": 0, "medium": 1, "high": 2}


def task_key(opportunity: dict) -> tuple[str, str, str]:
    return (opportunity["source_finding_type"], opportunity["target_url"], opportunity["title"])


def task_key_from_row(row) -> tuple[str, str, str]:
    return (row["source_finding_type"], row["target_url"], row["title"])


def sync_opportunity_tasks(connection, project_id: int, crawl_run_id: int, opportunities: list[dict]) -> None:
    existing_rows = connection.execute(
        "SELECT * FROM opportunity_tasks WHERE project_id = ?",
        (project_id,),
    ).fetchall()
    existing_by_key = {task_key_from_row(row): row for row in existing_rows}
    seen_keys = set()

    for opportunity in opportunities:
        key = task_key(opportunity)
        seen_keys.add(key)
        existing_row = existing_by_key.get(key)
        if existing_row is not None:
            connection.execute(
                """
                UPDATE opportunity_tasks
                SET crawl_run_id = ?, category = ?, impact = ?, effort = ?, evidence = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    crawl_run_id,
                    opportunity["category"],
                    opportunity["impact"],
                    opportunity["effort"],
                    opportunity["evidence"],
                    existing_row["id"],
                ),
            )
        else:
            connection.execute(
                """
                INSERT INTO opportunity_tasks (
                  project_id, crawl_run_id, task_type, category, title, impact, effort,
                  evidence, target_url, source_finding_type, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'backlog')
                """,
                (
                    project_id,
                    crawl_run_id,
                    opportunity["task_type"],
                    opportunity["category"],
                    opportunity["title"],
                    opportunity["impact"],
                    opportunity["effort"],
                    opportunity["evidence"],
                    opportunity["target_url"],
                    opportunity["source_finding_type"],
                ),
            )

    # A task no longer surfaced by the latest crawl means its underlying finding
    # or gap is gone - auto-resolve it instead of leaving a stale open task.
    for key, row in existing_by_key.items():
        if key not in seen_keys and row["status"] != "done":
            connection.execute(
                """
                UPDATE opportunity_tasks
                SET status = 'done', evidence = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (f"{row['evidence']} (auto-resolved: no longer detected in the latest crawl)", row["id"]),
            )


def sync_opportunity_tasks_for_run(connection, project_id: int, crawl_run_id: int) -> None:
    opportunities = analyze_opportunities_for_run(connection, crawl_run_id)
    sync_opportunity_tasks(connection, project_id, crawl_run_id, opportunities)


def sort_key(row) -> tuple[int, int, int]:
    return (
        STATUS_RANK.get(row["status"], 0),
        IMPACT_RANK.get(row["impact"], 1),
        EFFORT_RANK.get(row["effort"], 1),
    )


def list_tasks_for_project(connection, project_id: int) -> list:
    rows = connection.execute(
        "SELECT * FROM opportunity_tasks WHERE project_id = ?",
        (project_id,),
    ).fetchall()
    return sorted(rows, key=sort_key)


def update_task_status(connection, task_id: int, status: str):
    if status not in TASK_STATUSES:
        raise ValueError(f"Invalid status: {status}")
    connection.execute(
        "UPDATE opportunity_tasks SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (status, task_id),
    )
    return connection.execute("SELECT * FROM opportunity_tasks WHERE id = ?", (task_id,)).fetchone()
