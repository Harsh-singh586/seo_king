from collections import Counter


SEVERITY_PENALTIES = {
    "critical": 12,
    "high": 7,
    "medium": 3,
    "low": 1,
}
SEVERITY_ORDER = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}


def row_value(row, key: str, default=None):
    if isinstance(row, dict):
        return row.get(key, default)
    try:
        return row[key]
    except (IndexError, KeyError):
        return default


def penalty_for(finding) -> int:
    return SEVERITY_PENALTIES.get(row_value(finding, "severity", ""), 1)


def score_from_penalty(penalty: int) -> int:
    return max(0, 100 - penalty)


def grade_for_score(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def severity_counts(findings) -> dict[str, int]:
    counts = Counter(row_value(finding, "severity", "unknown") for finding in findings)
    return {severity: counts.get(severity, 0) for severity in ("critical", "high", "medium", "low")}


def build_evidence_item(finding) -> dict:
    penalty = penalty_for(finding)
    return {
        "category": row_value(finding, "category", "unknown"),
        "severity": row_value(finding, "severity", "unknown"),
        "title": row_value(finding, "title", ""),
        "url": row_value(finding, "url", ""),
        "evidence": row_value(finding, "evidence", ""),
        "penalty": penalty,
    }


def sort_findings_by_impact(findings) -> list:
    return sorted(
        findings,
        key=lambda finding: (
            SEVERITY_ORDER.get(row_value(finding, "severity", ""), 9),
            -penalty_for(finding),
            row_value(finding, "category", ""),
            row_value(finding, "id", 0),
        ),
    )


def category_scores(findings) -> list[dict]:
    grouped: dict[str, list] = {}
    for finding in findings:
        grouped.setdefault(row_value(finding, "category", "unknown"), []).append(finding)

    scores = []
    for category, category_findings in grouped.items():
        penalty = sum(penalty_for(finding) for finding in category_findings)
        score = score_from_penalty(penalty)
        top_evidence = [
            build_evidence_item(finding)
            for finding in sort_findings_by_impact(category_findings)[:3]
        ]
        scores.append(
            {
                "category": category,
                "score": score,
                "grade": grade_for_score(score),
                "finding_count": len(category_findings),
                "penalty": penalty,
                "severity_counts": severity_counts(category_findings),
                "top_evidence": top_evidence,
            }
        )

    return sorted(scores, key=lambda item: (item["score"], item["category"]))


def summarize_audit(crawl_run, findings) -> dict:
    findings = list(findings)
    total_penalty = sum(penalty_for(finding) for finding in findings)
    overall_score = score_from_penalty(total_penalty)
    return {
        "crawl_run_id": row_value(crawl_run, "id"),
        "project_id": row_value(crawl_run, "project_id"),
        "overall_score": overall_score,
        "grade": grade_for_score(overall_score),
        "finding_count": len(findings),
        "penalty": total_penalty,
        "pages_discovered": row_value(crawl_run, "pages_discovered", 0),
        "pages_fetched": row_value(crawl_run, "pages_fetched", 0),
        "pages_skipped": row_value(crawl_run, "pages_skipped", 0),
        "pages_errored": row_value(crawl_run, "pages_errored", 0),
        "severity_counts": severity_counts(findings),
        "category_scores": category_scores(findings),
        "top_evidence": [
            build_evidence_item(finding) for finding in sort_findings_by_impact(findings)[:5]
        ],
    }
