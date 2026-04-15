"""Tests for myco.digestion.output — knowledge export."""

from __future__ import annotations

from pathlib import Path

import pytest

from myco.core.context import MycoContext
from myco.core.errors import UsageError
from myco.digestion.output import OUTPUT_FORMATS, generate_output, run


class TestGenerateOutput:
    """Tests for generate_output()."""

    def test_no_integrated_notes_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="no integrated notes"):
            generate_output(
                ctx=ctx,
                format="blog",
                title="Test",
                slug="test-output",
            )

    def test_invalid_format_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="unknown format"):
            generate_output(
                ctx=ctx,
                format="nonexistent",
                title="Test",
                slug="test-output",
            )

    def test_invalid_slug_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="invalid slug"):
            generate_output(
                ctx=ctx,
                format="blog",
                title="Test",
                slug="INVALID SLUG",
            )

    def test_blog_format_dry_run(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        # Create an integrated note
        integrated_dir = ctx.substrate.paths.notes / "integrated"
        integrated_dir.mkdir(parents=True, exist_ok=True)
        (integrated_dir / "n_test.md").write_text(
            "---\nstage: integrated\n---\nTest content here.\n",
            encoding="utf-8",
        )
        result = generate_output(
            ctx=ctx,
            format="blog",
            title="Test Blog",
            slug="test-blog",
            dry_run=True,
        )
        assert result["format"] == "blog"
        assert result["dry_run"] is True
        assert result["note_count"] == 1

    def test_summary_format(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        integrated_dir = ctx.substrate.paths.notes / "integrated"
        integrated_dir.mkdir(parents=True, exist_ok=True)
        (integrated_dir / "n_test.md").write_text(
            "---\nstage: integrated\n---\n# Test Note\nSome content.\n",
            encoding="utf-8",
        )
        result = generate_output(
            ctx=ctx,
            format="summary",
            title="Test Summary",
            slug="test-summary",
            dry_run=True,
        )
        assert result["format"] == "summary"
        assert result["note_count"] == 1

    def test_report_format(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        integrated_dir = ctx.substrate.paths.notes / "integrated"
        integrated_dir.mkdir(parents=True, exist_ok=True)
        (integrated_dir / "n_test.md").write_text(
            "---\nstage: integrated\n---\nReport content.\n",
            encoding="utf-8",
        )
        result = generate_output(
            ctx=ctx,
            format="report",
            title="Test Report",
            slug="test-report",
            dry_run=True,
        )
        assert result["format"] == "report"


class TestRun:
    """Tests for the manifest handler run()."""

    def test_run_missing_format_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="output requires --format"):
            run({}, ctx=ctx)

    def test_run_missing_title_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="output requires --title"):
            run({"format": "blog"}, ctx=ctx)

    def test_run_missing_slug_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="output requires --slug"):
            run({"format": "blog", "title": "Test"}, ctx=ctx)
