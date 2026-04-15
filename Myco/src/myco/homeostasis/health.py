"""``myco health`` — substrate health dashboard.

Computes and displays a structured health report covering graph density,
note pipeline status, knowledge age distribution, and threshold alerts.

Governing doc: improvement proposal §2.4 (structural degradation detection).
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from myco.core.context import MycoContext, Result
from myco.circulation.graph import build_graph

__all__ = ["HealthReport", "compute_health", "run"]


def _file_age_days(path: Path, now: datetime) -> float:
    """Return the age of a file in days."""
    try:
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        return (now - mtime).total_seconds() / 86400.0
    except OSError:
        return -1.0


def _count_files(directory: Path, suffix: str = ".md") -> int:
    """Count files with given suffix in a directory."""
    if not directory.is_dir():
        return 0
    return sum(1 for p in directory.iterdir() if p.is_file() and p.suffix == suffix)


class HealthReport:
    """Structured health dashboard for a substrate."""

    def __init__(
        self,
        *,
        graph_nodes: int,
        graph_edges: int,
        graph_density: float,
        graph_orphans: int,
        graph_dangling: int,
        raw_count: int,
        integrated_count: int,
        distilled_count: int,
        avg_knowledge_age_days: float,
        newest_note_days: float,
        oldest_note_days: float,
        alerts: list[dict[str, object]],
    ) -> None:
        self.graph_nodes = graph_nodes
        self.graph_edges = graph_edges
        self.graph_density = graph_density
        self.graph_orphans = graph_orphans
        self.graph_dangling = graph_dangling
        self.raw_count = raw_count
        self.integrated_count = integrated_count
        self.distilled_count = distilled_count
        self.avg_knowledge_age_days = avg_knowledge_age_days
        self.newest_note_days = newest_note_days
        self.oldest_note_days = oldest_note_days
        self.alerts = alerts

    def as_dict(self) -> dict[str, object]:
        return {
            "graph": {
                "nodes": self.graph_nodes,
                "edges": self.graph_edges,
                "density": round(self.graph_density, 2),
                "orphans": self.graph_orphans,
                "dangling_refs": self.graph_dangling,
            },
            "pipeline": {
                "raw": self.raw_count,
                "integrated": self.integrated_count,
                "distilled": self.distilled_count,
            },
            "knowledge_age": {
                "avg_days": round(self.avg_knowledge_age_days, 1),
                "newest_days": round(self.newest_note_days, 1),
                "oldest_days": round(self.oldest_note_days, 1),
            },
            "alerts": self.alerts,
            "overall_status": "healthy" if not self.alerts else "attention_needed",
        }


def compute_health(ctx: MycoContext) -> HealthReport:
    """Compute the health report for the substrate."""
    now = datetime.now(timezone.utc)
    alerts: list[dict[str, object]] = []

    # --- Graph metrics ---
    graph = build_graph(ctx)
    graph_nodes = len(graph.nodes)
    graph_edges = len(graph.edges)

    # Density: edges / (nodes * (nodes - 1)) for directed graph
    if graph_nodes > 1:
        graph_density = graph_edges / (graph_nodes * (graph_nodes - 1))
    else:
        graph_density = 0.0

    # Count orphans (nodes with no incoming edges)
    all_dsts = {e.dst for e in graph.edges}
    graph_orphans = sum(1 for n in graph.nodes if n not in all_dsts)

    # Count dangling refs (edges pointing to non-existent targets)
    existing_nodes = graph.nodes
    graph_dangling = sum(
        1 for e in graph.edges if e.dst not in existing_nodes
    )

    # Density alert
    if graph_nodes > 10 and graph_density < 0.05:
        alerts.append({
            "level": "warning",
            "metric": "graph_density",
            "message": f"图谱密度过低 ({graph_density:.3f})，知识碎片化严重",
        })

    # Orphan alert
    if graph_orphans > 0 and graph_nodes > 0:
        orphan_ratio = graph_orphans / graph_nodes
        if orphan_ratio > 0.3:
            alerts.append({
                "level": "warning",
                "metric": "graph_orphans",
                "message": f"孤立节点比例过高 ({orphan_ratio:.1%})，{graph_orphans} 个节点无引用",
            })

    # Dangling alert
    if graph_dangling > 0:
        alerts.append({
            "level": "error",
            "metric": "dangling_refs",
            "message": f"发现 {graph_dangling} 条断链引用",
        })

    # --- Pipeline metrics ---
    notes_dir = ctx.substrate.paths.notes
    raw_dir = notes_dir / "raw"
    integrated_dir = notes_dir / "integrated"
    distilled_dir = notes_dir / "distilled"

    raw_count = _count_files(raw_dir)
    integrated_count = _count_files(integrated_dir)
    distilled_count = _count_files(distilled_dir)

    # Raw backlog alert
    if raw_count > 20:
        alerts.append({
            "level": "warning",
            "metric": "raw_backlog",
            "message": f"原始笔记积压 {raw_count} 条，建议运行 `myco reflect`",
        })

    # No integrated alert
    if raw_count > 0 and integrated_count == 0:
        alerts.append({
            "level": "info",
            "metric": "no_integrated",
            "message": "尚无已消化笔记，运行 `myco reflect` 开始消化",
        })

    # --- Knowledge age metrics ---
    all_notes: list[Path] = []
    for d in [raw_dir, integrated_dir, distilled_dir]:
        if d.is_dir():
            all_notes.extend(d.glob("*.md"))

    if all_notes:
        ages = [_file_age_days(p, now) for p in all_notes if _file_age_days(p, now) >= 0]
        if ages:
            avg_age = sum(ages) / len(ages)
            newest = min(ages)
            oldest = max(ages)
        else:
            avg_age = newest = oldest = 0.0
    else:
        avg_age = newest = oldest = 0.0

    # Stale knowledge alert
    if avg_age > 30:
        alerts.append({
            "level": "warning",
            "metric": "knowledge_age",
            "message": f"知识平均年龄 {avg_age:.0f} 天，可能需要更新",
        })

    return HealthReport(
        graph_nodes=graph_nodes,
        graph_edges=graph_edges,
        graph_density=graph_density,
        graph_orphans=graph_orphans,
        graph_dangling=graph_dangling,
        raw_count=raw_count,
        integrated_count=integrated_count,
        distilled_count=distilled_count,
        avg_knowledge_age_days=avg_age,
        newest_note_days=newest,
        oldest_note_days=oldest,
        alerts=alerts,
    )


def run(args: Mapping[str, object], *, ctx: MycoContext) -> Result:
    """Manifest handler for ``myco health``."""
    report = compute_health(ctx)
    return Result(exit_code=0, payload=report.as_dict())
