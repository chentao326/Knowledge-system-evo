"""Tests for myco.homeostasis.health — health dashboard."""

from __future__ import annotations

from pathlib import Path

import pytest

from myco.core.context import MycoContext
from myco.homeostasis.health import HealthReport, compute_health, run


class TestComputeHealth:
    """Tests for compute_health()."""

    def test_empty_substrate(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        report = compute_health(ctx)
        assert isinstance(report, HealthReport)
        assert report.raw_count == 0
        assert report.integrated_count == 0
        assert report.distilled_count == 0

    def test_report_has_all_fields(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        report = compute_health(ctx)
        d = report.as_dict()
        assert "graph" in d
        assert "pipeline" in d
        assert "knowledge_age" in d
        assert "alerts" in d
        assert "overall_status" in d

    def test_graph_fields_present(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        report = compute_health(ctx)
        assert report.graph_nodes >= 0
        assert report.graph_edges >= 0
        assert 0.0 <= report.graph_density <= 1.0

    def test_with_raw_notes(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        raw_dir = ctx.substrate.paths.notes / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / "test_note.md").write_text(
            "---\nstage: raw\n---\ntest content\n",
            encoding="utf-8",
        )
        report = compute_health(ctx)
        assert report.raw_count == 1


class TestRun:
    """Tests for the manifest handler run()."""

    def test_run_returns_payload(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        result = run({}, ctx=ctx)
        assert result.exit_code == 0
        assert "graph" in result.payload
