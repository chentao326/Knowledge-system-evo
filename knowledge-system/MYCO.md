# MYCO.md — Agent Entry Page for Knowledge System Substrate

> Substrate id: `knowledge-system`
> Powered by Myco v0.4.0+ — the cognitive substrate for AI agents.
> This file is the agent-entry page. Read it top to bottom at session start.

## What this substrate is

This is a **Compound Knowledge System** — a Zettelkasten-based knowledge
vault enhanced with Myco's cognitive substrate capabilities. It implements
a four-step closed-loop workflow:

```
摄取 (Ingest) → 消化 (Digest) → 输出 (Output) → 巡检 (Inspect)
```

The substrate is governed by Myco's five root principles documented in
the Myco project. Read those before making governance-shaped decisions.

## Directory Structure

```
knowledge-system/
├── _canon.yaml              Myco SSoT: identity, write-surface, lint policy
├── MYCO.md                  This file — agent entry page
├── raw/                     Raw materials (original sources)
│   └── 2026/04/             Dated subdirectories
├── knowledge/               Knowledge layer (Zettelkasten)
│   ├── permanent/
│   │   ├── concepts/        30 concept cards (atomic notes)
│   │   └── topics/          6 topic pages (synthesized themes)
│   ├── literature/          8 reading summaries
│   ├── fleeting/            Ephemeral notes (scratch pad)
│   └── index/               Master index + MOC
├── outputs/                 Output artifacts
│   ├── article/             Blog posts
│   ├── memo/                Internal memos
│   ├── qa/                  Q&A documents
│   └── social/              Social media content
├── inspection/              Inspection reports
├── schemas/                 Template schemas (5 types)
├── prompts/                 AI prompt templates (4 skills)
├── tools/                   Python CLI tools (ks.py, clients)
├── skills/                  TRAE skill packages
├── notes/                   Myco raw→integrated pipeline
│   ├── raw/                 Myco-ingested raw notes
│   ├── integrated/          Myco-digested structured notes
│   └── distilled/           Myco-distilled doctrine
├── docs/                    Myco architecture docs
│   └── architecture/        L0-L3 contract docs
└── .myco_state/             Myco runtime state
```

## Knowledge System ↔ Myco Mapping

| Knowledge System | Myco Concept | Description |
|-----------------|-------------|-------------|
| `raw/` | Ingestion (摄入) | Raw material intake |
| `knowledge/literature/` | Digestion (消化) | Summarized knowledge |
| `knowledge/permanent/concepts/` | Circulation (循环) | Atomic concept cards |
| `knowledge/permanent/topics/` | Circulation (循环) | Synthesized topic pages |
| `inspection/` | Homeostasis (稳态) | Quality inspection |
| `outputs/` | Output (输出) | External artifacts |
| `schemas/` | Canon (契约) | Structural templates |
| `prompts/` | Doctrine (教义) | Skill definitions |

## Root Principles

1. **Only For Agent** — surfaces are designed for agent consumption.
2. **永恒吞噬** — anything reachable is fair game to ingest.
3. **永恒进化** — the substrate's shape evolves with the work.
4. **永恒迭代** — every session refines prior sessions' output.
5. **万物互联** — cross-references are the default; orphans are dead tissue.

## Canonical Surface

- `_canon.yaml` — single source of truth for this substrate.
- `knowledge/index/index.md` — human-readable knowledge index.
- `knowledge/index/moc-knowledge-system.md` — knowledge map of content.
- `schemas/` — five template schemas (raw, summary, concept, topic, inspection).
- `prompts/` — four skill prompt templates (ingest, digest, output, inspect).

## First Calls

1. `myco hunger` — reports substrate hunger and suggests next actions.
2. `myco health` — outputs structured health dashboard.
3. `myco inspect` — runs full substrate inspection.
4. `myco seed --list` — shows available seed knowledge packs.
5. `myco tour` — interactive getting-started tutorial.

## Session Rituals

**Start**: `myco hunger --execute` (auto-fired by SessionStart hook)
**End**: `myco session-end` (auto-fired by PreCompact hook)

## What NOT to do

- Do not edit `_canon.yaml` fields without understanding the schema.
- Do not create files outside the write_surface without approval.
- Do not treat `integrated` as final — eternal iteration applies.
- Do not break existing Obsidian `[[wikilink]]` references.
