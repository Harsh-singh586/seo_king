## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).

## Decision log

Every meaningful step or decision taken on this project (by Claude or anyone else) gets appended to `docs/DECISION_LOG.md`, timestamped, using the format documented at the top of that file. This is the mechanism for making steps/decisions graphify-queryable: graphify only extracts what's written to disk, so writing it here first is what makes it show up in the knowledge graph on the next `graphify update .`.

- Append (never rewrite existing entries) after finishing a non-trivial task, making an architectural or tooling decision, or fixing something non-obvious.
- Use `date "+%Y-%m-%d %H:%M %Z"` for the timestamp.
- Skip trivial/mechanical edits (typo fixes, formatting) — this is a decision log, not a commit log.
