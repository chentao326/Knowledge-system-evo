"""``myco output`` — export refined knowledge as external artifacts.

Transforms knowledge from the substrate into blog posts, documentation,
presentations, and other external outputs. Implements the "output as
reproduction" principle from the Samuel knowledge compound system.

Governing doc: improvement proposal §3.1 (output-as-reproduction mechanism).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from myco.core.context import MycoContext, Result
from myco.core.errors import UsageError

__all__ = ["OUTPUT_FORMATS", "generate_output", "run"]

#: Supported output formats.
OUTPUT_FORMATS: dict[str, str] = {
    "blog": "博客文章（Markdown）",
    "summary": "知识摘要（Markdown）",
    "report": "结构化报告（Markdown）",
}

#: Regex for valid output slugs.
_SLUG_RE = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")


def _collect_integrated_notes(ctx: MycoContext) -> list[dict[str, str]]:
    """Collect all integrated notes as {path, content} dicts."""
    integrated_dir = ctx.substrate.paths.notes / "integrated"
    if not integrated_dir.is_dir():
        return []

    notes = []
    for md in sorted(integrated_dir.glob("n_*.md")):
        try:
            text = md.read_text(encoding="utf-8")
            rel = str(md.relative_to(ctx.substrate.root))
            notes.append({"path": rel, "content": text})
        except OSError:
            continue
    return notes


def _generate_blog(
    notes: list[dict[str, str]],
    *,
    title: str,
    tags: list[str],
) -> str:
    """Generate a blog post from integrated notes."""
    now = datetime.now(timezone.utc)
    lines = [
        f"# {title}",
        "",
        f"> 自动生成于 {now.strftime('%Y-%m-%d %H:%M UTC')}，"
        f"基于 {len(notes)} 条已消化知识。",
        "",
        f"**标签**: {', '.join(tags)}" if tags else "",
        "",
        "---",
        "",
    ]

    for i, note in enumerate(notes, 1):
        # Extract body (skip frontmatter)
        body = note["content"]
        if body.startswith("---\n"):
            end = body.find("\n---\n", 4)
            if end != -1:
                body = body[end + 5:]
        lines.append(f"## 知识点 {i}")
        lines.append(f"> 来源: `{note['path']}`")
        lines.append("")
        lines.append(body.strip())
        lines.append("")

    lines.append("---")
    lines.append("*本文由 Myco 知识底物自动生成。*")
    return "\n".join(lines)


def _generate_summary(
    notes: list[dict[str, str]],
    *,
    title: str,
) -> str:
    """Generate a knowledge summary from integrated notes."""
    now = datetime.now(timezone.utc)
    lines = [
        f"# {title}",
        "",
        f"> 知识摘要 | 生成于 {now.strftime('%Y-%m-%d')} | {len(notes)} 条知识",
        "",
        "## 知识清单",
        "",
    ]

    for note in notes:
        body = note["content"]
        # Extract first non-empty line as title hint
        title_hint = ""
        for line in body.splitlines():
            stripped = line.strip().lstrip("#").strip()
            if stripped and not stripped.startswith("---"):
                title_hint = stripped[:80]
                break
        lines.append(f"- [{title_hint or note['path']}]({note['path']})")

    lines.append("")
    lines.append(f"---")
    lines.append(f"*共 {len(notes)} 条知识，由 Myco 底物生成。*")
    return "\n".join(lines)


def _generate_report(
    notes: list[dict[str, str]],
    *,
    title: str,
) -> str:
    """Generate a structured report from integrated notes."""
    now = datetime.now(timezone.utc)
    lines = [
        f"# {title}",
        "",
        f"**报告日期**: {now.strftime('%Y-%m-%d')}",
        f"**知识条数**: {len(notes)}",
        "",
        "---",
        "",
        "## 详细内容",
        "",
    ]

    for i, note in enumerate(notes, 1):
        body = note["content"]
        if body.startswith("---\n"):
            end = body.find("\n---\n", 4)
            if end != -1:
                body = body[end + 5:]
        lines.append(f"### {i}. {note['path']}")
        lines.append("")
        lines.append(body.strip())
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


_GENERATORS = {
    "blog": _generate_blog,
    "summary": _generate_summary,
    "report": _generate_report,
}


def generate_output(
    *,
    ctx: MycoContext,
    format: str,
    title: str,
    slug: str,
    tags: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, object]:
    """Generate an output artifact from integrated notes.

    Parameters:
        ctx: The Myco context.
        format: Output format (blog, summary, report).
        title: Title for the output.
        slug: Filename slug for the output file.
        tags: Optional tags for blog format.
        dry_run: Preview without writing.

    Returns:
        Dict with ``format``, ``title``, ``path``, ``note_count``, ``dry_run``.
    """
    if format not in OUTPUT_FORMATS:
        raise UsageError(
            f"unknown format {format!r}; available: {', '.join(OUTPUT_FORMATS)}"
        )
    if not _SLUG_RE.match(slug):
        raise UsageError(
            f"invalid slug {slug!r}: must match [a-z][a-z0-9_-]{{0,63}}"
        )

    notes = _collect_integrated_notes(ctx)
    if not notes:
        raise UsageError("no integrated notes to export; run `myco reflect` first")

    generator = _GENERATORS[format]
    if format == "blog":
        content = generator(notes, title=title, tags=tags or [])
    else:
        content = generator(notes, title=title)

    output_dir = ctx.substrate.root / "outputs"
    target = output_dir / f"{slug}.md"

    if dry_run:
        return {
            "format": format,
            "title": title,
            "path": str(target),
            "note_count": len(notes),
            "preview_length": len(content),
            "dry_run": True,
        }

    output_dir.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

    return {
        "format": format,
        "title": title,
        "path": str(target),
        "note_count": len(notes),
        "dry_run": False,
    }


def run(args: Mapping[str, object], *, ctx: MycoContext) -> Result:
    """Manifest handler for ``myco output``."""
    fmt = str(args.get("format") or "")
    title = str(args.get("title") or "")
    slug = str(args.get("slug") or "")
    tags_raw = args.get("tags") or ()
    tags = (
        [str(t) for t in tags_raw]
        if isinstance(tags_raw, (list, tuple))
        else []
    )
    dry_run = bool(args.get("dry_run", False))

    if not fmt:
        raise UsageError("output requires --format (blog, summary, report)")
    if not title:
        raise UsageError("output requires --title")
    if not slug:
        raise UsageError("output requires --slug")

    outcome = generate_output(
        ctx=ctx,
        format=fmt,
        title=title,
        slug=slug,
        tags=tags,
        dry_run=dry_run,
    )
    return Result(exit_code=0, payload=outcome)
