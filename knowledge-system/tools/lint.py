"""
知识系统 Lint 自动化检查工具。

基于 LocalClient 模式，对知识库进行多维度自动化检查，
帮助维护知识系统的结构完整性和内容质量。

功能列表：
    - L-Link: 断链检查，扫描所有 wikilink 并验证目标文件是否存在
    - L-Orphan: 孤岛文件检查，发现未被引用的知识文件
    - L-Frontmatter: Frontmatter 完整性检查，验证元数据字段
    - L-Source: 来源完整性检查，确保原始资料有可追溯来源
    - L-Duplicate: 重复概念检测，发现潜在重复的概念卡片

作者: Knowledge System Automation
"""

import logging
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from _common import SKIP_DIRS, WIKILINK_PATTERN, parse_frontmatter, extract_wikilinks, scan_md_files, read_file

# 模块级日志
logger = logging.getLogger(__name__)


# ==================== 数据类定义 ====================


@dataclass
class LintItem:
    """
    单条 Lint 检查结果项。

    Attributes:
        file: 相关文件路径（相对于知识库根目录）
        message: 问题描述
        level: 严重级别（error / warning / info）
        line: 行号（可选，默认为 0）
        extra: 额外信息字典（可选）
    """

    file: str
    message: str
    level: str
    line: int = 0
    extra: dict = field(default_factory=dict)


@dataclass
class LintDimension:
    """
    单个检查维度的结果集合。

    Attributes:
        name: 维度名称（如 "L-Link"）
        description: 维度描述
        items: 该维度下的所有检查结果项
    """

    name: str
    description: str
    items: list = field(default_factory=list)

    @property
    def error_count(self) -> int:
        """返回 error 级别的结果数量。"""
        return sum(1 for item in self.items if item.level == "error")

    @property
    def warning_count(self) -> int:
        """返回 warning 级别的结果数量。"""
        return sum(1 for item in self.items if item.level == "warning")

    @property
    def info_count(self) -> int:
        """返回 info 级别的结果数量。"""
        return sum(1 for item in self.items if item.level == "info")


@dataclass
class LintReport:
    """
    Lint 检查的完整报告。

    Attributes:
        dimensions: 各维度的检查结果列表
        vault_path: 知识库根目录路径
        timestamp: 报告生成时间戳
    """

    dimensions: list
    vault_path: str
    timestamp: str

    @property
    def total_errors(self) -> int:
        """返回所有维度中 error 级别的总数。"""
        return sum(d.error_count for d in self.dimensions)

    @property
    def total_warnings(self) -> int:
        """返回所有维度中 warning 级别的总数。"""
        return sum(d.warning_count for d in self.dimensions)

    @property
    def has_errors(self) -> bool:
        """是否存在 error 级别的问题。"""
        return self.total_errors > 0

    def to_dict(self) -> dict:
        """
        将报告转换为字典格式。

        Returns:
            包含完整报告信息的字典
        """
        return {
            "vault_path": self.vault_path,
            "timestamp": self.timestamp,
            "total_errors": self.total_errors,
            "total_warnings": self.total_warnings,
            "dimensions": [
                {
                    "dimension": d.name,
                    "level": d.items[0].level if d.items else "ok",
                    "description": d.description,
                    "error_count": d.error_count,
                    "warning_count": d.warning_count,
                    "info_count": d.info_count,
                    "items": [
                        {
                            "file": item.file,
                            "message": item.message,
                            "level": item.level,
                            "line": item.line,
                            **item.extra,
                        }
                        for item in d.items
                    ],
                }
                for d in self.dimensions
            ],
        }

    def to_json(self, indent: int = 2) -> str:
        """
        将报告转换为 JSON 格式字符串。

        Args:
            indent: JSON 缩进空格数

        Returns:
            JSON 格式的报告字符串
        """
        import json
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def to_markdown(self) -> str:
        """
        将报告转换为 Markdown 格式。

        Returns:
            Markdown 格式的报告字符串
        """
        lines = [
            f"# 知识系统 Lint 报告",
            f"",
            f"**知识库路径**: `{self.vault_path}`",
            f"**检查时间**: {self.timestamp}",
            f"**错误数**: {self.total_errors}  ",
            f"**警告数**: {self.total_warnings}",
            f"",
        ]

        for dim in self.dimensions:
            status_icon = "OK" if not dim.items else ("!!" if dim.error_count > 0 else "!?")
            lines.append(f"## {status_icon} {dim.name} - {dim.description}")
            lines.append(f"")
            lines.append(f"- 错误: {dim.error_count} | 警告: {dim.warning_count} | 信息: {dim.info_count}")
            lines.append(f"")

            if dim.items:
                lines.append(f"| 文件 | 行号 | 级别 | 问题描述 |")
                lines.append(f"|------|------|------|----------|")
                for item in dim.items:
                    extra_info = ""
                    if item.extra:
                        extra_parts = [f"{k}: {v}" for k, v in item.extra.items()]
                        extra_info = f" ({', '.join(extra_parts)})" if extra_parts else ""
                    lines.append(
                        f"| `{item.file}` | {item.line or '-'} | {item.level} | {item.message}{extra_info} |"
                    )
                lines.append("")

            if not dim.items:
                lines.append("> 未发现问题。")
                lines.append("")

        return "\n".join(lines)



