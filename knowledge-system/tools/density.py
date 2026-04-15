"""
链接密度监控与突触生成检查工具。

文件描述：
    本模块实现了知识系统中链接密度的计算、评估和监控功能，
    同时提供突触生成检查（验证新概念卡是否充分链接到已有概念），
    以及基于标签相似度的连接建议功能。

功能列表：
    1. compute_density()       - 计算整个知识系统的链接密度，生成密度报告
    2. check_synaptogenesis()  - 检查单个文件的突触生成情况（新概念卡链接充分性）
    3. get_node_stats()        - 获取单个知识节点的出链、入链等统计信息
    4. find_weak_nodes()       - 找出链接数低于阈值的薄弱节点
    5. suggest_connections()   - 基于标签 Jaccard 相似度建议可能的连接目标

依赖说明：
    - 仅扫描 knowledge/permanent/ 下的 .md 文件作为知识节点
    - 出链目标可以是知识库中任意 .md 文件
    - 使用正则表达式提取 Obsidian 风格的 wikilink
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from _common import WIKILINK_PATTERN, extract_wikilinks, read_file


# ---------------------------------------------------------------------------
# 常量定义
# ---------------------------------------------------------------------------

# 目标链接密度：每个知识节点平均至少 3 个连接
TARGET_DENSITY: float = 3.0

# 突触生成检查中，新概念卡要求的最少出链数
SYNAPSE_MIN_LINKS: int = 2

# 知识节点所在目录（相对于 vault_path）
PERMANENT_DIR: str = "knowledge/permanent"

# Frontmatter 标签提取正则：匹配 tags: 下的列表项
TAG_PATTERN: re.Pattern = re.compile(
    r'^tags:\s*\n((?:\s+-\s+.+\n?)+)',
    re.MULTILINE,
)

# 单个标签提取正则
TAG_ITEM_PATTERN: re.Pattern = re.compile(r'-\s+(.+)')


# ---------------------------------------------------------------------------
# 数据类定义
# ---------------------------------------------------------------------------

@dataclass
class NodeStats:
    """
    单个知识节点的链接统计数据。

    Attributes:
        file:         文件路径（相对于 vault_path）
        out_links:    出链数量（此文件引用了多少其他文件）
        in_links:     入链数量（多少其他文件引用了此文件）
        total_links:  总链接数（出链 + 入链）
        tags:         文件标签列表
    """

    file: str
    out_links: int = 0
    in_links: int = 0
    tags: list[str] = field(default_factory=list)

    @property
    def total_links(self) -> int:
        """总链接数 = 出链 + 入链。"""
        return self.out_links + self.in_links

    @property
    def density_score(self) -> float:
        """
        密度分数 = total_links / max(1, expected_links)。

        expected_links 基于 TARGET_DENSITY 计算，
        这里简化为 total_links / max(1, TARGET_DENSITY)，
        用于衡量单个节点的链接充分程度。
        """
        return self.total_links / max(1, TARGET_DENSITY)


@dataclass
class SynapseCheck:
    """
    突触生成检查结果。

    用于验证新创建的概念卡是否链接到足够的已有概念。

    Attributes:
        file:            被检查的文件路径
        out_links:       实际出链数量
        required_min:    要求的最少链接数（默认 2）
        passed:          是否通过检查
        linked_concepts: 已链接的概念列表
        suggestions:     建议链接的概念列表
    """

    file: str
    out_links: int = 0
    required_min: int = SYNAPSE_MIN_LINKS
    passed: bool = False
    linked_concepts: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)


@dataclass
class DensityReport:
    """
    知识系统整体链接密度报告。

    Attributes:
        overall_density:  整体密度 = 总链接数 / 节点数
        target_density:   目标密度（3.0）
        node_count:       节点总数
        total_links:      总链接数（所有节点的出链之和）
        nodes:            各节点统计列表
        weak_nodes:       薄弱节点列表（链接数低于阈值）
    """

    overall_density: float = 0.0
    target_density: float = TARGET_DENSITY
    node_count: int = 0
    total_links: int = 0
    nodes: list[NodeStats] = field(default_factory=list)
    weak_nodes: list[NodeStats] = field(default_factory=list)

    @property
    def meets_target(self) -> bool:
        """是否达到目标密度。"""
        return self.overall_density >= self.target_density

    def to_dict(self) -> dict:
        """
        将报告转换为字典格式，便于序列化。

        Returns:
            包含报告所有字段的字典。
        """
        return {
            "overall_density": round(self.overall_density, 2),
            "target_density": self.target_density,
            "node_count": self.node_count,
            "total_links": self.total_links,
            "meets_target": self.meets_target,
            "weak_node_count": len(self.weak_nodes),
            "weak_nodes": [
                {
                    "file": n.file,
                    "out_links": n.out_links,
                    "in_links": n.in_links,
                    "total_links": n.total_links,
                }
                for n in self.weak_nodes
            ],
            "generated_at": datetime.now().isoformat(),
        }

    def to_markdown(self) -> str:
        """
        将报告转换为 Markdown 格式，便于阅读和归档。

        Returns:
            Markdown 格式的报告字符串。
        """
        status_icon = "PASS" if self.meets_target else "FAIL"
        lines: list[str] = [
            "# 链接密度报告",
            "",
            f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 概览",
            "",
            f"| 指标 | 值 |",
            f"|------|------|",
            f"| 整体密度 | {self.overall_density:.2f} |",
            f"| 目标密度 | {self.target_density:.1f} |",
            f"| 是否达标 | {status_icon} |",
            f"| 节点总数 | {self.node_count} |",
            f"| 总链接数 | {self.total_links} |",
            f"| 薄弱节点数 | {len(self.weak_nodes)} |",
            "",
        ]

        if self.weak_nodes:
            lines.append("## 薄弱节点")
            lines.append("")
            lines.append("| 文件 | 出链 | 入链 | 总链接 |")
            lines.append("|------|------|------|--------|")
            for n in sorted(self.weak_nodes, key=lambda x: x.total_links):
                lines.append(
                    f"| {n.file} | {n.out_links} | {n.in_links} | {n.total_links} |"
                )
            lines.append("")

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# DensityEngine 核心引擎
# ---------------------------------------------------------------------------

class DensityEngine:
    """
    链接密度监控与突触生成检查引擎。

    负责扫描知识库中的概念卡和主题页，计算链接密度，
    评估知识网络的连通性，并提供连接建议。

    Attributes:
        vault_path:      知识库根目录的绝对路径
        permanent_path:  knowledge/permanent/ 的绝对路径
    """

    def __init__(self, vault_path: str):
        """
        初始化密度引擎。

        Args:
            vault_path: 知识库根目录路径。
        """
        self.vault_path = Path(vault_path).resolve()
        self.permanent_path = self.vault_path / PERMANENT_DIR

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    def _get_permanent_files(self) -> list[Path]:
        """
        获取 knowledge/permanent/ 下所有 .md 文件的路径列表。

        Returns:
            .md 文件的 Path 对象列表。
        """
        if not self.permanent_path.exists():
            return []
        return sorted(self.permanent_path.rglob("*.md"))

    def _read_file(self, file_path: Path) -> str:
        """
        读取文件内容，失败时返回空字符串。

        委托给 _common.read_file 实现。

        Args:
            file_path: 文件路径。

        Returns:
            文件文本内容。
        """
        return read_file(file_path)

    @staticmethod
    def _extract_tags(content: str) -> list[str]:
        """
        从文件 frontmatter 中提取标签列表。

        支持两种格式：
        1. YAML 列表格式: tags:\\n  - item1\\n  - item2
        2. 内联格式: tags: [a, b, c] 或 tags: a, b, c

        Args:
            content: Markdown 文件内容。

        Returns:
            标签名称列表。
        """
        tags: list[str] = []
        block_match = TAG_PATTERN.search(content)
        if block_match:
            block = block_match.group(1)
            for item in TAG_ITEM_PATTERN.findall(block):
                tag = item.strip().lstrip("#").strip()
                if tag:
                    tags.append(tag)
            return tags

        # 尝试内联格式: tags: [a, b, c] 或 tags: a, b, c
        inline_match = re.search(r'^tags:\s*(.+)$', content, re.MULTILINE)
        if inline_match:
            value = inline_match.group(1).strip()
            if value.startswith('[') and value.endswith(']'):
                tags = [t.strip().lstrip("#").strip() for t in value[1:-1].split(',') if t.strip()]
            else:
                tags = [t.strip().lstrip("#").strip() for t in value.split(',') if t.strip()]
        return tags

    def _resolve_link_target(self, link_name: str) -> Optional[str]:
        """
        尝试将 wikilink 名称解析为知识库中的实际 .md 文件路径。

        查找逻辑：
        1. 直接在 vault_path 下查找 link_name.md
        2. 递归搜索 vault_path 下名为 link_name.md 的文件

        Args:
            link_name: wikilink 中的目标名称。

        Returns:
            找到的文件相对路径，未找到则返回 None。
        """
        # 尝试直接匹配
        direct = self.vault_path / f"{link_name}.md"
        if direct.exists():
            return f"{link_name}.md"

        # 递归搜索（仅在 vault_path 下）
        for p in self.vault_path.rglob(f"{link_name}.md"):
            return str(p.relative_to(self.vault_path))

        return None

    def _build_link_index(
        self, permanent_files: list[Path]
    ) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
        """
        构建出链索引和入链反向索引。

        Args:
            permanent_files: knowledge/permanent/ 下的 .md 文件列表。

        Returns:
            (out_index, in_index) 元组：
            - out_index: {文件相对路径: [链接目标相对路径列表]}
            - in_index:  {文件相对路径: [引用来源相对路径列表]}
        """
        out_index: dict[str, list[str]] = {}
        in_index: dict[str, list[str]] = {}

        # 收集所有 .md 文件名到相对路径的映射，用于快速解析
        all_md_files: dict[str, str] = {}
        for p in self.vault_path.rglob("*.md"):
            rel_str = str(p.relative_to(self.vault_path))
            stem = p.stem
            # 优先保留 permanent 目录下的文件，避免同名文件被覆盖
            if stem not in all_md_files or 'permanent' in rel_str:
                all_md_files[stem] = rel_str

        for fpath in permanent_files:
            rel_path = str(fpath.relative_to(self.vault_path))
            content = self._read_file(fpath)
            link_names = extract_wikilinks(content)

            resolved_targets: list[str] = []
            for name in link_names:
                # 优先通过文件名映射解析
                target = all_md_files.get(name)
                if target and target != rel_path:
                    resolved_targets.append(target)

            out_index[rel_path] = resolved_targets

            # 构建反向索引
            for target in resolved_targets:
                if target not in in_index:
                    in_index[target] = []
                in_index[target].append(rel_path)

        return out_index, in_index

    # ------------------------------------------------------------------
    # 公开接口
    # ------------------------------------------------------------------

    def compute_density(self) -> DensityReport:
        """
        计算整个知识系统的链接密度。

        扫描 knowledge/permanent/ 下所有 .md 文件，
        统计每个文件的出链和入链，生成密度报告。

        Returns:
            DensityReport 实例，包含整体密度和各节点统计。
        """
        permanent_files = self._get_permanent_files()
        out_index, in_index = self._build_link_index(permanent_files)

        nodes: list[NodeStats] = []
        total_links = 0

        for fpath in permanent_files:
            rel_path = str(fpath.relative_to(self.vault_path))
            content = self._read_file(fpath)
            tags = self._extract_tags(content)

            out_count = len(out_index.get(rel_path, []))
            in_count = len(in_index.get(rel_path, []))

            node = NodeStats(
                file=rel_path,
                out_links=out_count,
                in_links=in_count,
                tags=tags,
            )
            nodes.append(node)
            total_links += out_count

        node_count = len(nodes)
        overall_density = total_links / max(1, node_count)

        # 找出薄弱节点（总链接数 < 2 视为薄弱）
        weak_nodes = [n for n in nodes if n.total_links < 2]

        return DensityReport(
            overall_density=overall_density,
            target_density=TARGET_DENSITY,
            node_count=node_count,
            total_links=total_links,
            nodes=nodes,
            weak_nodes=weak_nodes,
        )

    def check_synaptogenesis(self, file_path: str) -> SynapseCheck:
        """
        检查单个文件的突触生成情况。

        验证新概念卡是否链接到足够的已有概念（默认至少 2 个）。

        Args:
            file_path: 待检查文件的路径（绝对路径或相对于 vault_path）。

        Returns:
            SynapseCheck 实例，包含检查结果和建议。
        """
        # 解析为绝对路径
        fpath = Path(file_path)
        if not fpath.is_absolute():
            fpath = self.vault_path / fpath
        fpath = fpath.resolve()

        rel_path = str(fpath.relative_to(self.vault_path))
        content = self._read_file(fpath)
        link_names = extract_wikilinks(content)

        # 解析链接目标（缓存到 self 以供 suggest_connections 复用）
        linked_concepts: list[str] = []
        self._cached_all_md_files: dict[str, str] = {}
        for p in self.vault_path.rglob("*.md"):
            rel = str(p.relative_to(self.vault_path))
            self._cached_all_md_files[p.stem] = rel

        for name in link_names:
            target = self._cached_all_md_files.get(name)
            if target and target != rel_path:
                linked_concepts.append(name)

        out_links = len(linked_concepts)
        passed = out_links >= SYNAPSE_MIN_LINKS

        # 如果未通过，生成建议（复用已缓存的文件索引）
        suggestions: list[str] = []
        if not passed:
            suggestions = self.suggest_connections(file_path, top_n=SYNAPSE_MIN_LINKS)
            # 只返回概念名称
            suggestions = [s.get("concept", s.get("file", "")) for s in suggestions]
            # 清除缓存
            self._cached_all_md_files = {}
        else:
            # 清除缓存
            self._cached_all_md_files = {}

        return SynapseCheck(
            file=rel_path,
            out_links=out_links,
            required_min=SYNAPSE_MIN_LINKS,
            passed=passed,
            linked_concepts=linked_concepts,
            suggestions=suggestions,
        )

    def get_node_stats(self, file_path: str) -> NodeStats:
        """
        获取单个知识节点的链接统计。

        Args:
            file_path: 文件路径（绝对路径或相对于 vault_path）。

        Returns:
            NodeStats 实例，包含该节点的出链、入链和标签信息。
        """
        fpath = Path(file_path)
        if not fpath.is_absolute():
            fpath = self.vault_path / fpath
        fpath = fpath.resolve()

        rel_path = str(fpath.relative_to(self.vault_path))
        content = self._read_file(fpath)
        tags = self._extract_tags(content)

        # 构建完整的出链和入链索引
        permanent_files = self._get_permanent_files()
        out_index, in_index = self._build_link_index(permanent_files)

        out_count = len(out_index.get(rel_path, []))
        in_count = len(in_index.get(rel_path, []))

        return NodeStats(
            file=rel_path,
            out_links=out_count,
            in_links=in_count,
            tags=tags,
        )

    def find_weak_nodes(self, min_links: int = 2) -> list[NodeStats]:
        """
        找出链接数低于阈值的薄弱节点。

        薄弱节点是指总链接数（出链 + 入链）小于 min_links 的节点。

        Args:
            min_links: 最小链接数阈值，默认为 2。

        Returns:
            薄弱节点列表，按总链接数升序排列。
        """
        report = self.compute_density()
        weak = [n for n in report.nodes if n.total_links < min_links]
        weak.sort(key=lambda x: x.total_links)
        return weak

    def suggest_connections(
        self, file_path: str, top_n: int = 5
    ) -> list[dict]:
        """
        基于标签相似度建议可能的连接。

        使用 Jaccard 相似度比较目标文件与其他文件的标签重叠度，
        返回相似度最高的 top_n 个候选连接。

        Args:
            file_path: 目标文件路径（绝对路径或相对于 vault_path）。
            top_n:     返回建议的最大数量，默认为 5。

        Returns:
            建议连接列表，每项包含：
            - file:     候选文件路径
            - concept:  候选概念名称
            - score:    Jaccard 相似度分数
            - shared_tags: 共享标签列表
        """
        fpath = Path(file_path)
        if not fpath.is_absolute():
            fpath = self.vault_path / fpath
        fpath = fpath.resolve()

        rel_path = str(fpath.relative_to(self.vault_path))
        content = self._read_file(fpath)
        target_tags = set(self._extract_tags(content))

        if not target_tags:
            return []

        # 收集所有节点的标签
        # 优先复用 check_synaptogenesis 缓存的文件索引，避免重复全库扫描
        cached = getattr(self, '_cached_all_md_files', None)
        if cached:
            permanent_files = [
                self.vault_path / rel for rel in cached.values()
                if 'permanent' in rel
            ]
        else:
            permanent_files = self._get_permanent_files()
        candidates: list[dict] = []

        for pf in permanent_files:
            pf_rel = str(pf.relative_to(self.vault_path))
            if pf_rel == rel_path:
                continue

            pf_content = self._read_file(pf)
            pf_tags = set(self._extract_tags(pf_content))

            if not pf_tags:
                continue

            # 计算 Jaccard 相似度
            intersection = target_tags & pf_tags
            union = target_tags | pf_tags
            jaccard = len(intersection) / len(union) if union else 0.0

            if jaccard > 0:
                candidates.append({
                    "file": pf_rel,
                    "concept": pf.stem,
                    "score": round(jaccard, 4),
                    "shared_tags": sorted(intersection),
                })

        # 按相似度降序排列，取 top_n
        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates[:top_n]


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------


def main():
    """
    命令行入口函数。

    用法:
        python density.py --vault /path/to/vault [--format markdown|json]
        python density.py --vault /path/to/vault --check concept-xxx.md
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="知识系统链接密度监控工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
功能:
  计算知识系统的整体链接密度，检查薄弱节点，验证突触生成。

