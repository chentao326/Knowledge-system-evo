"""
hunger.py - 知识系统 Hunger 信号引擎

文件描述:
    本模块实现了知识系统的"饥饿信号"检测机制，用于定期扫描知识库，
    识别陈旧知识、孤岛笔记、压缩机会和覆盖缺口四类问题，
    生成结构化的 HungerReport 报告，驱动知识库的持续维护与优化。

功能列表:
    1. stale_knowledge（陈旧知识检测）: 扫描 permanent/ 目录，识别文件年龄超过 30 天且当前未被引用的知识文件
    2. orphan_notes（孤岛笔记检测）: 扫描 raw/ 目录，识别未被 knowledge/ 目录引用的原始笔记
    3. compression_opportunity（压缩机会检测）: 扫描 literature/ 目录，识别可合并的 summary 文件
    4. coverage_gap（覆盖缺口检测）: 扫描 topics/ 目录，识别包含待确认/TODO 等标记的文件
    5. HungerReport 多格式输出: 支持 dict / JSON / Markdown / Myco hunger 格式

依赖:
    - Python 3.10+
    - 标准库: os, re, json, dataclasses, datetime, pathlib
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from _common import SKIP_DIRS, WIKILINK_PATTERN, parse_frontmatter, scan_md_files, read_file


# ---------------------------------------------------------------------------
# 数据类定义
# ---------------------------------------------------------------------------


@dataclass
class HungerItem:
    """
    单条饥饿信号条目

    Attributes:
        file: 相关文件路径（相对于 vault_path）
        severity: 严重级别（high / medium / low）
        message: 问题描述
        suggestion: 建议操作
        extra: 额外元数据（如 days_unreferenced, shared_tags 等）
    """

    file: str
    severity: str
    message: str
    suggestion: str = ""
    extra: dict = field(default_factory=dict)


@dataclass
class HungerSignal:
    """
    单个饥饿信号

    Attributes:
        name: 信号名称（如 stale_knowledge, orphan_notes 等）
        description: 信号描述
        severity: 最高严重级别（取所有条目中的最高级别）
        items: 该信号下的所有条目列表
    """

    name: str
    description: str
    severity: str
    items: list[HungerItem]

    @property
    def count(self) -> int:
        """返回该信号下的条目总数"""
        return len(self.items)


@dataclass
class HungerReport:
    """
    饥饿信号扫描报告

    Attributes:
        signals: 所有检测到的饥饿信号列表
        vault_path: 知识库根目录路径
        timestamp: 报告生成时间戳
    """

    signals: list[HungerSignal]
    vault_path: str
    timestamp: str

    def to_dict(self) -> dict:
        """
        将报告转换为字典格式

        Returns:
            包含所有信号信息的嵌套字典
        """
        return {
            "vault_path": self.vault_path,
            "timestamp": self.timestamp,
            "total_signals": len(self.signals),
            "total_items": sum(s.count for s in self.signals),
            "signals": [
                {
                    "signal": s.name,
                    "description": s.description,
                    "severity": s.severity,
                    "count": s.count,
                    "items": [
                        {
                            "file": item.file,
                            "severity": item.severity,
                            "message": item.message,
                            "suggestion": item.suggestion,
                            **item.extra,
                        }
                        for item in s.items
                    ],
                }
                for s in self.signals
            ],
        }

    def to_json(self, indent: int = 2) -> str:
        """
        将报告转换为 JSON 字符串

        Args:
            indent: JSON 缩进空格数，默认为 2

        Returns:
            格式化的 JSON 字符串
        """
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def to_markdown(self) -> str:
        """
        将报告转换为 Markdown 格式

        Returns:
            可读性良好的 Markdown 文本
        """
        lines: list[str] = []
        lines.append(f"# 知识库饥饿信号报告")
        lines.append(f"\n> 扫描时间: {self.timestamp}")
        lines.append(f"> 知识库路径: `{self.vault_path}`\n")

        # 严重级别排序映射
        severity_order = {"high": 0, "medium": 1, "low": 2}

        for signal in sorted(
            self.signals, key=lambda s: severity_order.get(s.severity, 99)
        ):
            icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                signal.severity, "⚪"
            )
            lines.append(f"## {icon} {signal.name}（{signal.description}）")
            lines.append(f"- 严重级别: **{signal.severity}**")
            lines.append(f"- 问题数量: **{signal.count}**\n")

            if signal.items:
                for item in signal.items:
                    lines.append(f"### `{item.file}`")
                    lines.append(f"- 级别: {item.severity}")
                    lines.append(f"- 描述: {item.message}")
                    if item.suggestion:
                        lines.append(f"- 建议: {item.suggestion}")
                    if item.extra:
                        for k, v in item.extra.items():
                            lines.append(f"- {k}: {v}")
                    lines.append("")

        return "\n".join(lines)

    def to_myco_hunger(self) -> dict:
        """
        将报告转换为 Myco hunger 格式

        输出格式:
            {
                "hungry": bool,          # 是否存在 high 或 medium 级别信号
                "signals": [...],        # 信号列表
                "suggested_actions": [...] # 建议操作列表
            }

        Returns:
            Myco hunger 兼容的字典
        """
        has_hungry = any(
            s.severity in ("high", "medium") for s in self.signals if s.count > 0
        )

        signals_list: list[dict] = []
        actions_list: list[str] = []

        for s in self.signals:
            if s.count == 0:
                continue
            signals_list.append(
                {
                    "signal": s.name,
                    "severity": s.severity,
                    "count": s.count,
                    "items": [
                        {
                            "file": item.file,
                            "message": item.message,
                            **item.extra,
                        }
                        for item in s.items
                    ],
                }
            )
            # 收集所有建议操作
            for item in s.items:
                if item.suggestion:
                    actions_list.append(
                        f"[{s.name}] {item.file}: {item.suggestion}"
                    )

        return {
            "hungry": has_hungry,
            "signals": signals_list,
            "suggested_actions": actions_list,
        }


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------


def _extract_wikilinks_stripped(content: str) -> list[str]:
    """
    提取 Markdown 内容中的所有 wikilink 目标，并去除 .md 扩展名。

    hunger 模块专用版本：在 _common.extract_wikilinks 基础上，
    额外去除 .md 后缀（因为 hunger 的引用检测需要匹配文件 stem）。

    Args:
        content: Markdown 文本内容

    Returns:
        去重后的 wikilink 目标名称列表（不含 .md 扩展名）
    """
    matches = WIKILINK_PATTERN.findall(content)
    # 去重并去除 .md 扩展名
    seen: set[str] = set()
    result: list[str] = []
    for m in matches:
        m = m.strip()
        if m.endswith(".md"):
            m = m[:-3]
        if m not in seen:
            seen.add(m)
            result.append(m)
    return result


def _days_between(date_str: str, reference: date | None = None) -> int:
    """
    计算给定日期字符串与参考日期之间的天数差

    Args:
        date_str: 日期字符串，支持格式: YYYY-MM-DD, YYYY-MM-DDTHH:MM:SS
        reference: 参考日期，默认为今天

    Returns:
        天数差（正数表示 date_str 在 reference 之前）
    """
    if reference is None:
        reference = date.today()

    # 尝试解析不同格式
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            d = datetime.strptime(date_str, fmt).date()
            return (reference - d).days
        except ValueError:
            continue

    # 解析失败，返回一个很大的数字
    return 99999


# ---------------------------------------------------------------------------
# HungerEngine 主类
# ---------------------------------------------------------------------------


class HungerEngine:
    """
    知识系统饥饿信号引擎

    负责扫描知识库目录，检测四类饥饿信号:
        - stale_knowledge: 陈旧知识（文件年龄超过 30 天且当前未被引用）
        - orphan_notes: 孤岛笔记（raw/ 中未被消化的文件）
        - compression_opportunity: 压缩机会（可合并的 summary）
        - coverage_gap: 覆盖缺口（包含待确认/TODO 标记的 topic）

    Attributes:
        vault_path: 知识库根目录的绝对路径
    """

    # 覆盖缺口检测的关键词
    COVERAGE_GAP_MARKERS = [
        "[待确认]",
        "[知识缺口]",
        "TODO",
        "TBD",
        "待补充",
    ]

    def __init__(self, vault_path: str):
        """
        初始化饥饿信号引擎

        Args:
            vault_path: 知识库根目录路径（绝对路径或相对路径均可）
        """
        self.vault_path = Path(vault_path).resolve()

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------

    def scan_all(
        self, signals: list[str] | None = None
    ) -> HungerReport:
        """
        扫描所有或指定类型的饥饿信号

        Args:
            signals: 要扫描的信号名称列表，为 None 时扫描全部四种信号。
                     可选值: stale_knowledge, orphan_notes,
                             compression_opportunity, coverage_gap

        Returns:
            HungerReport 对象，包含所有检测到的信号
        """
        all_detectors = {
            "stale_knowledge": self.detect_stale_knowledge,
            "orphan_notes": self.detect_orphan_notes,
            "compression_opportunity": self.detect_compression_opportunity,
            "coverage_gap": self.detect_coverage_gap,
        }

        target_names = signals if signals else list(all_detectors.keys())
        detected: list[HungerSignal] = []

        for name in target_names:
            detector = all_detectors.get(name)
            if detector:
                detected.append(detector())

        return HungerReport(
            signals=detected,
            vault_path=str(self.vault_path),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    # ------------------------------------------------------------------
    # 信号 1: 陈旧知识检测
    # ------------------------------------------------------------------

    def detect_stale_knowledge(self) -> HungerSignal:
        """
        检测陈旧知识信号

        扫描 knowledge/permanent/ 下所有 .md 文件，检查是否有其他文件
        通过 wikilink 引用了它们。如果文件年龄超过 30 天且当前未被引用，则标记为陈旧。

        Returns:
            HungerSignal 对象，包含所有陈旧知识条目
        """
        permanent_dir = self.vault_path / "knowledge" / "permanent"
        if not permanent_dir.exists():
            return HungerSignal(
                name="stale_knowledge",
                description="陈旧知识：文件年龄超过30天且当前未被引用的知识文件",
                severity="low",
                items=[],
            )

        # 收集所有 permanent 下的 .md 文件
        permanent_files = self._scan_md_files(permanent_dir)
        if not permanent_files:
            return HungerSignal(
                name="stale_knowledge",
                description="陈旧知识：文件年龄超过30天且当前未被引用的知识文件",
                severity="low",
                items=[],
            )

        # 构建文件名到文件的映射（不含 .md 后缀）
        file_name_map: dict[str, Path] = {}
        for fp in permanent_files:
            name = fp.stem
            file_name_map[name] = fp

        # 扫描整个知识库中所有 .md 文件，收集所有 wikilink 目标
        all_wikilinks: dict[str, list[str]] = {}  # target -> [source_files]
        knowledge_dir = self.vault_path / "knowledge"
        if knowledge_dir.exists():
            for md_file in self._scan_md_files(knowledge_dir):
                rel = str(md_file.relative_to(self.vault_path))
                try:
                    content = md_file.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError):
                    continue
                links = _extract_wikilinks_stripped(content)
                for link in links:
                    if link not in all_wikilinks:
                        all_wikilinks[link] = []
                    all_wikilinks[link].append(rel)

        # 检查每个 permanent 文件是否被引用
        items: list[HungerItem] = []
        today = date.today()

        for fp in permanent_files:
            rel_path = str(fp.relative_to(self.vault_path))
            file_name = fp.stem

            # 检查是否有其他文件引用了此文件
            ref_sources = all_wikilinks.get(file_name, [])
            # 排除自引用
            ref_sources = [
                r for r in ref_sources if r != rel_path
            ]

            if ref_sources:
                # 被引用了，不是陈旧的
                continue

            # 未被引用，读取 frontmatter 获取时间信息
            try:
                content = fp.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            fm, _ = parse_frontmatter(content)
            modified_at = fm.get("modified_at") or fm.get("created_at", "")

            if modified_at:
                days = _days_between(str(modified_at), today)
            else:
                # 无法获取时间信息，使用文件修改时间
                try:
                    mtime = datetime.fromtimestamp(fp.stat().st_mtime)
                    days = (today - mtime.date()).days
                except OSError:
                    days = 99999

            if days >= 30:
                last_ref_date = ""
                if modified_at:
                    # 尝试提取日期部分
                    last_ref_date = str(modified_at)[:10]

                items.append(
                    HungerItem(
                        file=rel_path,
                        severity="medium",
                        message=f"该知识文件已 {days} 天未被引用",
                        suggestion="考虑审查内容是否仍然有效，或添加到相关笔记的引用中",
                        extra={
                            "days_since_modified": days,
                            "last_referenced": last_ref_date,
                        },
                    )
                )

        # 确定最高严重级别
        severity = "low"
        if any(item.severity == "high" for item in items):
            severity = "high"
        elif any(item.severity == "medium" for item in items):
            severity = "medium"

        return HungerSignal(
            name="stale_knowledge",
            description="陈旧知识：文件年龄超过30天且当前未被引用的知识文件",
            severity=severity,
            items=items,
        )

    # ------------------------------------------------------------------
    # 信号 2: 孤岛笔记检测
    # ------------------------------------------------------------------

    def detect_orphan_notes(self) -> HungerSignal:
        """
        检测孤岛笔记信号

        扫描 raw/ 目录下所有 .md 文件，检查每个文件是否被 knowledge/
        目录下的任何文件通过 wikilink 引用。未被引用的 raw 文件视为
        "未被消化"的孤岛笔记。

        Returns:
            HungerSignal 对象，包含所有孤岛笔记条目
        """
        raw_dir = self.vault_path / "raw"
        if not raw_dir.exists():
            return HungerSignal(
                name="orphan_notes",
                description="孤岛笔记：raw/ 中未被 knowledge/ 引用的文件",
                severity="low",
                items=[],
            )

        raw_files = self._scan_md_files(raw_dir)
        if not raw_files:
            return HungerSignal(
                name="orphan_notes",
                description="孤岛笔记：raw/ 中未被 knowledge/ 引用的文件",
                severity="low",
                items=[],
            )

        # 构建 raw 文件名集合（不含 .md 后缀）
        raw_names: set[str] = set()
        raw_name_to_path: dict[str, Path] = {}
        for fp in raw_files:
            name = fp.stem
            raw_names.add(name)
            raw_name_to_path[name] = fp

        # 扫描 knowledge/ 下所有文件，收集所有 wikilink 目标
        referenced_raw: set[str] = set()
        knowledge_dir = self.vault_path / "knowledge"
        if knowledge_dir.exists():
            for md_file in self._scan_md_files(knowledge_dir):
                try:
                    content = md_file.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError):
                    continue
                links = _extract_wikilinks_stripped(content)
                for link in links:
                    if link in raw_names:
                        referenced_raw.add(link)

        # 找出未被引用的 raw 文件
        orphan_names = raw_names - referenced_raw
        items: list[HungerItem] = []

        for name in sorted(orphan_names):
            fp = raw_name_to_path[name]
            rel_path = str(fp.relative_to(self.vault_path))
            items.append(
                HungerItem(
                    file=rel_path,
                    severity="high",
                    message="此原始笔记未被 knowledge/ 目录下的任何文件引用",
                    suggestion="考虑消化此文件或标记为已归档",
                )
            )

        severity = "low"
        if any(item.severity == "high" for item in items):
            severity = "high"
        elif any(item.severity == "medium" for item in items):
            severity = "medium"

        return HungerSignal(
            name="orphan_notes",
            description="孤岛笔记：raw/ 中未被 knowledge/ 引用的文件",
            severity=severity,
            items=items,
        )

    # ------------------------------------------------------------------
    # 信号 3: 压缩机会检测
    # ------------------------------------------------------------------

    def detect_compression_opportunity(self) -> HungerSignal:
        """
        检测压缩机会信号

        扫描 knowledge/literature/ 下的所有 summary 文件，提取每个
        summary 的 tags 字段。如果 3 个或更多 summary 共享相同的标签组合
        （至少 2 个相同标签），则标记为压缩机会，建议合并为 topic 页面。

        Returns:
            HungerSignal 对象，包含所有压缩机会条目
        """
        literature_dir = self.vault_path / "knowledge" / "literature"
        if not literature_dir.exists():
            return HungerSignal(
                name="compression_opportunity",
                description="压缩机会：可合并为 topic 页面的 summary 文件",
                severity="low",
                items=[],
            )

        # 扫描所有 summary 文件
        summary_files = self._scan_md_files(literature_dir)
        if not summary_files:
            return HungerSignal(
                name="compression_opportunity",
                description="压缩机会：可合并为 topic 页面的 summary 文件",
                severity="low",
                items=[],
            )

        # 收集每个 summary 的标签
        file_tags: dict[str, list[str]] = {}  # rel_path -> [tags]
        for fp in summary_files:
            rel_path = str(fp.relative_to(self.vault_path))
            try:
                content = fp.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            fm, _ = parse_frontmatter(content)
            tags = fm.get("tags", [])
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]
            if tags:
                file_tags[rel_path] = tags

        if len(file_tags) < 3:
            return HungerSignal(
                name="compression_opportunity",
                description="压缩机会：可合并为 topic 页面的 summary 文件",
                severity="low",
                items=[],
            )

        # 构建标签组合的倒排索引
        # tag_pair -> [files that have this pair]
        tag_pair_index: dict[tuple[str, str], list[str]] = {}
        for rel_path, tags in file_tags.items():
            # 生成所有标签对（排序后避免方向问题）
            sorted_tags = sorted(set(tags))
            for i in range(len(sorted_tags)):
                for j in range(i + 1, len(sorted_tags)):
                    pair = (sorted_tags[i], sorted_tags[j])
                    if pair not in tag_pair_index:
                        tag_pair_index[pair] = []
                    tag_pair_index[pair].append(rel_path)

        # 找出共享相同标签对且文件数 >= 3 的组
        items: list[HungerItem] = []
        seen_groups: set[frozenset[str]] = set()

        for pair, files in tag_pair_index.items():
            if len(files) >= 3:
                group_key = frozenset(files)
                if group_key in seen_groups:
                    continue
                seen_groups.add(group_key)

                # 收集这些文件共同拥有的所有标签
                shared_tags_set: set[str] = set()
                for f in files:
                    f_tags = set(file_tags.get(f, []))
                    if not shared_tags_set:
                        shared_tags_set = f_tags
                    else:
                        shared_tags_set &= f_tags

                shared_tags = sorted(shared_tags_set)
                if len(shared_tags) < 2:
                    # 至少需要 2 个相同标签
                    shared_tags = sorted(shared_tags)  # 如实报告实际共享的标签
                    if not shared_tags:
                        continue  # 没有共享标签则跳过

                items.append(
                    HungerItem(
                        file=", ".join(files),
                        severity="low",
                        message=f"{len(files)} 个 summary 共享标签: {', '.join(shared_tags)}",
                        suggestion="考虑合并为 topic 页面",
                        extra={
                            "files": files,
                            "shared_tags": shared_tags,
                        },
                    )
                )

        severity = "low"
        if any(item.severity == "high" for item in items):
            severity = "high"
        elif any(item.severity == "medium" for item in items):
            severity = "medium"

        return HungerSignal(
            name="compression_opportunity",
            description="压缩机会：可合并为 topic 页面的 summary 文件",
            severity=severity,
            items=items,
        )

    # ------------------------------------------------------------------
    # 信号 4: 覆盖缺口检测
    # ------------------------------------------------------------------

    def detect_coverage_gap(self) -> HungerSignal:
        """
        检测覆盖缺口信号

        扫描 knowledge/permanent/topics/ 下所有 topic-*.md 文件，
        搜索包含 [待确认]、[知识缺口]、TODO、TBD、待补充 等标记的行。

        Returns:
            HungerSignal 对象，包含所有覆盖缺口条目
        """
        topics_dir = self.vault_path / "knowledge" / "permanent" / "topics"
        if not topics_dir.exists():
            return HungerSignal(
                name="coverage_gap",
                description="覆盖缺口：topic 文件中包含待确认/TODO 标记",
                severity="low",
                items=[],
            )

        # 扫描所有 topic-*.md 文件
        topic_files = [
            fp
            for fp in self._scan_md_files(topics_dir)
            if fp.stem.startswith("topic-")
        ]

        if not topic_files:
            return HungerSignal(
                name="coverage_gap",
                description="覆盖缺口：topic 文件中包含待确认/TODO 标记",
                severity="low",
                items=[],
            )

        items: list[HungerItem] = []

        for fp in topic_files:
            rel_path = str(fp.relative_to(self.vault_path))
            try:
                content = fp.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            # 逐行扫描覆盖缺口标记
            found_markers: list[str] = []
            marker_lines: list[int] = []

            for line_num, line in enumerate(content.splitlines(), start=1):
                for marker in self.COVERAGE_GAP_MARKERS:
                    pattern = re.compile(r'\b' + re.escape(marker) + r'\b')
                    if pattern.search(line):
                        if marker not in found_markers:
                            found_markers.append(marker)
                        if line_num not in marker_lines:
                            marker_lines.append(line_num)

            if found_markers:
                items.append(
                    HungerItem(
                        file=rel_path,
                        severity="medium",
                        message=f"发现 {len(found_markers)} 种覆盖缺口标记",
                        suggestion="审查并补充缺失的知识内容",
                        extra={
                            "markers": found_markers,
                            "lines": marker_lines,
                        },
                    )
                )

        severity = "low"
        if any(item.severity == "high" for item in items):
            severity = "high"
        elif any(item.severity == "medium" for item in items):
            severity = "medium"

        return HungerSignal(
            name="coverage_gap",
            description="覆盖缺口：topic 文件中包含待确认/TODO 标记",
            severity=severity,
            items=items,
        )

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    def _scan_md_files(self, directory: Path) -> list[Path]:
        """
        递归扫描目录下所有 .md 文件，跳过非知识目录。

        委托给 _common.scan_md_files 实现。

        Args:
            directory: 要扫描的目录路径

        Returns:
            .md 文件的 Path 列表
        """
        return scan_md_files(directory)


# ---------------------------------------------------------------------------
# 便捷入口
# ---------------------------------------------------------------------------


def scan_hunger(
    vault_path: str, signals: list[str] | None = None
) -> HungerReport:
    """
    便捷函数：快速扫描知识库的饥饿信号

    Args:
        vault_path: 知识库根目录路径
        signals: 要扫描的信号名称列表，为 None 时扫描全部

    Returns:
        HungerReport 扫描报告
    """
    engine = HungerEngine(vault_path)
    return engine.scan_all(signals)


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------


def main():
    """
    命令行入口函数。

    用法:
        python hunger.py --vault /path/to/vault [--format markdown|json|myco]
        python hunger.py --vault /path/to/vault --signal stale_knowledge,orphan_notes
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="知识系统饥饿信号扫描工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
信号类型:
  stale_knowledge         陈旧知识（>30天未被引用）
  orphan_notes            孤岛笔记（raw 文件未被消化）
  compression_opportunity 压缩机会（可合并的 summary）
  coverage_gap            覆盖缺口（待确认标记）

输出格式:
  markdown   Markdown 格式报告（默认）
  json       JSON 格式
  myco       Myco hunger 兼容格式

示例:
  python hunger.py --vault /path/to/vault
  python hunger.py --vault /path/to/vault --format json
  python hunger.py --vault /path/to/vault --signal stale_knowledge
        """,
    )
    parser.add_argument("vault_path", help="知识库根目录路径")
    parser.add_argument(
        "--format", default="markdown",
        choices=["markdown", "json", "myco"],
        help="输出格式（默认: markdown）",
    )
    parser.add_argument(
        "--signal", default="",
        help="指定扫描的信号类型（逗号分隔，为空则扫描全部）",
    )

    args = parser.parse_args()

    signals = args.signal.split(",") if args.signal else None
    report = scan_hunger(vault_path=args.vault_path, signals=signals)

    if args.format == "json":
        print(report.to_json())
    elif args.format == "myco":
        import json
        print(json.dumps(report.to_myco_hunger(), indent=2, ensure_ascii=False))
    else:
        print(report.to_markdown())


if __name__ == "__main__":
    main()
