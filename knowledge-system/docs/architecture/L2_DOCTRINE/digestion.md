# L2 — Digestion (Knowledge System Adaptation)

> **Status**: APPROVED (2026-04-15).

## Responsibility
Digestion owns the transformation pipeline. In the Knowledge System:
- The digest skill (prompts/digest.md) compiles raw → summary → concept → topic.
- Myco's `myco reflect` promotes raw notes in `notes/raw/` to `notes/integrated/`.
- `myco digest` promotes single notes.
- `myco distill` creates doctrine from integrated notes.
- `myco output` exports knowledge as blog, summary, or report.

## Pipeline Mapping
```
Knowledge System:  raw/ → literature/ → concepts/ → topics/
Myco Pipeline:     notes/raw/ → notes/integrated/ → notes/distilled/
```
Both pipelines coexist. The KS pipeline is human-oriented (Obsidian),
the Myco pipeline is agent-oriented (MCP).
