# L2 — Ingestion (Knowledge System Adaptation)

> **Status**: APPROVED (2026-04-15).

## Responsibility
Ingestion owns the intake surface. In the Knowledge System context:
- Raw materials from the web are ingested into `raw/` via the ingest skill.
- Myco's `myco eat` captures agent observations into `notes/raw/`.
- `myco hunger` reports what the substrate needs.
- `myco sense` searches across all knowledge layers.
- `myco forage` lists ingestible files.
- `myco seed` imports seed knowledge packs for cold-start.

## Knowledge System Specifics
- Raw files follow `raw-schema.md` with full frontmatter.
- Deduplication checks against existing raw/ files.
- The ingest skill (prompts/ingest.md) handles web content cleaning.