示例:
  python density.py /path/to/vault                        # 密度报告
  python density.py /path/to/vault --format json          # JSON 格式
  python density.py /path/to/vault --check concept-xxx.md # 突触检查
        """,
    )
    parser.add_argument("vault_path", help="知识库根目录路径")
    parser.add_argument(
        "--format", default="markdown",
        choices=["markdown", "json"],
        help="输出格式（默认: markdown）",
    )
    parser.add_argument(
        "--check", default="",
        help="检查指定文件的突触生成情况",
    )

    args = parser.parse_args()

    engine = DensityEngine(vault_path=args.vault_path)

    if args.check:
        result = engine.check_synaptogenesis(args.check)
        status = "✅ 通过" if result.passed else "❌ 未通过"
        print(f"{status} - {result.file}")
        print(f"  出链数: {result.out_links} (要求 ≥ {result.required_min})")
        if result.linked_concepts:
            print(f"  已链接: {', '.join(result.linked_concepts[:5])}")
        if result.suggestions:
            print(f"  建议链接: {', '.join(result.suggestions[:5])}")
        if not result.passed:
            import sys
            sys.exit(1)
    else:
        report = engine.compute_density()
        if args.format == "json":
            import json
            print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(report.to_markdown())


if __name__ == "__main__":
    main()
