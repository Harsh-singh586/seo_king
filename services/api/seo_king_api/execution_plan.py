from .opportunities import analyze_opportunities_for_run

TOTAL_DAYS = 30
DAYS_PER_WEEK = 7
# Heuristic duration estimate per effort tier, used only to sequence the plan.
EFFORT_DURATION_DAYS = {"low": 1, "medium": 3, "high": 7}


def week_for_day(day: int) -> int:
    return ((day - 1) // DAYS_PER_WEEK) + 1


def build_plan(opportunities: list[dict]) -> dict:
    total_weeks = (TOTAL_DAYS + DAYS_PER_WEEK - 1) // DAYS_PER_WEEK
    weeks = [
        {
            "week": week_number,
            "start_day": (week_number - 1) * DAYS_PER_WEEK + 1,
            "end_day": min(week_number * DAYS_PER_WEEK, TOTAL_DAYS),
            "opportunities": [],
        }
        for week_number in range(1, total_weeks + 1)
    ]

    unscheduled = []
    day_cursor = 1
    for opportunity in opportunities:
        duration = EFFORT_DURATION_DAYS.get(opportunity["effort"], 3)
        if day_cursor > TOTAL_DAYS:
            unscheduled.append(opportunity)
            continue
        week_number = week_for_day(day_cursor)
        scheduled = dict(opportunity)
        scheduled["start_day"] = day_cursor
        weeks[week_number - 1]["opportunities"].append(scheduled)
        day_cursor += duration

    scheduled_count = sum(len(week["opportunities"]) for week in weeks)
    evidence = [
        f"{len(opportunities)} opportunity/opportunities considered.",
        f"{scheduled_count} scheduled within the 30-day window.",
        f"{len(unscheduled)} opportunity/opportunities did not fit within 30 days.",
    ]

    recommendations = []
    if not opportunities:
        recommendations.append("No opportunities found for the latest crawl - run a crawl to generate a plan.")
    elif unscheduled:
        recommendations.append(
            f"{len(unscheduled)} lower-priority opportunity/opportunities fell outside the 30-day "
            "window - revisit after this plan completes."
        )
    else:
        recommendations.append("This plan covers all current opportunities within 30 days.")

    return {
        "weeks": weeks,
        "unscheduled": unscheduled,
        "evidence": evidence,
        "recommendations": recommendations,
    }


def analyze_execution_plan_for_run(connection, crawl_run_id: int) -> dict | None:
    crawl_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE id = ?",
        (crawl_run_id,),
    ).fetchone()
    if crawl_run is None:
        return None

    opportunities = analyze_opportunities_for_run(connection, crawl_run_id)
    plan = build_plan(opportunities)
    plan["project_id"] = crawl_run["project_id"]
    plan["crawl_run_id"] = crawl_run_id
    return plan


def analyze_execution_plan_for_project(connection, project_id: int) -> dict | None:
    latest_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    if latest_run is None:
        return None
    return analyze_execution_plan_for_run(connection, latest_run["id"])