# ==================== LintEngine 主类 ====================


class LintEngine:
    """
    知识系统 Lint 检查引擎。

    基于 LocalClient 模式，对知识库进行多维度自动化检查。
    支持运行全部或指定维度的检查，并生成结构化的检查报告。

    检查维度：
        - L-Link: 断链检查
        - L-Orphan: 孤岛文件检查
        - L-Frontmatter: Frontmatter 完整性检查
        - L-Source: 来源完整性检查
        - L-Duplicate: 重复概念检测
    """

    def __init__(self, vault_path: str):
        """
        初始化 Lint 检查引擎。

        Args:
            vault_path: 知识库根目录的绝对路径
        """
        self.vault_path = Path(vault_path).resolve()

        if not self.vault_path.exists():
            raise FileNotFoundError(f"知识库目录不存在: {self.vault_path}")

        logger.info(f"Lint 引擎初始化，知识库路径: {self.vault_path}")

    def _rel(self, filepath) -> str:
        """
        将绝对路径转换为相对于知识库根目录的相对路径。

        Args:
            filepath: 绝对路径或 Path 对象

        Returns:
            相对路径字符串
        """
        try:
            return os.path.relpath(str(filepath), str(self.vault_path))
        except ValueError:
            return str(filepath)

    def _scan_md_files(self, *subdirs) -> list:
        """
        扫描指定子目录下的所有 .md 文件。

        委托给 _common.scan_md_files 执行实际扫描。

        Args:
            *subdirs: 可变数量的子目录路径（相对于知识库根目录）

        Returns:
            匹配的 .md 文件 Path 对象列表
        """
        return scan_md_files(self.vault_path, *subdirs)

    def _read_file(self, filepath) -> str:
        """
        安全读取文件内容。

        委托给 _common.read_file 执行实际读取。

        Args:
            filepath: 文件 Path 对象

        Returns:
            文件内容字符串，读取失败时返回空字符串
        """
        return read_file(filepath)

    def _resolve_link_target(self, link_target: str) -> bool:
        """
        检查 wikilink 目标是否在知识库中存在。

        支持直接匹配和递归搜索，兼容 .md 和 .canvas 扩展名。

        Args:
            link_target: wikilink 中的目标名称（不含扩展名）

        Returns:
            目标文件是否存在
        """
        # 尝试直接匹配
        possible_names = [f"{link_target}.md", f"{link_target}.canvas"]
        for name in possible_names:
            if (self.vault_path / name).exists():
                return True

        # 递归搜索
        for name in possible_names:
            for f in self.vault_path.rglob(name):
                if any(skip in f.parts for skip in SKIP_DIRS):
                    continue
                return True

        return False

    # ==================== 公共接口 ====================

    def run_all(self, dimensions: list = None) -> LintReport:
        """
        运行所有或指定维度的检查。

        Args:
            dimensions: 要运行的维度名称列表，为 None 时运行全部维度。
                       可选值: ["L-Link", "L-Orphan", "L-Frontmatter", "L-Source", "L-Duplicate"]

        Returns:
            包含所有检查结果的 LintReport 对象
        """
        all_checks = {
            "L-Link": self.check_links,
            "L-Orphan": self.check_orphans,
            "L-Frontmatter": self.check_frontmatter,
            "L-Source": self.check_sources,
            "L-Duplicate": self.check_duplicates,
        }

        if dimensions is None:
            dimensions = list(all_checks.keys())

        results = []
        for dim_name in dimensions:
            if dim_name in all_checks:
                logger.info(f"正在运行检查: {dim_name}")
                try:
                    result = all_checks[dim_name]()
                    results.append(result)
                except Exception as e:
                    logger.error(f"检查 {dim_name} 执行失败: {e}")
                    results.append(LintDimension(
                        name=dim_name,
                        description=f"{dim_name} 检查执行异常",
                        items=[LintItem(
                            file="",
                            message=f"检查执行失败: {e}",
                            level="error",
                        )],
                    ))
            else:
                logger.warning(f"未知维度: {dim_name}")

        return LintReport(
            dimensions=results,
            vault_path=str(self.vault_path),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    def check_links(self) -> LintDimension:
        """
        L-Link 断链检查。

        扫描知识库中所有 .md 文件内的 wikilink，
        验证每个链接的目标文件是否存在。
        跳过 .obsidian 等非知识目录。

        Returns:
            LintDimension 对象，包含所有断链信息
        """
        items = []
        md_files = self._scan_md_files()

        for md_file in md_files:
            content = self._read_file(md_file)
            if not content:
                continue

            # 使用 WIKILINK_PATTERN 直接匹配以获取行号信息
            for match in WIKILINK_PATTERN.finditer(content):
                link_target = match.group(1)
                line_number = content[:match.start()].count("\n") + 1
                if not self._resolve_link_target(link_target):
                    items.append(LintItem(
                        file=self._rel(md_file),
                        message=f"断链: [[{link_target}]]",
                        level="error",
                        line=line_number,
                        extra={"link": link_target},
                    ))

        logger.info(f"L-Link 检查完成，发现 {len(items)} 个断链")
        return LintDimension(
            name="L-Link",
            description="断链检查 - 验证 wikilink 目标文件是否存在",
            items=items,
        )

    def check_orphans(self) -> LintDimension:
        """
        L-Orphan 孤岛文件检查。

        扫描 knowledge/permanent/concepts/ 和 knowledge/permanent/topics/
        下的 .md 文件，检查每个文件是否被其他文件通过 wikilink 引用。
        排除索引文件（index.md, moc-*.md）。

        Returns:
            LintDimension 对象，包含所有孤岛文件信息
        """
        items = []

        # 扫描目标目录
        target_files = self._scan_md_files(
            "knowledge/permanent/concepts",
            "knowledge/permanent/topics",
        )

        # 排除索引文件
        target_files = [
            f for f in target_files
            if f.name != "index.md" and not f.name.startswith("moc-")
        ]

        if not target_files:
            logger.info("L-Orphan 检查完成，未找到目标文件")
            return LintDimension(
                name="L-Orphan",
                description="孤岛文件检查 - 发现未被引用的知识文件",
                items=items,
            )

        # 构建文件名到文件的映射（不含扩展名）
        file_stem_map = {}
        for f in target_files:
            stem = f.stem
            if stem not in file_stem_map:
                file_stem_map[stem] = []
            file_stem_map[stem].append(f)

        # 扫描所有 .md 文件，统计反向链接
        all_files = self._scan_md_files()
        backlink_counts = {f: 0 for f in target_files}

        for md_file in all_files:
            content = self._read_file(md_file)
            if not content:
                continue

            links = extract_wikilinks(content)
            for link_target in links:
                if link_target in file_stem_map:
                    for target_file in file_stem_map[link_target]:
                        # 排除自引用
                        if target_file != md_file:
                            backlink_counts[target_file] += 1

        # 筛选反向链接为 0 的文件
        for f, count in backlink_counts.items():
            if count == 0:
                items.append(LintItem(
                    file=self._rel(f),
                    message=f"孤岛文件: 无反向链接",
                    level="warning",
                    extra={"backlinks": 0},
                ))

        logger.info(f"L-Orphan 检查完成，发现 {len(items)} 个孤岛文件")
        return LintDimension(
            name="L-Orphan",
            description="孤岛文件检查 - 发现未被引用的知识文件",
            items=items,
        )

    def check_frontmatter(self) -> LintDimension:
        """
        L-Frontmatter Frontmatter 完整性检查。

        检查 knowledge/ 目录下所有 .md 文件是否有 YAML frontmatter，
        并验证不同类型文件是否包含必需的字段。

        检查规则：
            - concept-*.md: 必须包含 id, title, created_at, tags
            - topic-*.md: 必须包含 id, title, created_at, related_concepts
            - raw/ 目录下文件: 必须包含 id, title, source_type, status, captured_at

        Returns:
            LintDimension 对象，包含所有 frontmatter 问题
        """
        items = []

        # 定义各类型文件的必需字段
        required_fields = {
            "concept": ["id", "title", "created_at", "tags"],
            "topic": ["id", "title", "created_at", "related_concepts"],
            "raw": ["id", "title", "source_type", "status", "captured_at"],
        }

        # 扫描 knowledge/ 和 raw/ 目录
        md_files = self._scan_md_files("knowledge", "raw")

        for md_file in md_files:
            content = self._read_file(md_file)
            if not content:
                continue

            rel_path = self._rel(md_file)
            filename = md_file.name

            # 检查是否有 frontmatter
            if not content.startswith("---"):
                items.append(LintItem(
                    file=rel_path,
                    message="缺少 YAML frontmatter",
                    level="warning",
                ))
                continue

            # 解析 frontmatter
            metadata, _ = parse_frontmatter(content)

            # 判断文件类型并检查必需字段
            if filename.startswith("concept-"):
                file_type = "concept"
            elif filename.startswith("topic-"):
                file_type = "topic"
            elif rel_path.startswith("raw" + os.sep) or rel_path.startswith("raw/"):
                file_type = "raw"
            else:
                # 非 concept/topic/raw 文件，仅检查是否有 frontmatter
                continue

            required = required_fields.get(file_type, [])
            missing = [f for f in required if f not in metadata or not metadata[f]]

            if missing:
                items.append(LintItem(
                    file=rel_path,
                    message=f"frontmatter 缺少字段: {', '.join(missing)}",
                    level="warning",
                    extra={
                        "file_type": file_type,
                        "missing_fields": missing,
                    },
                ))

        logger.info(f"L-Frontmatter 检查完成，发现 {len(items)} 个问题")
        return LintDimension(
            name="L-Frontmatter",
            description="Frontmatter 完整性检查 - 验证元数据字段是否齐全",
            items=items,
        )

    def check_sources(self) -> LintDimension:
        """
        L-Source 来源完整性检查。

        检查原始资料的来源信息是否完整：
            - raw/ 目录下文件必须包含 source_url 或 source_type 字段
            - knowledge/literature/ 下的 summary 文件必须包含 source 引用

        Returns:
            LintDimension 对象，包含所有来源问题
        """
        items = []

        # 检查 raw/ 目录
        raw_files = self._scan_md_files("raw")
        for md_file in raw_files:
            content = self._read_file(md_file)
            if not content:
                continue

            rel_path = self._rel(md_file)
            metadata, body = parse_frontmatter(content)

            issues = []
            if "source_url" not in metadata and "source_type" not in metadata:
                issues.append("缺少来源信息（至少需要 source_url 或 source_type）")

            if issues:
                items.append(LintItem(
                    file=rel_path,
                    message=f"来源信息不完整: {'; '.join(issues)}",
                    level="warning",
                    extra={"issues": issues},
                ))

        # 检查 knowledge/literature/ 下的 summary 文件
        lit_files = self._scan_md_files("knowledge/literature")
        for md_file in lit_files:
            if "summary" not in md_file.name.lower():
                continue

            content = self._read_file(md_file)
            if not content:
                continue

            rel_path = self._rel(md_file)
            metadata, body = parse_frontmatter(content)

            # 检查 frontmatter 中是否有 source 相关字段
            source_fields = [k for k in metadata if "source" in k.lower()]
            # 检查正文中是否有 source 引用（wikilink 或 source 关键词）
            has_source_in_body = bool(re.search(
                r'(?:source|来源|引用|参考)', body, re.IGNORECASE
            ))

            if not source_fields and not has_source_in_body:
                items.append(LintItem(
                    file=rel_path,
                    message="summary 文件缺少 source 引用",
                    level="warning",
                    extra={"issues": ["missing source reference"]},
                ))

        logger.info(f"L-Source 检查完成，发现 {len(items)} 个问题")
        return LintDimension(
            name="L-Source",
            description="来源完整性检查 - 确保原始资料有可追溯来源",
            items=items,
        )

    def check_duplicates(self) -> LintDimension:
        """
        L-Duplicate 重复概念检测。

        扫描 knowledge/permanent/concepts/ 下的所有 concept-*.md 文件，
        提取每个概念卡的标题和标签，通过以下方式检测潜在重复：
            - 标题相似度：一个标题包含另一个标题的关键词
            - 标签重叠度：共享标签数 >= 3 视为潜在重复

        Returns:
            LintDimension 对象，包含所有潜在重复项
        """
        items = []

        # 扫描概念文件
        concept_files = self._scan_md_files("knowledge/permanent/concepts")
        concept_files = [f for f in concept_files if f.name.startswith("concept-")]

        if len(concept_files) < 2:
            logger.info("L-Duplicate 检查完成，概念文件不足 2 个，跳过检查")
            return LintDimension(
                name="L-Duplicate",
                description="重复概念检测 - 发现潜在重复的概念卡片",
                items=items,
            )

        # 提取每个概念的标题和标签
        concepts = []
        for md_file in concept_files:
            content = self._read_file(md_file)
            if not content:
                continue

            metadata, _ = parse_frontmatter(content)
            title = metadata.get("title", "")
            tags = metadata.get("tags", [])

            # tags 可能是列表或字符串
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]

            concepts.append({
                "file": md_file,
                "rel_path": self._rel(md_file),
                "title": str(title).lower(),
                "tags": set(str(t).lower() for t in tags),
            })

        # 两两比较
        for i in range(len(concepts)):
            for j in range(i + 1, len(concepts)):
                a = concepts[i]
                b = concepts[j]
                reasons = []

                # 标题相似度检查：包含关系
                title_a_words = set(a["title"].split())
                title_b_words = set(b["title"].split())
                # 对中文标题：如果 split 后只有一个"词"且长度 > 4，按单字分割
                if len(title_a_words) == 1 and len(list(title_a_words)[0]) > 4:
                    title_a_words = set(c for c in list(title_a_words)[0] if c.strip())
                if len(title_b_words) == 1 and len(list(title_b_words)[0]) > 4:
                    title_b_words = set(c for c in list(title_b_words)[0] if c.strip())
                # 去除常见停用词
                stop_words = {"的", "与", "和", "在", "是", "了", "the", "a", "an", "of", "and", "in", "is"}
                title_a_words -= stop_words
                title_b_words -= stop_words

                if title_a_words and title_b_words:
                    # 检查一个标题是否包含另一个标题的关键词
                    if title_a_words & title_b_words:
                        shared_words = title_a_words & title_b_words
                        # 至少共享有意义的词（长度 > 1）
                        meaningful_shared = [w for w in shared_words if len(w) > 1]
                        # 要求：共享词数 >= 2，或共享词占较短标题词数的 50% 以上
                        min_word_count = min(len(title_a_words), len(title_b_words))
                        if meaningful_shared and (
                            len(meaningful_shared) >= 2
                            or len(meaningful_shared) / min_word_count >= 0.5
                        ):
                            reasons.append(
                                f"标题关键词重叠: {', '.join(meaningful_shared)}"
                            )

                # 标签重叠度检查
                if a["tags"] and b["tags"]:
                    shared_tags = a["tags"] & b["tags"]
                    if len(shared_tags) >= 3:
                        reasons.append(f"共享标签: {', '.join(sorted(shared_tags))}")

                if reasons:
                    items.append(LintItem(
                        file=a["rel_path"],
                        message=f"与 `{b['rel_path']}` 潜在重复",
                        level="info",
                        extra={
                            "file_a": a["rel_path"],
                            "file_b": b["rel_path"],
                            "reason": "; ".join(reasons),
                        },
                    ))

        logger.info(f"L-Duplicate 检查完成，发现 {len(items)} 个潜在重复")
        return LintDimension(
            name="L-Duplicate",
            description="重复概念检测 - 发现潜在重复的概念卡片",
            items=items,
        )


