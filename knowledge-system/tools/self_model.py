"""
self_model.py - 知识系统四层自我模型引擎

文件描述:
    本模块实现了知识系统的"四层自我模型"（Self Model），根据 Myco 设计哲学 §10，
    让知识系统"认识自己"。通过整合已有引擎（HungerEngine, LintEngine,
    DensityEngine, DigestionGate, ExcretionEngine）的检测结果，构建一个全面的
    自我认知报告，涵盖库存、缺口、退化和效能四个维度。

功能列表:
    1. A 层（库存扫描）: 统计知识库中各类型文件数量、标签分布、知识领域
    2. B 层（缺口扫描）: 复用 HungerEngine 检测饥饿信号、缺失概念、raw 积压
    3. C 层（退化扫描）: 复用 LintEngine 检测断链/孤岛，追踪 lint 趋势
    4. D 层（效能扫描）: 计算消化率、lint 通过率、链接密度、排泄率、增长率
    5. 综合健康评分: 基于四层数据计算 0-100 的健康评分
    6. 多格式输出: 支持 Markdown / JSON / 单层查看 / 仅评分
    7. 命令行入口: python self_model.py /path/to/vault [--format|--layer|--score]

依赖:
    - Python 3.10+
    - 标准库: os, re, json, sys, dataclasses, datetime, pathlib, collections
    - 同目录模块: hunger, lint, density, digestion_gate, excretion（可选）
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from _common import SKIP_DIRS, WIKILINK_PATTERN, parse_frontmatter, extract_wikilinks, scan_md_files, read_file


# ---------------------------------------------------------------------------
# 数据类定义
# ---------------------------------------------------------------------------


@dataclass
class LayerInventory:
    """
    A 层：知识库存

    描述知识库中当前拥有的知识资产概况，包括各类型文件数量、
    标签分布和知识领域划分。

    Attributes:
        concept_count: 概念卡数量（knowledge/permanent/concepts/ 下的 concept-*.md）
        topic_count: 主题页数量（knowledge/permanent/topics/ 下的 topic-*.md）
        summary_count: 摘要数量（knowledge/literature/ 下的 summary 文件）
        raw_count: 原始材料数量（raw/ 目录下的 .md 文件）
        output_count: 输出文件数量（outputs/ 目录下的文件）
        total_notes: 知识库中 .md 文件总数
        top_tags: 使用频率最高的前 10 个标签列表，每项为 {"tag": str, "count": int}
        knowledge_domains: 从 topic 文件名提取的知识领域名称列表
    """

    concept_count: int = 0
    topic_count: int = 0
    summary_count: int = 0
    raw_count: int = 0
    output_count: int = 0
    total_notes: int = 0
    top_tags: list[dict] = field(default_factory=list)
    knowledge_domains: list[str] = field(default_factory=list)


@dataclass
class LayerGap:
    """
    B 层：知识缺口

    描述知识库中缺失或待补充的知识内容，包括饥饿信号、
    未覆盖主题、缺失概念和未消化的原始材料。

    Attributes:
        hunger_signals: 来自 HungerEngine 的饥饿信号列表，每项为字典格式
        uncovered_topics: 索引中标记为待确认/TODO 的 topic 文件路径列表
        missing_concepts: 被其他文件引用但不存在概念卡的概念名称列表
        raw_backlog: raw/ 目录中未消化（lifecycle_status 非 digested）的文件数量
    """

    hunger_signals: list[dict] = field(default_factory=list)
    uncovered_topics: list[str] = field(default_factory=list)
    missing_concepts: list[str] = field(default_factory=list)
    raw_backlog: int = 0


@dataclass
class LayerDegradation:
    """
    C 层：知识退化

    描述知识库中正在变差的知识质量问题，包括陈旧知识、
    孤岛文件、断链和 lint 错误趋势。

    Attributes:
        stale_knowledge_count: 陈旧知识文件数量（超过 30 天未被引用）
        orphan_count: 孤岛文件数量（无反向链接的知识文件）
        broken_link_count: 断链数量（wikilink 目标不存在的链接）
        lint_error_trend: 历史 lint 错误趋势列表，每项为 {"date": str, "errors": int}
        coverage_gaps: 覆盖缺口列表，每项为包含文件路径和标记信息的字典
    """

    stale_knowledge_count: int = 0
    orphan_count: int = 0
    broken_link_count: int = 0
    lint_error_trend: list[dict] = field(default_factory=list)
    coverage_gaps: list[dict] = field(default_factory=list)


@dataclass
class LayerEfficacy:
    """
    D 层：知识管理效能

    描述知识管理流程的效率和效果指标，包括消化完成率、
    lint 通过率、链接密度、排泄率和知识增长率。

    Attributes:
        digestion_completion_rate: 消化完成率（已完成会话数 / 总会话数，0.0-1.0）
        avg_digestion_duration: 平均消化耗时（秒）
        lint_pass_rate: Lint 通过率（无错误的文件数 / 总检查文件数，0.0-1.0）
        density_score: 链接密度分数（来自 DensityEngine 的整体密度值）
        excretion_rate: 排泄率（已排泄文件数 / 总知识文件数，0.0-1.0）
        knowledge_growth_rate: 知识增长率（最近 30 天新增文件数 / 总文件数，0.0-1.0）
        narrative_success_rate: 操作成功率（0.0-1.0，不可用时为 -1.0）
    """

    digestion_completion_rate: float = 0.0
    avg_digestion_duration: float = 0.0
    lint_pass_rate: float = 0.0
    density_score: float = 0.0
    excretion_rate: float = 0.0
    knowledge_growth_rate: float = 0.0
    narrative_success_rate: float = -1.0  # -1.0 表示不可用（NarrativeEngine 未安装）


@dataclass
class SelfModelReport:
    """
    四层自我模型完整报告

    汇总知识系统的库存、缺口、退化和效能四个维度的完整数据，
    提供多种输出格式和综合健康评分。

    Attributes:
        timestamp: 报告生成时间戳（YYYY-MM-DD HH:MM:SS 格式）
        vault_path: 知识库根目录路径
        layer_a: A 层 - 知识库存数据
        layer_b: B 层 - 知识缺口数据
        layer_c: C 层 - 知识退化数据
        layer_d: D 层 - 知识管理效能数据
    """

    timestamp: str
    vault_path: str
    layer_a: LayerInventory = field(default_factory=LayerInventory)
    layer_b: LayerGap = field(default_factory=LayerGap)
    layer_c: LayerDegradation = field(default_factory=LayerDegradation)
    layer_d: LayerEfficacy = field(default_factory=LayerEfficacy)

    def to_dict(self) -> dict:
        """
        将完整报告转换为嵌套字典格式，便于 JSON 序列化。

        Returns:
            包含四层完整数据的嵌套字典。
        """
        return {
            "timestamp": self.timestamp,
            "vault_path": self.vault_path,
            "health_score": self.get_health_score(),
            "layer_a": {
                "name": "A 层：知识库存",
                "concept_count": self.layer_a.concept_count,
                "topic_count": self.layer_a.topic_count,
                "summary_count": self.layer_a.summary_count,
                "raw_count": self.layer_a.raw_count,
                "output_count": self.layer_a.output_count,
                "total_notes": self.layer_a.total_notes,
                "top_tags": self.layer_a.top_tags,
                "knowledge_domains": self.layer_a.knowledge_domains,
            },
            "layer_b": {
                "name": "B 层：知识缺口",
                "hunger_signal_count": len(self.layer_b.hunger_signals),
                "hunger_signals": self.layer_b.hunger_signals,
                "uncovered_topics": self.layer_b.uncovered_topics,
                "missing_concepts": self.layer_b.missing_concepts,
                "raw_backlog": self.layer_b.raw_backlog,
            },
            "layer_c": {
                "name": "C 层：知识退化",
                "stale_knowledge_count": self.layer_c.stale_knowledge_count,
                "orphan_count": self.layer_c.orphan_count,
                "broken_link_count": self.layer_c.broken_link_count,
                "lint_error_trend": self.layer_c.lint_error_trend,
                "coverage_gaps": self.layer_c.coverage_gaps,
            },
            "layer_d": {
                "name": "D 层：知识管理效能",
                "digestion_completion_rate": self.layer_d.digestion_completion_rate,
                "avg_digestion_duration": self.layer_d.avg_digestion_duration,
                "lint_pass_rate": self.layer_d.lint_pass_rate,
                "density_score": self.layer_d.density_score,
                "excretion_rate": self.layer_d.excretion_rate,
                "knowledge_growth_rate": self.layer_d.knowledge_growth_rate,
                "narrative_success_rate": self.layer_d.narrative_success_rate,
            },
        }

    def to_markdown(self) -> str:
        """
        生成结构化的 Markdown 格式报告。

        Returns:
            可读性良好的 Markdown 文本，包含四层数据的表格和健康评分。
        """
        lines: list[str] = []
        health = self.get_health_score()

        # 报告头部
        lines.append("# 知识系统四层自我模型报告")
        lines.append("")
        lines.append(f"> 扫描时间: {self.timestamp}")
        lines.append(f"> 知识库路径: `{self.vault_path}`")
        lines.append(f"> 综合健康评分: **{health:.1f}** / 100")
        lines.append("")

        # 健康评分等级
        if health >= 80:
            grade = "优秀"
        elif health >= 60:
            grade = "良好"
        elif health >= 40:
            grade = "一般"
        elif health >= 20:
            grade = "较差"
        else:
            grade = "危险"
        lines.append(f"> 健康等级: **{grade}**")
        lines.append("")

        # ---- A 层：知识库存 ----
        a = self.layer_a
        lines.append("---")
        lines.append("")
        lines.append("## A 层：知识库存（我有什么知识）")
        lines.append("")
        lines.append("| 指标 | 数量 |")
        lines.append("|------|------|")
        lines.append(f"| 概念卡 | {a.concept_count} |")
        lines.append(f"| 主题页 | {a.topic_count} |")
        lines.append(f"| 摘要 | {a.summary_count} |")
        lines.append(f"| 原始材料 | {a.raw_count} |")
        lines.append(f"| 输出文件 | {a.output_count} |")
        lines.append(f"| 总笔记数 | {a.total_notes} |")
        lines.append("")

        if a.top_tags:
            lines.append("### Top 标签")
            lines.append("")
            lines.append("| 标签 | 使用次数 |")
            lines.append("|------|----------|")
            for tag_info in a.top_tags:
                lines.append(f"| {tag_info['tag']} | {tag_info['count']} |")
            lines.append("")

        if a.knowledge_domains:
            lines.append(f"### 知识领域（{len(a.knowledge_domains)} 个）")
            lines.append("")
            lines.append(", ".join(f"`{d}`" for d in a.knowledge_domains))
            lines.append("")

        # ---- B 层：知识缺口 ----
        b = self.layer_b
        lines.append("---")
        lines.append("")
        lines.append("## B 层：知识缺口（我缺什么知识）")
        lines.append("")
        lines.append("| 指标 | 数量 |")
        lines.append("|------|------|")
        lines.append(f"| 饥饿信号 | {len(b.hunger_signals)} |")
        lines.append(f"| 未覆盖主题 | {len(b.uncovered_topics)} |")
        lines.append(f"| 缺失概念 | {len(b.missing_concepts)} |")
        lines.append(f"| Raw 积压 | {b.raw_backlog} |")
        lines.append("")

        if b.hunger_signals:
            lines.append("### 饥饿信号详情")
            lines.append("")
            for signal in b.hunger_signals[:10]:
                lines.append(f"- **{signal.get('signal', '未知')}** "
                             f"({signal.get('severity', '?')}): "
                             f"{signal.get('count', 0)} 个问题")
            if len(b.hunger_signals) > 10:
                lines.append(f"- ... 还有 {len(b.hunger_signals) - 10} 个信号")
            lines.append("")

        if b.missing_concepts:
            lines.append("### 缺失概念（被引用但不存在）")
            lines.append("")
            for concept in b.missing_concepts[:10]:
                lines.append(f"- `{concept}`")
            if len(b.missing_concepts) > 10:
                lines.append(f"- ... 还有 {len(b.missing_concepts) - 10} 个")
            lines.append("")

        # ---- C 层：知识退化 ----
        c = self.layer_c
        lines.append("---")
        lines.append("")
        lines.append("## C 层：知识退化（我的知识哪些在变差）")
        lines.append("")
        lines.append("| 指标 | 数量 |")
        lines.append("|------|------|")
        lines.append(f"| 陈旧知识 | {c.stale_knowledge_count} |")
        lines.append(f"| 孤岛文件 | {c.orphan_count} |")
        lines.append(f"| 断链 | {c.broken_link_count} |")
        lines.append(f"| 覆盖缺口 | {len(c.coverage_gaps)} |")
        lines.append("")

        if c.lint_error_trend:
            lines.append("### Lint 错误趋势")
            lines.append("")
            lines.append("| 日期 | 错误数 |")
            lines.append("|------|--------|")
            for entry in c.lint_error_trend:
                lines.append(f"| {entry['date']} | {entry['errors']} |")
            lines.append("")

        # ---- D 层：知识管理效能 ----
        d = self.layer_d
        lines.append("---")
        lines.append("")
        lines.append("## D 层：知识管理效能（我的知识管理有多有效）")
        lines.append("")
        lines.append("| 指标 | 值 |")
        lines.append("|------|------|")
        lines.append(f"| 消化完成率 | {d.digestion_completion_rate:.1%} |")
        lines.append(f"| 平均消化耗时 | {d.avg_digestion_duration:.1f} 秒 |")
        lines.append(f"| Lint 通过率 | {d.lint_pass_rate:.1%} |")
        lines.append(f"| 链接密度 | {d.density_score:.2f} |")
        lines.append(f"| 排泄率 | {d.excretion_rate:.1%} |")
        lines.append(f"| 知识增长率（30天） | {d.knowledge_growth_rate:.1%} |")
        narrative_str = (
            f"{d.narrative_success_rate:.1%}"
            if d.narrative_success_rate >= 0
            else "N/A"
        )
        lines.append(f"| 操作成功率 | {narrative_str} |")
        lines.append("")

        return "\n".join(lines)

    def get_health_score(self) -> float:
        """
        计算综合健康评分（0-100）。

        评分维度及权重：
        - A 层（库存健康，0-20 分）:
          - 标签覆盖率：有标签的文件占比（0-10 分）
          - 领域均衡度：知识领域数量是否合理（0-10 分）
        - B 层（缺口程度，0-20 分，反向评分）:
          - 缺口越少分越高
          - 饥饿信号少（0-8 分）
          - 缺失概念少（0-6 分）
          - Raw 积压少（0-6 分）
        - C 层（退化程度，0-30 分，反向评分）:
          - 退化越少分越高
          - 陈旧知识少（0-10 分）
          - 孤岛文件少（0-10 分）
          - 断链少（0-10 分）
        - D 层（效能水平，0-30 分）:
          - 消化完成率（0-7 分）
          - Lint 通过率（0-7 分）
          - 链接密度（0-6 分）
          - 知识增长率（0-7 分）
          - 操作成功率（0-3 分）

        Returns:
            综合健康评分，范围 0.0 - 100.0。
        """
        score = 0.0

        # ---- A 层评分（0-20 分）----
        a_score = 0.0

        # 标签覆盖率：top_tags 非空即表示有标签体系
        if self.layer_a.top_tags:
            a_score += 10.0

        # 领域均衡度：有 3 个以上领域得满分
        domain_count = len(self.layer_a.knowledge_domains)
        if domain_count >= 3:
            a_score += 10.0
        elif domain_count >= 1:
            a_score += 5.0

        score += a_score

        # ---- B 层评分（0-20 分，反向）----
        b_score = 20.0

        # 饥饿信号扣分（每条 high/medium 信号扣 2 分，最多扣 8 分）
        hunger_count = sum(
            1 for s in self.layer_b.hunger_signals
            if s.get("severity") in ("high", "medium")
        )
        b_score -= min(hunger_count * 2, 8)

        # 缺失概念扣分（每个扣 1 分，最多扣 6 分）
        b_score -= min(len(self.layer_b.missing_concepts), 6)

        # Raw 积压扣分（积压超过 5 个开始扣分，最多扣 6 分）
        backlog = self.layer_b.raw_backlog
        if backlog > 5:
            b_score -= min((backlog - 5) * 0.5, 6)

        score += max(b_score, 0.0)

        # ---- C 层评分（0-30 分，反向）----
        c_score = 30.0

        # 陈旧知识扣分（每个扣 1 分，最多扣 10 分）
        c_score -= min(self.layer_c.stale_knowledge_count, 10)

        # 孤岛文件扣分（每个扣 1 分，最多扣 10 分）
        c_score -= min(self.layer_c.orphan_count, 10)

        # 断链扣分（每个扣 1 分，最多扣 10 分）
        c_score -= min(self.layer_c.broken_link_count, 10)

        score += max(c_score, 0.0)

        # ---- D 层评分（0-30 分）----
        d_score = 0.0

        # 消化完成率（0-7 分）
        d_score += self.layer_d.digestion_completion_rate * 7

        # Lint 通过率（0-7 分）
        d_score += self.layer_d.lint_pass_rate * 7

        # 链接密度（目标 3.0，达到目标得满分 6 分）
        density_ratio = min(self.layer_d.density_score / 3.0, 1.0)
        d_score += density_ratio * 6

        # 知识增长率（有增长即得分，0-7 分）
        growth = min(self.layer_d.knowledge_growth_rate * 10, 1.0)
        d_score += growth * 7

        # 操作成功率评分（3 分，从 D 层满分 30 中分配）
        if self.layer_d.narrative_success_rate >= 0:
            narrative_score = self.layer_d.narrative_success_rate * 3.0
        else:
            narrative_score = 1.5  # 数据不可用，使用中间值
        d_score += narrative_score

        score += d_score

        return round(min(max(score, 0.0), 100.0), 1)


# ---------------------------------------------------------------------------
# SelfModelEngine 主类
# ---------------------------------------------------------------------------


class SelfModelEngine:
    """
    知识系统四层自我模型引擎。

    负责构建知识系统的完整自我认知，整合已有引擎的检测结果，
    生成涵盖库存、缺口、退化和效能四个维度的综合报告。

    复用策略：
        - HungerEngine: 提供 B 层饥饿信号和 C 层陈旧知识/覆盖缺口数据
        - LintEngine: 提供 C 层断链和孤岛数据
        - DensityEngine: 提供 D 层链接密度数据
        - DigestionGate: 提供 D 层消化会话统计数据
        - ExcretionEngine: 提供 D 层排泄率数据

    Attributes:
        vault_path: 知识库根目录的绝对路径（Path 对象）
    """

    def __init__(self, vault_path: str):
        """
        初始化自我模型引擎。

        Args:
            vault_path: 知识库根目录路径（绝对路径或相对路径均可）。
        """
        self.vault_path = Path(vault_path).resolve()

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------

    def build_model(self) -> SelfModelReport:
        """
        构建完整的四层自我模型。

        依次执行 A/B/C/D 四层的扫描，汇总为完整的 SelfModelReport。

        Returns:
            SelfModelReport 对象，包含四层的完整数据。
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        layer_a = self.scan_inventory()
        layer_b = self.scan_gaps()
        layer_c = self.scan_degradation()
        layer_d = self.scan_efficacy()

        return SelfModelReport(
            timestamp=timestamp,
            vault_path=str(self.vault_path),
            layer_a=layer_a,
            layer_b=layer_b,
            layer_c=layer_c,
            layer_d=layer_d,
        )

    # ------------------------------------------------------------------
    # A 层：知识库存扫描
    # ------------------------------------------------------------------

    def scan_inventory(self) -> LayerInventory:
        """
        A 层：扫描知识库存。

        统计各目录下的 .md 文件数量，从 frontmatter 提取标签并统计 top 10，
        从 topic 文件名提取知识领域。

        Returns:
            LayerInventory 对象，包含库存统计数据。
        """
        inventory = LayerInventory()

        # 定义各类型文件的目录和命名模式
        concepts_dir = self.vault_path / "knowledge" / "permanent" / "concepts"
        topics_dir = self.vault_path / "knowledge" / "permanent" / "topics"
        literature_dir = self.vault_path / "knowledge" / "literature"
        raw_dir = self.vault_path / "raw"
        outputs_dir = self.vault_path / "outputs"

        # 统计概念卡
        if concepts_dir.exists():
            inventory.concept_count = len([
                f for f in concepts_dir.rglob("*.md")
                if f.name.startswith("concept-")
            ])

        # 统计主题页
        if topics_dir.exists():
            topic_files = [
                f for f in topics_dir.rglob("*.md")
                if f.name.startswith("topic-")
            ]
            inventory.topic_count = len(topic_files)

            # 从 topic 文件名提取知识领域
            # 格式: topic-<领域名>-*.md，取第二段作为领域名
            domains: set[str] = set()
            for tf in topic_files:
                parts = tf.stem.replace("topic-", "", 1).split("-")
                if parts:
                    domains.add(parts[0])
            inventory.knowledge_domains = sorted(domains)

        # 统计摘要
        if literature_dir.exists():
            inventory.summary_count = len([
                f for f in literature_dir.rglob("*.md")
                if "summary" in f.name.lower()
            ])

        # 统计原始材料
        if raw_dir.exists():
            inventory.raw_count = len([
                f for f in raw_dir.rglob("*.md")
                if not any(skip in f.parts for skip in SKIP_DIRS)
            ])

        # 统计输出文件
        if outputs_dir.exists():
            inventory.output_count = len(list(outputs_dir.rglob("*")))

        # 统计总笔记数（排除系统目录）
        inventory.total_notes = len(self._scan_md_files(self.vault_path))

        # 提取标签并统计 top 10
        tag_counter: Counter = Counter()
        knowledge_dir = self.vault_path / "knowledge"
        if knowledge_dir.exists():
            for md_file in self._scan_md_files(knowledge_dir):
                content = self._read_file(md_file)
                if not content:
                    continue
                tags = self._extract_tags(content)
                for tag in tags:
                    tag_counter[tag] += 1

        # 取 top 10 标签
        top_tags = tag_counter.most_common(10)
        inventory.top_tags = [
            {"tag": tag, "count": count}
            for tag, count in top_tags
        ]

        return inventory

    # ------------------------------------------------------------------
    # B 层：知识缺口扫描
    # ------------------------------------------------------------------

    def scan_gaps(self) -> LayerGap:
        """
        B 层：扫描知识缺口。

        复用 HungerEngine 的检测结果，检查被引用但不存在概念卡的概念，
        统计 raw/ 目录中未消化的文件数量。

        Returns:
            LayerGap 对象，包含缺口数据。
        """
        gap = LayerGap()

        # 尝试复用 HungerEngine
        try:
            from hunger import HungerEngine
            hunger_engine = HungerEngine(str(self.vault_path))
            hunger_report = hunger_engine.scan_all()

            # 提取饥饿信号
            for signal in hunger_report.signals:
                if signal.count > 0:
                    gap.hunger_signals.append({
                        "signal": signal.name,
                        "description": signal.description,
                        "severity": signal.severity,
                        "count": signal.count,
                        "items": [
                            {
                                "file": item.file,
                                "severity": item.severity,
                                "message": item.message,
                                **item.extra,
                            }
                            for item in signal.items
                        ],
                    })

            # 提取覆盖缺口中的未覆盖主题
            for signal in hunger_report.signals:
                if signal.name == "coverage_gap":
                    for item in signal.items:
                        gap.uncovered_topics.append(item.file)

        except ImportError:
            # HungerEngine 不可用时，手动检测覆盖缺口
            gap.uncovered_topics = self._detect_coverage_gaps_manual()

        # 检查被引用但不存在概念卡的概念
        gap.missing_concepts = self._detect_missing_concepts()

        # 统计 raw 积压（未消化的 raw 文件）
        gap.raw_backlog = self._count_raw_backlog()

        return gap

    # ------------------------------------------------------------------
    # C 层：知识退化扫描
    # ------------------------------------------------------------------

    def scan_degradation(self) -> LayerDegradation:
        """
        C 层：扫描知识退化。

        复用 HungerEngine 和 LintEngine 的检查结果，读取历史 lint 报告
        计算错误趋势。

        Returns:
            LayerDegradation 对象，包含退化数据。
        """
        degradation = LayerDegradation()

        # 尝试复用 HungerEngine 获取陈旧知识数
        try:
            from hunger import HungerEngine
            hunger_engine = HungerEngine(str(self.vault_path))
            hunger_report = hunger_engine.scan_all()

            for signal in hunger_report.signals:
                if signal.name == "stale_knowledge":
                    degradation.stale_knowledge_count = signal.count
                elif signal.name == "coverage_gap":
                    degradation.coverage_gaps = [
                        {
                            "file": item.file,
                            "markers": item.extra.get("markers", []),
                            "lines": item.extra.get("lines", []),
                        }
                        for item in signal.items
                    ]
        except ImportError:
            # HungerEngine 不可用时，设置特殊标记值表示数据不可用
            degradation.stale_knowledge_count = -1  # 数据不可用
            degradation.coverage_gaps = []  # 标记为空而非默认值

        # 尝试复用 LintEngine 获取断链和孤岛数据
        try:
            from lint import LintEngine
            lint_engine = LintEngine(str(self.vault_path))
            lint_report = lint_engine.run_all()

            for dim in lint_report.dimensions:
                if dim.name == "L-Link":
                    degradation.broken_link_count = dim.error_count
                elif dim.name == "L-Orphan":
                    degradation.orphan_count = len(dim.items)
        except ImportError:
            # LintEngine 不可用时，设置特殊标记值表示数据不可用
            degradation.broken_link_count = -1  # 数据不可用
            degradation.orphan_count = -1  # 数据不可用

        # 读取历史 lint 报告计算趋势
        degradation.lint_error_trend = self._load_lint_trend()

        return degradation

    # ------------------------------------------------------------------
    # D 层：知识管理效能扫描
    # ------------------------------------------------------------------

    def scan_efficacy(self) -> LayerEfficacy:
        """
        D 层：扫描知识管理效能。

        从 DigestionGate 读取消化会话统计，从 DensityEngine 读取链接密度，
        计算消化完成率、排泄率和知识增长率。

        Returns:
            LayerEfficacy 对象，包含效能指标数据。
        """
        efficacy = LayerEfficacy()

        # ---- 消化完成率和平均耗时 ----
        try:
            from digestion_gate import DigestionGate
            gate = DigestionGate(str(self.vault_path))

            total_sessions = len(gate.sessions)
            completed_sessions = [
                s for s in gate.sessions.values()
                if s.status == "completed"
            ]

            if total_sessions > 0:
                efficacy.digestion_completion_rate = (
                    len(completed_sessions) / total_sessions
                )

            # 计算平均消化耗时
            durations: list[float] = []
            for session in completed_sessions:
                if session.started_at and session.updated_at:
                    try:
                        start = datetime.fromisoformat(session.started_at)
                        end = datetime.fromisoformat(session.updated_at)
                        durations.append((end - start).total_seconds())
                    except (ValueError, TypeError):
                        continue

            if durations:
                efficacy.avg_digestion_duration = sum(durations) / len(durations)

        except (ImportError, FileNotFoundError):
            pass

        # ---- Lint 通过率 ----
        try:
            from lint import LintEngine
            lint_engine = LintEngine(str(self.vault_path))
            lint_report = lint_engine.run_all()

            total_checked = sum(len(dim.items) for dim in lint_report.dimensions)
            if total_checked > 0:
                efficacy.lint_pass_rate = 1.0 - (
                    lint_report.total_errors / max(total_checked, 1)
                )
            else:
                # 没有发现任何问题，视为全部通过
                efficacy.lint_pass_rate = 1.0
        except (ImportError, FileNotFoundError):
            pass

        # ---- 链接密度 ----
        try:
            from density import DensityEngine
            density_engine = DensityEngine(str(self.vault_path))
            density_report = density_engine.compute_density()
            efficacy.density_score = density_report.overall_density
        except (ImportError, FileNotFoundError):
            pass

        # ---- 排泄率 ----
        try:
            from excretion import ExcretionEngine
            excretion_engine = ExcretionEngine(str(self.vault_path))
            excreted_files = excretion_engine.list_excreted()
            excreted_count = len(excreted_files)

            # 总知识文件数
            knowledge_dir = self.vault_path / "knowledge"
            total_knowledge = (
                len(self._scan_md_files(knowledge_dir))
                if knowledge_dir.exists()
                else 0
            )

            if total_knowledge > 0:
                efficacy.excretion_rate = excreted_count / total_knowledge
        except (ImportError, FileNotFoundError):
            pass

        # ---- 知识增长率（最近 30 天新增文件 / 总文件数）----
        thirty_days_ago = datetime.now() - timedelta(days=30)
        cutoff_timestamp = thirty_days_ago.timestamp()

        new_files = 0
        total_files = 0

        for md_file in self._scan_md_files(self.vault_path):
            total_files += 1
            try:
                mtime = md_file.stat().st_mtime
                if mtime >= cutoff_timestamp:
                    new_files += 1
            except OSError:
                continue

        if total_files > 0:
            efficacy.knowledge_growth_rate = new_files / total_files

        # ---- 操作成功率（NarrativeEngine 可选）----
        try:
            from narrative import NarrativeEngine
            # 如果 narrative 模块可用，查询所有操作类型的综合成功率
            narrative_engine = NarrativeEngine(str(self.vault_path))
            total_ops = 0
            total_success = 0
            # 查询常见操作类型的统计
            for op_type in ("ingest", "digest", "output", "inspect", "lint", "excrete"):
                stats = narrative_engine.get_operation_stats(op_type)
                total_ops += stats["total"]
                total_success += stats["success"]
            if total_ops > 0:
                efficacy.narrative_success_rate = total_success / total_ops
            else:
                efficacy.narrative_success_rate = -1.0  # 无数据，标记为不可用
        except (ImportError, FileNotFoundError):
            efficacy.narrative_success_rate = -1.0  # 标记为不可用

        return efficacy

    # ------------------------------------------------------------------
    # 健康评分
    # ------------------------------------------------------------------

    def get_health_score(self, report: SelfModelReport) -> float:
        """
        计算综合健康评分（0-100）。

        委托给 SelfModelReport.get_health_score() 方法。

        Args:
            report: 四层自我模型完整报告。

        Returns:
            综合健康评分，范围 0.0 - 100.0。
        """
        return report.get_health_score()

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    def _scan_md_files(self, directory: Path) -> list[Path]:
        """
        递归扫描目录下所有 .md 文件，跳过非知识目录。

        委托给 _common.scan_md_files 实现。

        Args:
            directory: 要扫描的目录路径。

        Returns:
            .md 文件的 Path 列表。
        """
        return scan_md_files(directory)

    def _read_file(self, file_path: Path) -> str:
        """
        安全读取文件内容。

        委托给 _common.read_file 实现。

        Args:
            file_path: 文件 Path 对象。

        Returns:
            文件内容字符串，读取失败时返回空字符串。
        """
        return read_file(file_path)

    def _extract_tags(self, content: str) -> list[str]:
        """
        从文件 frontmatter 中提取标签列表。

        支持两种格式：
        - tags: [tag1, tag2]
        - tags:
          - tag1
          - tag2

        Args:
            content: Markdown 文件的完整内容。

        Returns:
            标签名称列表（去重后）。
        """
        tags: list[str] = []

        # 尝试从 frontmatter 提取 tags 字段
        fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
        if not fm_match:
            return tags

        fm_text = fm_match.group(1)

        # 格式 1: tags: [tag1, tag2, tag3]
        inline_match = re.search(r"^tags:\s*\[(.*?)\]", fm_text, re.MULTILINE)
        if inline_match:
            inner = inline_match.group(1)
            tags = [
                t.strip().strip("'\"")
                for t in inner.split(",")
                if t.strip()
            ]
            return tags

        # 格式 2: tags:\n  - tag1\n  - tag2
        list_match = re.search(
            r"^tags:\s*\n((?:\s+-\s+.+\n?)+)",
            fm_text,
            re.MULTILINE,
        )
        if list_match:
            block = list_match.group(1)
            for item_match in re.finditer(r"-\s+(.+)", block):
                tag = item_match.group(1).strip().strip("'\"")
                if tag:
                    tags.append(tag)

        return tags

    def _detect_missing_concepts(self) -> list[str]:
        """
        检测被引用但不存在概念卡的概念。

        扫描知识库中所有 wikilink，检查目标是否在
        knowledge/permanent/concepts/ 下存在对应的 concept-*.md 文件。

        Returns:
            缺失概念名称列表（去重后排序）。
        """
        concepts_dir = self.vault_path / "knowledge" / "permanent" / "concepts"
        if not concepts_dir.exists():
            return []

        # 构建已有概念卡的名称集合（不含 concept- 前缀和 .md 后缀）
        existing_concepts: set[str] = set()
        for f in concepts_dir.rglob("concept-*.md"):
            # concept-xxx.md -> xxx
            name = f.stem.replace("concept-", "", 1)
            existing_concepts.add(name)
            # 也保留完整文件名（不含扩展名）
            existing_concepts.add(f.stem)

        # 扫描所有 wikilink
        all_links: set[str] = set()

        for md_file in self._scan_md_files(self.vault_path):
            content = self._read_file(md_file)
            if not content:
                continue
            for match in WIKILINK_PATTERN.finditer(content):
                link_target = match.group(1).strip()
                if link_target.endswith(".md"):
                    link_target = link_target[:-3]
                all_links.add(link_target)

        # 找出被引用但不存在概念卡的链接
        missing: list[str] = []
        for link in sorted(all_links):
            # 跳过索引文件、MOC 文件等非概念文件
            if link in ("index", "moc") or link.startswith("moc-"):
                continue
            if link.startswith("topic-"):
                continue
            # 检查是否在概念卡目录中存在
            if link not in existing_concepts:
                # 进一步检查：该链接是否指向知识库中任何存在的文件
                found = False
                for ext in [".md", ".canvas"]:
                    if (self.vault_path / f"{link}{ext}").exists():
                        found = True
                        break
                if not found:
                    # 在 knowledge/ 子目录中递归搜索
                    knowledge_dir = self.vault_path / "knowledge"
                    if knowledge_dir.exists():
                        for p in knowledge_dir.rglob(f"{link}.md"):
                            if any(skip in p.parts for skip in SKIP_DIRS):
                                continue
                            found = True
                            break
                if not found:
                    missing.append(link)

        return missing

    def _count_raw_backlog(self) -> int:
        """
        统计 raw/ 目录中未消化的文件数量。

        未消化定义为：lifecycle_status 不等于 "digested" 的文件，
        或者没有 lifecycle_status 字段的文件。

        Returns:
            未消化的 raw 文件数量。
        """
        raw_dir = self.vault_path / "raw"
        if not raw_dir.exists():
            return 0

        backlog = 0
        for md_file in raw_dir.rglob("*.md"):
            if any(skip in md_file.parts for skip in SKIP_DIRS):
                continue

            content = self._read_file(md_file)
            if not content:
                backlog += 1
                continue

            fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
            if not fm_match:
                backlog += 1
                continue

            fm_text = fm_match.group(1)
            # 检查 lifecycle_status 是否为 digested
            status_match = re.search(
                r"lifecycle_status:\s*(\S+)",
                fm_text,
            )
            if not status_match or status_match.group(1).strip("'\"") != "digested":
                backlog += 1

        return backlog

    def _detect_coverage_gaps_manual(self) -> list[str]:
        """
        手动检测覆盖缺口（当 HungerEngine 不可用时使用）。

        扫描 knowledge/permanent/topics/ 下的 topic-*.md 文件，
        搜索包含待确认/TODO 等标记的文件。

        Returns:
            包含覆盖缺口的文件路径列表。
        """
        topics_dir = self.vault_path / "knowledge" / "permanent" / "topics"
        if not topics_dir.exists():
            return []

        markers = ["[待确认]", "[知识缺口]", "TODO", "TBD", "待补充"]
        gaps: list[str] = []

        for topic_file in topics_dir.rglob("topic-*.md"):
            content = self._read_file(topic_file)
            if not content:
                continue

            for marker in markers:
                if marker in content:
                    rel_path = str(topic_file.relative_to(self.vault_path))
                    if rel_path not in gaps:
                        gaps.append(rel_path)
                    break

        return gaps

    def _load_lint_trend(self) -> list[dict]:
        """
        读取历史 lint 报告，计算错误趋势。

        在 inspection/ 目录下查找 lint 报告文件，提取日期和错误数。
        如果没有历史报告，返回空列表。

        Returns:
            lint 错误趋势列表，每项为 {"date": str, "errors": int}。
            按日期升序排列，最多返回最近 30 天的数据。
        """
        inspection_dir = self.vault_path / "inspection"
        if not inspection_dir.exists():
            return []

        trend: list[dict] = []

        # 查找 lint 相关报告文件
        for report_file in inspection_dir.rglob("lint-report-*.md"):
            content = self._read_file(report_file)
            if not content:
                continue

            # 从文件名提取日期
            # 格式: lint-report-YYYY-MM-DD.md
            date_match = re.search(
                r"lint-report-(\d{4}-\d{2}-\d{2})", report_file.name
            )
            if not date_match:
                continue

            date_str = date_match.group(1)

            # 从报告中提取错误数
            # 尝试匹配 "错误数: N" 或 "错误: N" 格式
            error_match = re.search(r"错误[数：:]\s*(\d+)", content)
            if error_match:
                error_count = int(error_match.group(1))
                trend.append({"date": date_str, "errors": error_count})

        # 按日期升序排列
        trend.sort(key=lambda x: x["date"])

        # 只保留最近 30 天的数据
        thirty_days_ago = datetime.now() - timedelta(days=30)
        cutoff_str = thirty_days_ago.strftime("%Y-%m-%d")
        trend = [t for t in trend if t["date"] >= cutoff_str]

        return trend


