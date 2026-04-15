# L2 — Circulation (Knowledge System Adaptation)

> **Status**: APPROVED (2026-04-15).

## Responsibility
Circulation maintains the knowledge graph. In the Knowledge System:
- Obsidian `[[wikilinks]]` are the primary cross-reference mechanism.
- `myco perfuse` checks graph health (broken links, orphans).
- `myco propagate` publishes knowledge to downstream substrates.
- The knowledge index (`knowledge/index/index.md`) serves as the graph root.

## Graph Sources
1. Obsidian wikilinks: `[[concept-xxx]]`, `[[topic-xxx]]`
2. Markdown links: `[text](relative/path)`
3. Canon refs: `..._ref` fields in `_canon.yaml`
4. Note frontmatter: `references:` lists
