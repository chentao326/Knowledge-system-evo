"""Tests for myco.ingestion.seed — seed knowledge pack import."""

from __future__ import annotations

from pathlib import Path

import pytest

from myco.core.context import MycoContext
from myco.ingestion.seed import (
    BUILTIN_PACKS,
    SEED_PACK_DIR,
    auto_detect_pack,
    import_pack,
    list_packs,
    run,
)
from myco.core.errors import UsageError


class TestListPacks:
    """Tests for list_packs()."""

    def test_returns_non_empty_list(self) -> None:
        packs = list_packs()
        assert isinstance(packs, list)
        assert len(packs) > 0

    def test_each_pack_has_slug_and_description(self) -> None:
        packs = list_packs()
        for pack in packs:
            assert "slug" in pack
            assert "description" in pack
            assert isinstance(pack["slug"], str)
            assert isinstance(pack["description"], str)

    def test_builtin_packs_match(self) -> None:
        packs = list_packs()
        slugs = {p["slug"] for p in packs}
        assert slugs == set(BUILTIN_PACKS.keys())


class TestImportPack:
    """Tests for import_pack()."""

    def test_import_nonexistent_pack_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="seed pack not found"):
            import_pack(ctx=ctx, pack_slug="nonexistent-pack-xyz")

    def test_import_invalid_slug_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError, match="invalid pack slug"):
            import_pack(ctx=ctx, pack_slug="INVALID")

    def test_import_pack_dry_run(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        # Use a known builtin pack
        result = import_pack(ctx=ctx, pack_slug="python-web", dry_run=True)
        assert result["pack"] == "python-web"
        assert result["dry_run"] is True
        assert result["imported"] >= 0

    def test_import_pack_idempotent(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        # First import
        result1 = import_pack(ctx=ctx, pack_slug="python-web", dry_run=False)
        assert result1["imported"] > 0
        # Second import should skip all
        result2 = import_pack(ctx=ctx, pack_slug="python-web", dry_run=False)
        assert result2["skipped"] > 0
        assert result2["imported"] == 0


class TestAutoDetect:
    """Tests for auto_detect_pack()."""

    def test_detect_python_project(self, genesis_substrate: Path) -> None:
        # Create a pyproject.toml with FastAPI dependency
        (genesis_substrate / "pyproject.toml").write_text(
            "[project]\ndependencies = ['fastapi']\n",
            encoding="utf-8",
        )
        ctx = MycoContext.for_testing(genesis_substrate)
        recs = auto_detect_pack(ctx)
        assert len(recs) > 0
        slugs = [r["pack"] for r in recs]
        assert "python-web" in slugs

    def test_detect_no_project(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        recs = auto_detect_pack(ctx)
        # No dependency files → no recommendations
        assert len(recs) == 0


class TestRun:
    """Tests for the manifest handler run()."""

    def test_run_list(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        result = run({"list": True}, ctx=ctx)
        assert result.exit_code == 0
        assert "packs" in result.payload

    def test_run_auto_detect(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        result = run({"auto_detect": True}, ctx=ctx)
        assert result.exit_code == 0
        assert "recommendations" in result.payload

    def test_run_pack(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        result = run({"pack": "python-web", "dry_run": True}, ctx=ctx)
        assert result.exit_code == 0
        assert result.payload["pack"] == "python-web"

    def test_run_no_args_raises(self, genesis_substrate: Path) -> None:
        ctx = MycoContext.for_testing(genesis_substrate)
        with pytest.raises(UsageError):
            run({}, ctx=ctx)
