"""Tests for myco.ingestion.tour — interactive tutorial."""

from __future__ import annotations

from pathlib import Path

import pytest

from myco.core.context import MycoContext
from myco.ingestion.tour import TOUR_STEPS, run


class TestTourSteps:
    """Tests for the tour step definitions."""

    def test_has_four_steps(self) -> None:
        assert len(TOUR_STEPS) == 4

    def test_each_step_has_required_fields(self) -> None:
        for step in TOUR_STEPS:
            assert "step" in step
            assert "title" in step
            assert "description" in step
            assert "command" in step
            assert "what_happens" in step
            assert "why_important" in step


class TestRun:
    """Tests for the manifest handler run()."""

    def test_run_returns_welcome(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        result = run({}, ctx=ctx)
        assert result.exit_code == 0
        assert "welcome" in result.payload
        assert "steps" in result.payload
        assert "next_steps" in result.payload

    def test_run_steps_match_tour_steps(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        result = run({}, ctx=ctx)
        assert len(result.payload["steps"]) == len(TOUR_STEPS)