# ---------------------------------------------------------------------------
# 便捷入口
# ---------------------------------------------------------------------------


def build_self_model(vault_path: str) -> SelfModelReport:
    """
    便捷函数：快速构建知识库的四层自我模型。

    Args:
        vault_path: 知识库根目录路径。

    Returns:
        SelfModelReport 完整报告。
    """
    engine = SelfModelEngine(vault_path)
    return engine.build_model()


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------


def main():
    """
    命令行入口函数。

    用法:
        python self_model.py /path/to/vault                    # 完整 Markdown 报告
        python self_model.py /path/to/vault --format json      # JSON 格式
        python self_model.py /path/to/vault --layer A          # 只看 A 层
        python self_model.py /path/to/vault --layer B          # 只看 B 层
        python self_model.py /path/to/vault --layer C          # 只看 C 层
        python self_model.py /path/to/vault --layer D          # 只看 D 层
        python self_model.py /path/to/vault --score            # 只看健康评分
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="知识系统四层自我模型扫描工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
四层模型:
  A - 知识库存（我有什么知识）
  B - 知识缺口（我缺什么知识）
  C - 知识退化（我的知识哪些在变差）
  D - 知识管理效能（我的知识管理有多有效）

输出格式:
  markdown   Markdown 格式报告（默认）
  json       JSON 格式

示例:
  python self_model.py /path/to/vault
  python self_model.py /path/to/vault --format json
  python self_model.py /path/to/vault --layer A
  python self_model.py /path/to/vault --score
        """,
    )
    parser.add_argument("vault_path", help="知识库根目录路径")
    parser.add_argument(
        "--format", default="markdown",
        choices=["markdown", "json"],
        help="输出格式（默认: markdown）",
    )
    parser.add_argument(
        "--layer", default="",
        choices=["A", "B", "C", "D"],
        help="只查看指定层级的数据",
    )
    parser.add_argument(
        "--score",
        action="store_true",
        help="只显示综合健康评分",
    )

    args = parser.parse_args()

    # 构建完整模型
    engine = SelfModelEngine(vault_path=args.vault_path)
    report = engine.build_model()

    # 只显示健康评分
    if args.score:
        score = report.get_health_score()
        print(f"{score:.1f}")
        return

    # 只显示指定层级
    if args.layer:
        layer_map = {
            "A": report.layer_a,
            "B": report.layer_b,
            "C": report.layer_c,
            "D": report.layer_d,
        }
        layer_data = layer_map[args.layer]

        if args.format == "json":
            # 将 dataclass 转为字典输出
            if hasattr(layer_data, "__dataclass_fields__"):
                result = {}
                for f_name in layer_data.__dataclass_fields__:
                    result[f_name] = getattr(layer_data, f_name)
                print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
            else:
                print(json.dumps(layer_data, ensure_ascii=False, indent=2, default=str))
        else:
            # Markdown 格式输出单层
            layer_names = {
                "A": "A 层：知识库存（我有什么知识）",
                "B": "B 层：知识缺口（我缺什么知识）",
                "C": "C 层：知识退化（我的知识哪些在变差）",
                "D": "D 层：知识管理效能（我的知识管理有多有效）",
            }
            print(f"# {layer_names[args.layer]}")
            print(f"\n> 扫描时间: {report.timestamp}")
            print(f"> 知识库路径: `{report.vault_path}`\n")

            if hasattr(layer_data, "__dataclass_fields__"):
                print("| 指标 | 值 |")
                print("|------|------|")
                for f_name in layer_data.__dataclass_fields__:
                    value = getattr(layer_data, f_name)
                    if isinstance(value, (list, dict)):
                        value_str = json.dumps(value, ensure_ascii=False, default=str)
                        # 截断过长的值
                        if len(value_str) > 100:
                            value_str = value_str[:100] + "..."
                        print(f"| {f_name} | `{value_str}` |")
                    else:
                        print(f"| {f_name} | {value} |")
        return

    # 完整报告
    if args.format == "json":
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(report.to_markdown())


if __name__ == "__main__":
    main()
