"""``myco seed`` — import seed knowledge packs into a substrate.

Seed packs solve the cold-start problem: a fresh substrate has no
friction history, so ``absorb`` cannot trigger. Seed packs provide
pre-compiled domain knowledge that gives the substrate initial
material to metabolize.

Governing doc: improvement proposal §2.2 (cold-start problem).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from myco.core.context import MycoContext, Result
from myco.core.errors import UsageError

__all__ = [
    "SEED_PACK_DIR",
    "BUILTIN_PACKS",
    "list_packs",
    "import_pack",
    "auto_detect_pack",
    "run",
]

#: Directory inside the installed package that holds seed pack data.
SEED_PACK_DIR = "seed_packs"

#: Regex for valid pack slugs.
_PACK_SLUG_RE = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")

#: Built-in seed pack registry. Each entry maps a slug to a
#: human-readable description. The actual pack data lives in
#: ``myco.seed_packs/<slug>/`` as JSON files.
BUILTIN_PACKS: dict[str, str] = {
    "python-web": "Python Web 开发：FastAPI/Flask/Django 核心概念、常见陷阱、最佳实践",
    "react": "React 前端开发：组件模式、状态管理、性能优化",
    "data-science": "数据科学：Pandas/NumPy/Matplotlib 常用模式和陷阱",
    "devops": "DevOps 基础：Docker/GitHub Actions/CI-CD 最佳实践",
}


def list_packs() -> list[dict[str, str]]:
    """Return the list of available seed packs.

    Returns a list of dicts with ``slug`` and ``description`` keys.
    """
    return [
        {"slug": slug, "description": desc}
        for slug, desc in sorted(BUILTIN_PACKS.items())
    ]


def _load_pack_data(pack_slug: str) -> list[dict[str, Any]]:
    """Load seed pack notes from the package's seed_packs directory.

    Each pack is a directory containing JSON files. Each JSON file
    represents one raw note with ``content``, ``tags``, and optional
    ``source`` fields.

    Returns a list of note dicts.
    """
    from importlib.resources import files

    pkg = files("myco") / SEED_PACK_DIR / pack_slug
    if not pkg.is_dir():
        raise UsageError(
            f"seed pack not found: {pack_slug!r}; "
            f"available: {', '.join(sorted(BUILTIN_PACKS))}"
        )

    notes: list[dict[str, Any]] = []
    for json_file in sorted(pkg.glob("*.json")):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise UsageError(
                f"malformed seed note {json_file.name}: {exc}"
            ) from exc
        if not isinstance(data, dict) or "content" not in data:
            raise UsageError(
                f"seed note {json_file.name} missing 'content' field"
            )
        notes.append(data)
    return notes


def import_pack(
    *,
    ctx: MycoContext,
    pack_slug: str,
    dry_run: bool = False,
) -> dict[str, object]:
    """Import a seed pack into the substrate's notes/raw/ directory.

    Each note in the pack is written as a separate raw note file.
    If a note with the same stem already exists, it is skipped
    (idempotent).

    Returns a dict with:
    - ``pack``: the pack slug.
    - ``imported``: number of notes written.
    - ``skipped``: number of notes skipped (already existed).
    - ``dry_run``: bool.
    """
    if not _PACK_SLUG_RE.match(pack_slug):
        raise UsageError(
            f"invalid pack slug {pack_slug!r}: must match "
            f"[a-z][a-z0-9_-]{{0,63}}"
        )

    notes = _load_pack_data(pack_slug)
    raw_dir = ctx.substrate.paths.notes / "raw"
    if not dry_run:
        raw_dir.mkdir(parents=True, exist_ok=True)

    imported = 0
    skipped = 0
    now = datetime.now(timezone.utc)

    for i, note_data in enumerate(notes):
        content = str(note_data["content"])
        tags = note_data.get("tags") or []
        source = note_data.get("source", f"seed-pack:{pack_slug}")

        # Generate filename: seed_<pack>_<index>_<slug>.md
        slug_part = re.sub(r"[^a-z0-9]+", "_", content[:40].lower()).strip("_")
        stem = f"seed_{pack_slug}_{i:03d}_{slug_part[:30]}"
        target = raw_dir / f"{stem}.md"

        if target.exists():
            skipped += 1
            continue

        if dry_run:
            imported += 1
            continue

        # Build frontmatter
        fm_lines = [
            "---",
            f"stage: raw",
            f"source: {source}",
            f"created_at: {now.strftime('%Y-%m-%dT%H:%M:%SZ')}",
        ]
        if tags:
            if isinstance(tags, (list, tuple)):
                fm_lines.append(f"tags: {json.dumps(list(tags), ensure_ascii=False)}")
            else:
                fm_lines.append(f"tags: {json.dumps([str(tags)], ensure_ascii=False)}")
        fm_lines.append("---")
        fm_lines.append("")

        target.write_text(
            "\n".join(fm_lines) + content + "\n",
            encoding="utf-8",
        )
        imported += 1

    return {
        "pack": pack_slug,
        "imported": imported,
        "skipped": skipped,
        "dry_run": dry_run,
    }


def auto_detect_pack(ctx: MycoContext) -> list[dict[str, str]]:
    """Detect the project type and recommend seed packs.

    Scans the substrate root for dependency files (pyproject.toml,
    package.json, requirements.txt, etc.) and returns recommended
    packs.
    """
    root = ctx.substrate.root
    recommendations: list[dict[str, str]] = []

    # Python detection
    python_signals = [
        "pyproject.toml",
        "requirements.txt",
        "setup.py",
        "setup.cfg",
    ]
    has_python = any((root / f).is_file() for f in python_signals)

    if has_python:
        # Check for web frameworks
        pyproject = root / "pyproject.toml"
        requirements = root / "requirements.txt"

        deps_text = ""
        if pyproject.is_file():
            deps_text += pyproject.read_text(encoding="utf-8")
        if requirements.is_file():
            deps_text += requirements.read_text(encoding="utf-8")

        deps_lower = deps_text.lower()

        if any(kw in deps_lower for kw in ["fastapi", "flask", "django", "uvicorn"]):
            recommendations.append({
                "pack": "python-web",
                "reason": "检测到 Python Web 框架依赖",
            })
        if any(kw in deps_lower for kw in ["pandas", "numpy", "matplotlib", "scikit-learn"]):
            recommendations.append({
                "pack": "data-science",
                "reason": "检测到数据科学依赖",
            })
        if any(kw in deps_lower for kw in ["docker", "github-actions", "pytest"]):
            recommendations.append({
                "pack": "devops",
                "reason": "检测到 DevOps 相关依赖",
            })

        # If Python but no specific framework detected
        if not recommendations:
            recommendations.append({
                "pack": "python-web",
                "reason": "检测到 Python 项目（通用推荐）",
            })

    # JavaScript/React detection
    js_signals = ["package.json"]
    has_js = any((root / f).is_file() for f in js_signals)

    if has_js:
        pkg_json = root / "package.json"
        if pkg_json.is_file():
            pkg_text = pkg_json.read_text(encoding="utf-8").lower()
            if any(kw in pkg_text for kw in ["react", "next", "vue"]):
                recommendations.append({
                    "pack": "react",
                    "reason": "检测到前端框架依赖",
                })

    return recommendations


def run(args: Mapping[str, object], *, ctx: MycoContext) -> Result:
    """Manifest handler for ``myco seed``.

    Subcommands:
    - ``--list``: list available packs.
    - ``--auto-detect``: recommend packs based on project type.
    - ``--pack <slug>``: import a specific pack.
    """
    do_list = bool(args.get("list", False))
    do_detect = bool(args.get("auto_detect", False))
    pack_slug = str(args.get("pack") or "")
    dry_run = bool(args.get("dry_run", False))

    if do_list:
        return Result(
            exit_code=0,
            payload={"packs": list_packs()},
        )

    if do_detect:
        recommendations = auto_detect_pack(ctx)
        return Result(
            exit_code=0,
            payload={
                "recommendations": recommendations,
                "substrate_id": ctx.substrate.canon.identity.get("substrate_id", "unknown"),
            },
        )

    if pack_slug:
        outcome = import_pack(ctx=ctx, pack_slug=pack_slug, dry_run=dry_run)
        return Result(exit_code=0, payload=outcome)

    raise UsageError(
        "seed requires one of: --list, --auto-detect, --pack <slug>"
    )
