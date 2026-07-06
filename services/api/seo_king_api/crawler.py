from collections import deque
from dataclasses import dataclass, field
from html.parser import HTMLParser
import json
import re
import time
from typing import Iterable
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import httpx


USER_AGENT = "SEO King Local Crawler/0.1"
TRACKING_PARAMS = {"fbclid", "gclid", "gbraid", "wbraid", "msclkid"}
SKIP_EXTENSIONS = {
    ".7z",
    ".avi",
    ".css",
    ".csv",
    ".doc",
    ".docx",
    ".gif",
    ".gz",
    ".ico",
    ".jpeg",
    ".jpg",
    ".js",
    ".json",
    ".mp3",
    ".mp4",
    ".pdf",
    ".png",
    ".ppt",
    ".pptx",
    ".rar",
    ".svg",
    ".webp",
    ".xls",
    ".xlsx",
    ".xml",
    ".zip",
}
SKIP_PATH_PARTS = {
    "account",
    "admin",
    "cart",
    "checkout",
    "login",
    "logout",
    "search",
    "signin",
    "signup",
    "wp-admin",
}
# Common SPA framework mount points. A page whose body is essentially just one
# of these plus bundled scripts and very little extracted text is a strong
# signal that content is rendered client-side rather than actually thin.
JS_MOUNT_IDS = {"root", "app", "app-root", "__next", "___next", "___gatsby", "__nuxt"}


@dataclass
class ExtractedPage:
    title: str = ""
    meta_description: str = ""
    canonical_url: str = ""
    meta_robots: str = ""
    headings: list[dict[str, str]] = field(default_factory=list)
    links: list[dict[str, str]] = field(default_factory=list)
    image_alt_text: list[str] = field(default_factory=list)
    image_count: int = 0
    images_missing_alt_count: int = 0
    json_ld: list[dict] = field(default_factory=list)
    open_graph: dict[str, str] = field(default_factory=dict)
    extracted_text: str = ""
    word_count: int = 0
    js_mount_point: str = ""
    script_tag_count: int = 0


class SeoHtmlParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts: list[str] = []
        self.current_heading: str | None = None
        self.current_anchor: dict[str, str] | None = None
        self.current_script_type = ""
        self.current_script_parts: list[str] = []
        self.skip_text_depth = 0
        self.body_text_parts: list[str] = []
        self.page = ExtractedPage()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_map = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()

        if tag in {"script", "style", "noscript"}:
            self.skip_text_depth += 1

        element_id = attrs_map.get("id", "").lower()
        if not self.page.js_mount_point and element_id in JS_MOUNT_IDS:
            self.page.js_mount_point = element_id

        if tag == "title":
            self.current_heading = "title"
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.current_heading = tag
        elif tag == "meta":
            name = attrs_map.get("name", "").lower()
            prop = attrs_map.get("property", "").lower()
            content = attrs_map.get("content", "").strip()
            if name == "description":
                self.page.meta_description = content
            elif name == "robots":
                self.page.meta_robots = content
            elif prop.startswith("og:") and content:
                self.page.open_graph[prop] = content
        elif tag == "link":
            rel = attrs_map.get("rel", "").lower()
            href = attrs_map.get("href", "").strip()
            if "canonical" in rel and href:
                self.page.canonical_url = normalize_url(urljoin(self.base_url, href))
        elif tag == "a":
            href = attrs_map.get("href", "").strip()
            if href:
                self.current_anchor = {
                    "href": normalize_url(urljoin(self.base_url, href)),
                    "text": "",
                    "rel": attrs_map.get("rel", ""),
                }
        elif tag == "img":
            self.page.image_count += 1
            alt = attrs_map.get("alt", "").strip()
            if alt:
                self.page.image_alt_text.append(alt)
            else:
                self.page.images_missing_alt_count += 1
        elif tag == "script":
            self.current_script_type = attrs_map.get("type", "").lower()
            if self.current_script_type == "application/ld+json":
                self.current_script_parts = []
            elif attrs_map.get("src", "").strip():
                self.page.script_tag_count += 1

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title":
            self.current_heading = None
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.current_heading = None
        elif tag == "a" and self.current_anchor:
            self.current_anchor["text"] = clean_text(self.current_anchor["text"])
            self.page.links.append(self.current_anchor)
            self.current_anchor = None
        elif tag == "script":
            if self.current_script_type == "application/ld+json":
                script = clean_text(" ".join(self.current_script_parts))
                if script:
                    self.page.json_ld.extend(parse_json_ld_block(script))
            self.current_script_type = ""
            self.current_script_parts = []

        if tag in {"script", "style", "noscript"} and self.skip_text_depth:
            self.skip_text_depth -= 1

    def handle_data(self, data: str) -> None:
        text = clean_text(data)
        if not text:
            return

        if self.current_script_type == "application/ld+json":
            self.current_script_parts.append(data)
            return

        if self.current_heading == "title":
            self.title_parts.append(text)
        elif self.current_heading and self.current_heading != "title":
            self.page.headings.append({"level": self.current_heading, "text": text})

        if self.current_anchor:
            self.current_anchor["text"] = f"{self.current_anchor['text']} {text}".strip()

        if self.skip_text_depth == 0:
            self.body_text_parts.append(text)

    def result(self) -> ExtractedPage:
        self.page.title = clean_text(" ".join(self.title_parts))
        self.page.extracted_text = clean_text(" ".join(self.body_text_parts))
        self.page.word_count = len(re.findall(r"\b\w+\b", self.page.extracted_text))
        return self.page


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def parse_json_ld_block(raw: str) -> list[dict]:
    # A single <script type="application/ld+json"> tag's body can be one
    # object, an array of objects, or one object wrapping several typed
    # entities under "@graph" (e.g. Service + BreadcrumbList + FAQPage all
    # sharing one script tag) - callers checking a flat list of dicts for
    # "@type" need every one of these shapes flattened to that same shape,
    # or entities nested under @graph are silently invisible to them.
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return []

    items = parsed if isinstance(parsed, list) else [parsed]
    flattened: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        graph = item.get("@graph")
        if isinstance(graph, list):
            flattened.extend(entry for entry in graph if isinstance(entry, dict))
        else:
            flattened.append(item)
    return flattened


