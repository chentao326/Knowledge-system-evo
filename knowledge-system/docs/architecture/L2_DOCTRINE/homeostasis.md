# L2 — Homeostasis (Knowledge System Adaptation)

> **Status**: APPROVED (2026-04-15).

## Responsibility
Homeostasis enforces substrate health. In the Knowledge System:
- `myco immune` runs lint dimensions (mechanical, shipped, metabolic, semantic).
- `myco health` outputs the health dashboard.
- `myco inspect` runs full substrate inspection.
- The existing inspection/ reports complement automated lint.

## Knowledge System Lint Dimensions
| ID | Check | Category |
|----|-------|----------|
| KS-L1 | Canon identity fields present | mechanical |
| KS-L2 | Entry point (MYCO.md) exists | mechanical |
| KS-L3 | Write surface declared | mechanical |
| KS-MB1 | Raw notes backlog in notes/raw/ | metabolic |
| KS-MB2 | Raw materials backlog in raw/ | metabolic |
| KS-SE1 | Broken wikilinks | semantic |
| KS-SE2 | Orphan concept/topic files | semantic |
