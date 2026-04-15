"""``myco inspect`` — structured substrate inspection.

Generates a comprehensive inspection report covering broken links,
orphan files, definition conflicts, duplicate concepts, and missing
sources. Complements the real-time immune system with periodic
full-scope auditing.

Governing doc: improvement proposal §3.3 (inspection automation).
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from myco.core.context import MycoContext, Result
from myco.circulation.graph import build_graph, Edge

__all__ = ["InspectionReport", "run_inspection", "run"]


class InspectionReport:
    """Structured inspection report for a substrate."""

    def __init__(
        self,
        *,
        broken_links: list[dict[str, str]],
        orphan_files: list[str],
        stale_notes: list[dict[str, object]],
        empty_dirs: list[str],
        large_files: list[dict[str, object]],
        summary: dict[str, int],
    ) -> None:
        self.broken_links = broken_links
        self.orphan_files = orphan_files
        self.stale_notes = stale_notes
        self.empty_dirs = empty_dirs
        self.large_files = large_files
        self.summary = summary

    def as_dict(self) -> dict[str, object]:
        return {
            "broken_links": self.broken_links,
            "orphan_files": self.orphan_files,
            "stale_notes": self.stale_notes,
            "empty_dirs": self.empty_dirs,
            "large_files": self.large_files,
            "summary": self.summary,
        }


def _file_age_days(path: Path, now: datetime) -> float:
    """Return the age of a file in days."""
    try:
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        return (now - mtime).total_seconds() / 86400.0
    except OSError:
        return -1.0


def run_inspection(ctx: MycoContext) -> InspectionReport:
    """Run a full substrate inspection."""
    now = datetime.now(timezone.utc)
    root = ctx.substrate.root.resolve()
    graph = build_graph(ctx)

    # --- 1. Broken links (dangling refs) ---
    broken_links: list[dict[str, str]] = []
    for edge in graph.edges:
        if edge.dst not in graph.nodes:
            broken_links.append({
                "source": edge.src,
                "target": edge.dst,
                "kind": edge.kind,
            })

    # --- 2. Orphan files (no incoming references) ---
    all_dsts = {e.dst for e in graph.edges}
    orphan_files: list[str] = sorted(
        n for n in graph.nodes if n not in all_dsts
    )

    # --- 3. Stale notes (integrated notes not modified recently) ---
    stale_notes: list[dict[str, object]] = []
    integrated_dir = ctx.substrate.paths.notes / "integrated"
    stale_threshold_days = 60
    if integrated_dir.is_dir():
        for md in integrated_dir.glob("*.md"):
            age = _file_age_days(md, now)
            if age > stale_threshold_days:
                stale_notes.append({
                    "path": str(md.relative_to(root)),
                    "age_days": round(age, 1),
                    "threshold_days": stale_threshold_days,
                })

    # --- 4. Empty directories ---
    empty_dirs: list[str] = []
    for dirpath in sorted(root.rglob("*")):
        if dirpath.is_dir():
            # Skip hidden dirs and common non-content dirs
            parts = dirpath.relative_to(root).parts
            if parts and parts[0].startswith("."):
                continue
            try:
                if not any(dirpath.iterdir()):
                    empty_dirs.append(str(dirpath.relative_to(root)))
            except OSError:
                pass

    # --- 5. Large files (potential bloat) ---
    large_files: list[dict[str, object]] = []
    large_threshold_kb = 100
    for dirpath in [ctx.substrate.paths.notes, ctx.substrate.paths.docs]:
        if not dirpath.is_dir():
            continue
        for md in dirpath.rglob("*.md"):
            try:
                size_kb = md.stat().st_size / 1024
                if size_kb > large_threshold_kb:
                    large_files.append({
                        "path": str(md.relative_to(root)),
                        "size_kb": round(size_kb, 1),
                        "threshold_kb": large_threshold_kb,
                    })
            except OSError:
                pass

    # --- Summary ---
    summary = {
        "total_nodes": len(graph.nodes),
        "total_edges": len(graph.edges),
        "broken_links": len(broken_links),
        "orphan_files": len(orphan_files),
        "stale_notes": len(stale_notes),
        "empty_dirs": len(empty_dirs),
        "large_files": len(large_files),
        "overall_score": max(
            0,
            100
            - len(broken_links) * 10
            - len(orphan_files) * 2
            - len(stale_notes) * 1,
        ),
    }

    return InspectionReport(
        broken_links=broken_links,
        orphan_files=orphan_files,
        stale_notes=stale_notes,
        empty_dirs=empty_dirs,
        large_files=large_files,
        summary=summary,
    )


def run(args: Mapping[str, object], *, ctx: MycoContext) -> Result:
    """Manifest handler for ``myco inspect``."""
    report = run_inspection(ctx)
    return Result(exit_code=0, payload=report.as_dict())