def normalize_start_url(value: str) -> str:
    if not value.startswith(("http://", "https://")):
        value = f"https://{value}"
    return normalize_url(value)


def normalize_url(value: str) -> str:
    parsed = urlparse(value)
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    if netloc.endswith(":80") and scheme == "http":
        netloc = netloc[:-3]
    if netloc.endswith(":443") and scheme == "https":
        netloc = netloc[:-4]
    path = re.sub(r"/{2,}", "/", parsed.path or "/")
    query_pairs = [
        (key, val)
        for key, val in parse_qsl(parsed.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in TRACKING_PARAMS
    ]
    query = urlencode(query_pairs, doseq=True)
    return urlunparse((scheme, netloc, path, "", query, ""))


def should_skip_url(url: str, root_host: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return "unsupported scheme"
    if parsed.hostname != root_host:
        return "outside domain"
    lowered_path = parsed.path.lower()
    if any(lowered_path.endswith(extension) for extension in SKIP_EXTENSIONS):
        return "non-html asset"
    parts = {part for part in lowered_path.split("/") if part}
    if parts & SKIP_PATH_PARTS:
        return "excluded path"
    return ""


def classify_links(links: Iterable[dict[str, str]], root_host: str) -> tuple[list[str], list[str]]:
    internal: list[str] = []
    external: list[str] = []
    for link in links:
        href = link.get("href", "")
        host = urlparse(href).hostname
        if not href or not host:
            continue
        if host == root_host:
            internal.append(href)
        else:
            external.append(href)
    return sorted(set(internal)), sorted(set(external))


def fetch_robots(client: httpx.Client, start_url: str) -> RobotFileParser | None:
    parsed = urlparse(start_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    parser = RobotFileParser()
    parser.set_url(robots_url)
    try:
        response = client.get(robots_url)
        if response.status_code >= 500:
            return None
        parser.parse(response.text.splitlines())
        return parser
    except httpx.HTTPError:
        return None


def create_run(connection, project_id: int, max_pages: int, max_depth: int) -> int:
    cursor = connection.execute(
        """
        INSERT INTO crawl_runs (project_id, status, max_pages, max_depth)
        VALUES (?, 'running', ?, ?)
        """,
        (project_id, max_pages, max_depth),
    )
    connection.commit()
    return int(cursor.lastrowid)


def save_page(connection, crawl_run_id: int, page: dict) -> int:
    cursor = connection.execute(
        """
        INSERT INTO crawl_pages (
          crawl_run_id,
          requested_url,
          final_url,
          status_code,
          content_type,
          fetch_duration_ms,
          depth,
          title,
          meta_description,
          canonical_url,
          meta_robots,
          x_robots_tag,
          headings_json,
          internal_links_json,
          external_links_json,
          image_alt_text_json,
          image_count,
          images_missing_alt_count,
          json_ld_json,
          open_graph_json,
          extracted_text,
          word_count,
          js_mount_point,
          script_tag_count,
          error,
          skip_reason
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            crawl_run_id,
            page["requested_url"],
            page.get("final_url", ""),
            page.get("status_code"),
            page.get("content_type", ""),
            page.get("fetch_duration_ms", 0),
            page.get("depth", 0),
            page.get("title", ""),
            page.get("meta_description", ""),
            page.get("canonical_url", ""),
            page.get("meta_robots", ""),
            page.get("x_robots_tag", ""),
            json.dumps(page.get("headings", [])),
            json.dumps(page.get("internal_links", [])),
            json.dumps(page.get("external_links", [])),
            json.dumps(page.get("image_alt_text", [])),
            page.get("image_count", 0),
            page.get("images_missing_alt_count", 0),
            json.dumps(page.get("json_ld", [])),
            json.dumps(page.get("open_graph", {})),
            page.get("extracted_text", ""),
            page.get("word_count", 0),
            page.get("js_mount_point", ""),
            page.get("script_tag_count", 0),
            page.get("error", ""),
            page.get("skip_reason", ""),
        ),
    )
    return int(cursor.lastrowid)


def save_links(connection, crawl_run_id: int, source_url: str, links: Iterable[dict[str, str]], root_host: str, queued: set[str]) -> None:
    rows = []
    for link in links:
        target = link.get("href", "")
        if not target:
            continue
        link_type = "internal" if urlparse(target).hostname == root_host else "external"
        rows.append((crawl_run_id, source_url, target, link.get("text", ""), link_type, link.get("rel", ""), 1 if target in queued else 0))
    connection.executemany(
        """
        INSERT INTO crawl_links (
          crawl_run_id,
          source_url,
          target_url,
          anchor_text,
          link_type,
          rel,
          queued
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )


def run_crawl(connection, project_id: int, start_url: str, max_pages: int, max_depth: int) -> int:
    start_url = normalize_start_url(start_url)
    root_host = urlparse(start_url).hostname or ""
    crawl_run_id = create_run(connection, project_id, max_pages, max_depth)
    queue: deque[tuple[str, int]] = deque([(start_url, 0)])
    seen = {start_url}
    fetched = 0
    skipped = 0
    errored = 0

    with httpx.Client(
        follow_redirects=True,
        timeout=15,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        robots = fetch_robots(client, start_url)

        while queue and fetched < max_pages:
            requested_url, depth = queue.popleft()
            skip_reason = should_skip_url(requested_url, root_host)
            if robots and not robots.can_fetch(USER_AGENT, requested_url):
                skip_reason = "blocked by robots.txt"
            if depth > max_depth:
                skip_reason = "beyond max depth"
            if skip_reason:
                skipped += 1
                save_page(
                    connection,
                    crawl_run_id,
                    {
                        "requested_url": requested_url,
                        "depth": depth,
                        "skip_reason": skip_reason,
                    },
                )
                continue

            started = time.perf_counter()
            try:
                response = client.get(requested_url)
                duration_ms = int((time.perf_counter() - started) * 1000)
                final_url = normalize_url(str(response.url))
                content_type = response.headers.get("content-type", "")
                x_robots_tag = response.headers.get("x-robots-tag", "")
                is_html = "text/html" in content_type.lower()
                page_data = {
                    "requested_url": requested_url,
                    "final_url": final_url,
                    "status_code": response.status_code,
                    "content_type": content_type,
                    "fetch_duration_ms": duration_ms,
                    "depth": depth,
                    "x_robots_tag": x_robots_tag,
                }

                queued_targets: set[str] = set()
                if is_html and response.status_code < 400:
                    parser = SeoHtmlParser(final_url)
                    parser.feed(response.text)
                    extracted = parser.result()
                    internal_links, external_links = classify_links(extracted.links, root_host)
                    for link in internal_links:
                        if len(seen) >= max_pages:
                            break
                        if link not in seen and not should_skip_url(link, root_host) and depth + 1 <= max_depth:
                            queue.append((link, depth + 1))
                            seen.add(link)
                            queued_targets.add(link)
                    page_data.update(
                        {
                            "title": extracted.title,
                            "meta_description": extracted.meta_description,
                            "canonical_url": extracted.canonical_url,
                            "meta_robots": extracted.meta_robots,
                            "headings": extracted.headings,
                            "internal_links": internal_links,
                            "external_links": external_links,
                            "image_alt_text": extracted.image_alt_text,
                            "image_count": extracted.image_count,
                            "images_missing_alt_count": extracted.images_missing_alt_count,
                            "json_ld": extracted.json_ld,
                            "open_graph": extracted.open_graph,
                            "extracted_text": extracted.extracted_text,
                            "word_count": extracted.word_count,
                            "js_mount_point": extracted.js_mount_point,
                            "script_tag_count": extracted.script_tag_count,
                        }
                    )
                    save_links(connection, crawl_run_id, final_url, extracted.links, root_host, queued_targets)
                elif not is_html:
                    page_data["skip_reason"] = "non-html response"

                fetched += 1
                save_page(connection, crawl_run_id, page_data)
            except httpx.HTTPError as exc:
                errored += 1
                save_page(
                    connection,
                    crawl_run_id,
                    {
                        "requested_url": requested_url,
                        "depth": depth,
                        "error": str(exc),
                    },
                )

    connection.execute(
        """
        UPDATE crawl_runs
        SET status = 'completed',
            pages_discovered = ?,
            pages_fetched = ?,
            pages_skipped = ?,
            pages_errored = ?,
            finished_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (len(seen), fetched, skipped, errored, crawl_run_id),
    )
    connection.commit()
    return crawl_run_id
