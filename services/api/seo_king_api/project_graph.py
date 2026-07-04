from .content_analysis import load_json
from .content_brief import extract_topic
from .database import split_lines


def node_id(node_type: str, key: str) -> str:
    return f"{node_type}:{key}"


def build_project_graph(connection, project_id: int) -> dict | None:
    project = connection.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if project is None:
        return None

    latest_run = connection.execute(
        "SELECT * FROM crawl_runs WHERE project_id = ? ORDER BY started_at DESC, id DESC LIMIT 1",
        (project_id,),
    ).fetchone()

    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    project_node_id = node_id("project", str(project_id))
    nodes[project_node_id] = {"id": project_node_id, "type": "project", "label": project["name"]}

    def ensure_topic(label: str) -> str:
        topic_key = node_id("topic", label.lower())
        if topic_key not in nodes:
            nodes[topic_key] = {"id": topic_key, "type": "topic", "label": label}
            edges.append({"source": project_node_id, "target": topic_key, "type": "declares"})
        return topic_key

    for service in split_lines(project["services"]):
        ensure_topic(service)
    for location in split_lines(project["target_locations"]):
        ensure_topic(location)

    if latest_run is not None:
        crawl_run_id = latest_run["id"]

        pages = connection.execute(
            "SELECT * FROM crawl_pages WHERE crawl_run_id = ? AND skip_reason = '' AND error = ''",
            (crawl_run_id,),
        ).fetchall()
        page_url_to_node: dict[str, str] = {}
        for page in pages:
            url = page["final_url"] or page["requested_url"]
            if not url:
                continue
            page_key = node_id("page", url)
            page_url_to_node[url] = page_key
            nodes[page_key] = {"id": page_key, "type": "page", "label": page["title"] or url, "url": url}
            edges.append({"source": project_node_id, "target": page_key, "type": "belongs_to"})

        entity_rows = connection.execute(
            "SELECT * FROM page_entity_analysis WHERE crawl_run_id = ?",
            (crawl_run_id,),
        ).fetchall()
        for row in entity_rows:
            page_key = page_url_to_node.get(row["url"])
            if page_key is None:
                continue
            matched = load_json(row["matched_services_json"], []) + load_json(row["matched_locations_json"], [])
            for term in matched:
                topic_key = ensure_topic(term)
                edges.append({"source": page_key, "target": topic_key, "type": "covers"})

        content_rows = connection.execute(
            "SELECT * FROM page_content_analysis WHERE crawl_run_id = ?",
            (crawl_run_id,),
        ).fetchall()
        for row in content_rows:
            page_key = page_url_to_node.get(row["url"])
            if page_key is None or not row["primary_topic"]:
                continue
            topic_key = ensure_topic(row["primary_topic"])
            edges.append({"source": page_key, "target": topic_key, "type": "covers"})

        links = connection.execute(
            "SELECT * FROM crawl_links WHERE crawl_run_id = ? AND link_type = 'internal'",
            (crawl_run_id,),
        ).fetchall()
        seen_link_pairs = set()
        for link in links:
            source_key = page_url_to_node.get(link["source_url"])
            target_key = page_url_to_node.get(link["target_url"])
            if not source_key or not target_key or source_key == target_key:
                continue
            pair = (source_key, target_key)
            if pair in seen_link_pairs:
                continue
            seen_link_pairs.add(pair)
            edges.append({"source": source_key, "target": target_key, "type": "links_to"})

        task_rows = connection.execute(
            "SELECT * FROM opportunity_tasks WHERE project_id = ?",
            (project_id,),
        ).fetchall()
        for task in task_rows:
            task_key = node_id("task", str(task["id"]))
            nodes[task_key] = {
                "id": task_key,
                "type": "task",
                "label": task["title"],
                "status": task["status"],
                "impact": task["impact"],
            }
            if task["target_url"] and task["target_url"] in page_url_to_node:
                edges.append({"source": task_key, "target": page_url_to_node[task["target_url"]], "type": "targets"})
            else:
                topic, _ = extract_topic(task["title"])
                topic_key = node_id("topic", topic.lower())
                if topic_key in nodes:
                    edges.append({"source": task_key, "target": topic_key, "type": "targets"})

    seen_edges = set()
    unique_edges = []
    for edge in edges:
        key = (edge["source"], edge["target"], edge["type"])
        if key in seen_edges:
            continue
        seen_edges.add(key)
        unique_edges.append(edge)

    return {
        "project_id": project_id,
        "nodes": list(nodes.values()),
        "edges": unique_edges,
    }