# ==================== 命令行入口 ====================


def main():
    """
    命令行入口函数。

    用法:
        python lint.py /path/to/vault [--dimension L-Link L-Orphan] [--format json|markdown]
    """
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="知识系统 Lint 检查工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
检查维度:
  L-Link        断链检查
  L-Orphan      孤岛文件检查
  L-Frontmatter Frontmatter 完整性检查
  L-Source      来源完整性检查
  L-Duplicate   重复概念检测

示例:
  python lint.py /path/to/vault
  python lint.py /path/to/vault --dimension L-Link L-Orphan
  python lint.py /path/to/vault --format json
        """,
    )
    parser.add_argument(
        "vault_path",
        help="知识库根目录路径",
    )
    parser.add_argument(
        "--dimension", "-d",
        nargs="+",
        choices=["L-Link", "L-Orphan", "L-Frontmatter", "L-Source", "L-Duplicate"],
        help="指定要运行的检查维度（默认运行全部）",
    )
    parser.add_argument(
        "--format", "-f",
        choices=["text", "json", "markdown"],
        default="text",
        help="输出格式（默认: text）",
    )

    args = parser.parse_args()

    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    try:
        engine = LintEngine(args.vault_path)
        report = engine.run_all(args.dimension)

        if args.format == "json":
            print(report.to_json())
        elif args.format == "markdown":
            print(report.to_markdown())
        else:
            # 纯文本格式
            print(f"知识系统 Lint 报告")
            print(f"知识库: {report.vault_path}")
            print(f"时间: {report.timestamp}")
            print(f"错误: {report.total_errors} | 警告: {report.total_warnings}")
            print()

            for dim in report.dimensions:
                total = len(dim.items)
                if total == 0:
                    print(f"  [{dim.name}] OK")
                else:
                    print(f"  [{dim.name}] {total} 个问题 (E:{dim.error_count} W:{dim.warning_count} I:{dim.info_count})")
                    for item in dim.items[:10]:  # 最多显示 10 条
                        line_info = f":{item.line}" if item.line else ""
                        print(f"    {item.level.upper()} {item.file}{line_info} - {item.message}")
                    if total > 10:
                        print(f"    ... 还有 {total - 10} 个问题")

            print()
            if report.has_errors:
                print("检查完成，存在错误，请修复后重新检查。")
                sys.exit(1)
            elif report.total_warnings > 0:
                print("检查完成，存在警告，建议处理。")
                sys.exit(0)
            else:
                print("检查完成，一切正常。")
                sys.exit(0)

    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"意外错误: {e}", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
