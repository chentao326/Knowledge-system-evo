"""Tests for myco.homeostasis.inspect — substrate inspection."""

from __future__ import annotations

from pathlib import Path

import pytest

from myco.core.context import MycoContext
from myco.homeostasis.inspect import InspectionReport, run, run_inspection


class TestRunInspection:
    """Tests for run_inspection()."""

    def test_empty_substrate(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        report = run_inspection(ctx)
        assert isinstance(report, InspectionReport)

    def test_report_has_all_fields(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        report = run_inspection(ctx)
        d = report.as_dict()
        assert "broken_links" in d
        assert "orphan_files" in d
        assert "stale_notes" in d
        assert "empty_dirs" in d
        assert "large_files" in d
        assert "summary" in d

    def test_summary_fields(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        report = run_inspection(ctx)
        s = report.summary
        assert "total_nodes" in s
        assert "total_edges" in s
        assert "broken_links" in s
        assert "orphan_files" in s
        assert "overall_score" in s
        assert 0 <= s["overall_score"] <= 100


class TestRun:
    """Tests for the manifest handler run()."""

    def test_run_returns_payload(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        result = run({}, ctx=ctx)
        assert result.exit_code == 0
        assert "summary" in result.payload
