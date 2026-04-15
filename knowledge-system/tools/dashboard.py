"""
知识系统健康度仪表盘模块 (Knowledge System Health Dashboard)。

文件描述：
    本模块实现了知识系统的综合健康度仪表盘，聚合所有工具模块的数据，
    生成包含知识库存、链接密度、质量检查、饥饿信号、消化管道、排泄状态、
    知识增长和综合评分的完整健康报告。支持 Markdown、JSON 输出格式，
    以及历史趋势对比功能。

功能列表：
    1. generate()              - 生成完整的仪表盘报告，聚合所有数据源
    2. _count_files()          - 统计目录下的 .md 文件数量
    3. _count_recent_files()   - 统计最近 N 天内修改的文件数量
    4. _load_previous_report() - 加载上次的仪表盘报告（用于趋势对比）
    5. _save_report()          - 保存报告到历史记录
    6. get_trend()             - 获取指定天数内的健康趋势数据
    7. main()                  - 命令行入口，支持多种输出格式和选项

依赖说明：
    - 复用现有引擎：DensityEngine, LintEngine, HungerEngine,
      DigestionGate, ExcretionEngine
    - 如果某个引擎不可用，对应指标标记为 N/A
    - 历史报告保存在 .myco_state/dashboard-history.json
    - --save 时将 Markdown 报告保存到 inspection/dashboard-YYYY-MM-DD.md
"""

from __future__ import annotations

import json
import logging
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from _common import SKIP_DIRS, scan_md_files

# 模块级日志
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 常量定义
# ---------------------------------------------------------------------------

# 状态目录名称
STATE_DIR = ".myco_state"

# 历史报告文件名
HISTORY_FILE = "dashboard-history.json"

# 各类型知识文件的目录（相对于 vault_path）
CONCEPTS_DIR = "knowledge/permanent/concepts"
TOPICS_DIR = "knowledge/permanent/topics"
LITERATURE_DIR = "knowledge/literature"
RAW_DIR = "raw"
OUTPUTS_DIR = "outputs"

# 饥饿信号严重级别图标映射
SEVERITY_ICONS = {
    "high": "🔴",
    "medium": "🟡",
    "low": "🟢",
}


# ---------------------------------------------------------------------------
# 数据类定义
# ---------------------------------------------------------------------------


@dataclass
class DashboardMetrics:
    """
    仪表盘指标集合。

    汇总知识系统各方面的健康指标，包括知识总量、链接密度、
    Lint 结果、饥饿信号、消化管道状态、排泄状态、知识增长和综合评分。

    Attributes:
        total_concepts:     概念卡数量
        total_topics:       主题页数量
        total_summaries:    摘要数量（literature 目录下的 summary 文件）
        total_raw:          原始材料数量
        total_outputs:      输出文件数量
        total_notes:        知识总量（所有 .md 文件总数）
        link_density:       整体链接密度
        target_density:     目标链接密度（默认 3.0）
        density_meets_target: 链接密度是否达标
        weak_node_count:    薄弱节点数量
        lint_errors:        Lint 错误数量
        lint_warnings:      Lint 警告数量
        lint_info:          Lint 信息数量
        lint_pass_rate:     Lint 通过率（0.0 ~ 1.0）
        stale_count:        陈旧知识数量
        orphan_count:       孤岛笔记数量
        compression_count:  压缩机会数量
        coverage_gap_count: 覆盖缺口数量
        total_hunger_items: 饥饿信号总数
        active_sessions:    活跃消化会话数量
        completed_sessions: 已完成消化会话数量
        digestion_rate:     消化完成率（0.0 ~ 1.0）
        excreted_count:     已排泄文件数量
        excretion_rate:     排泄率（已排泄 / 总文件数）
        new_notes_7d:       最近 7 天新增文件数量
        new_notes_30d:      最近 30 天新增文件数量
        growth_rate:        增长率（0.0 ~ 1.0）
        health_score:       综合健康评分（0.0 ~ 100.0）
    """

    # 知识总量
    total_concepts: int = 0
    total_topics: int = 0
    total_summaries: int = 0
    total_raw: int = 0
    total_outputs: int = 0
    total_notes: int = 0

    # 链接密度
    link_density: float = 0.0
    target_density: float = 3.0
    density_meets_target: bool = False
    weak_node_count: int = 0

    # Lint 结果
    lint_errors: int = 0
    lint_warnings: int = 0
    lint_info: int = 0
    lint_pass_rate: float = 0.0

    # Hunger 信号
    stale_count: int = 0
    orphan_count: int = 0
    compression_count: int = 0
    coverage_gap_count: int = 0
    total_hunger_items: int = 0

    # 消化管道
    active_sessions: int = 0
    completed_sessions: int = 0
    digestion_rate: float = 0.0

    # 排泄
    excreted_count: int = 0
    excretion_rate: float = 0.0

    # 知识增长
    new_notes_7d: int = 0
    new_notes_30d: int = 0
    growth_rate: float = 0.0

    # 综合评分
    health_score: float = 0.0

    # 引擎可用性标记（用于区分"无问题"和"引擎不可用"）
    lint_available: bool = False
    density_available: bool = False
    hunger_available: bool = False
    digestion_available: bool = False

    def to_dict(self) -> dict:
        """
        将指标集合转换为字典格式。

        Returns:
            包含所有指标字段的字典。
        """
        return {
            "total_concepts": self.total_concepts,
            "total_topics": self.total_topics,
            "total_summaries": self.total_summaries,
            "total_raw": self.total_raw,
            "total_outputs": self.total_outputs,
            "total_notes": self.total_notes,
            "link_density": round(self.link_density, 2),
            "target_density": self.target_density,
            "density_meets_target": self.density_meets_target,
            "weak_node_count": self.weak_node_count,
            "lint_errors": self.lint_errors,
            "lint_warnings": self.lint_warnings,
            "lint_info": self.lint_info,
            "lint_pass_rate": round(self.lint_pass_rate, 4),
            "stale_count": self.stale_count,
            "orphan_count": self.orphan_count,
            "compression_count": self.compression_count,
            "coverage_gap_count": self.coverage_gap_count,
            "total_hunger_items": self.total_hunger_items,
            "active_sessions": self.active_sessions,
            "completed_sessions": self.completed_sessions,
            "digestion_rate": round(self.digestion_rate, 4),
            "excreted_count": self.excreted_count,
            "excretion_rate": round(self.excretion_rate, 4),
            "new_notes_7d": self.new_notes_7d,
            "new_notes_30d": self.new_notes_30d,
            "growth_rate": round(self.growth_rate, 4),
            "health_score": round(self.health_score, 1),
        }


@dataclass
class DashboardReport:
    """
    仪表盘报告。

    包含完整的仪表盘指标、生成时间、知识库路径，
    以及可选的上次报告指标（用于趋势对比）。

    Attributes:
        metrics:            当前仪表盘指标集合
        timestamp:          报告生成时间戳（格式: YYYY-MM-DD HH:MM:SS）
        vault_path:         知识库根目录路径
        previous_metrics:   上次报告的指标（用于趋势对比），可为 None
    """

    metrics: DashboardMetrics
    timestamp: str
    vault_path: str
    previous_metrics: Optional[DashboardMetrics] = None

    def to_dict(self) -> dict:
        """
        将报告转换为字典格式。

        Returns:
            包含报告所有信息的字典。
        """
        result = {
            "timestamp": self.timestamp,
            "vault_path": self.vault_path,
            "metrics": self.metrics.to_dict(),
        }
        if self.previous_metrics:
            result["previous_metrics"] = self.previous_metrics.to_dict()
            result["trends"] = self._compute_trends()
        return result

    def to_json(self) -> str:
        """
        将报告转换为 JSON 格式字符串。

        Returns:
            格式化的 JSON 字符串。
        """
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def to_markdown(self) -> str:
        """
        将报告转换为 Markdown 格式。

        生成结构化的 Markdown 报告，包含综合评分、知识库存、
        链接密度、质量检查、饥饿信号、消化管道和知识增长等章节。
        如果存在上次报告指标，会在各指标旁显示趋势箭头。

        Returns:
            Markdown 格式的报告字符串。
        """
        m = self.metrics
        p = self.previous_metrics
        lines: list[str] = []

        # ---- 标题 ----
        lines.append("# 知识系统健康度仪表盘")
        lines.append("")
        lines.append(f"> 生成时间: {self.timestamp}")
        lines.append(f"> 知识库路径: {self.vault_path}")
        lines.append("")

        # ---- 综合评分 ----
        lines.append("## 综合评分")
        lines.append("")
        lines.append("| 指标 | 值 | 趋势 |")
        lines.append("|------|------|------|")

        # 健康评分趋势
        score_trend = self._trend_str("health_score", p, m.health_score, suffix="/100")
        lines.append(f"| 健康评分 | {m.health_score:.0f}/100 | {score_trend} |")

        # 知识总量趋势
        total_trend = self._trend_str("total_notes", p, m.total_notes, suffix=" 篇")
        lines.append(f"| 知识总量 | {m.total_notes} 篇 | {total_trend} |")
        lines.append("")

        # ---- 知识库存 ----
        lines.append("## 知识库存")
        lines.append("")
        lines.append("| 类型 | 数量 | 占比 |")
        lines.append("|------|------|------|")

        total = max(1, m.total_notes)
        inventory = [
            ("概念卡", m.total_concepts),
            ("主题页", m.total_topics),
            ("摘要", m.total_summaries),
            ("原始材料", m.total_raw),
            ("输出", m.total_outputs),
        ]
        for label, count in inventory:
            pct = count / total * 100
            lines.append(f"| {label} | {count} | {pct:.0f}% |")
        lines.append("")

        # ---- 链接密度 ----
        lines.append("## 链接密度")
        lines.append("")
        lines.append("| 指标 | 值 | 目标 | 状态 |")
        lines.append("|------|------|------|------|")

        density_status = "达标" if m.density_meets_target else "未达标"
        density_icon = "达标" if m.density_meets_target else "未达标"
        lines.append(
            f"| 整体密度 | {m.link_density:.2f} | {m.target_density:.1f} | {density_icon} |"
        )
        weak_status = "正常" if m.weak_node_count == 0 else "需关注"
        lines.append(f"| 薄弱节点 | {m.weak_node_count} | - | {weak_status} |")
        lines.append("")

        # ---- 质量检查 ----
        lines.append("## 质量检查")
        lines.append("")
        lines.append("| 维度 | Error | Warning | Info |")
        lines.append("|------|-------|---------|------|")
        lines.append(
            f"| 总计 | {m.lint_errors} | {m.lint_warnings} | {m.lint_info} |"
        )
        pass_pct = m.lint_pass_rate * 100
        lines.append(f"| 通过率 | {pass_pct:.1f}% | - | - |")
        lines.append("")

        # ---- 饥饿信号 ----
        lines.append("## 饥饿信号")
        lines.append("")
        lines.append("| 信号 | 数量 | 严重级别 |")
        lines.append("|------|------|---------|")

        hunger_signals = [
            ("陈旧知识", m.stale_count),
            ("孤岛笔记", m.orphan_count),
            ("压缩机会", m.compression_count),
            ("覆盖缺口", m.coverage_gap_count),
        ]
        for label, count in hunger_signals:
            # 根据数量和类型确定严重级别
            if label == "孤岛笔记" and count > 0:
                severity = "high"
            elif label in ("陈旧知识", "覆盖缺口") and count > 0:
                severity = "medium"
            elif count > 0:
                severity = "low"
            else:
                severity = "low"
            icon = SEVERITY_ICONS.get(severity, "⚪")
            lines.append(f"| {label} | {count} | {icon} |")

        lines.append(f"| **总计** | **{m.total_hunger_items}** | - |")
        lines.append("")

        # ---- 消化管道 ----
        lines.append("## 消化管道")
        lines.append("")
        lines.append("| 指标 | 值 |")
        lines.append("|------|------|")
        lines.append(f"| 活跃会话 | {m.active_sessions} |")
        lines.append(f"| 已完成会话 | {m.completed_sessions} |")
        digest_pct = m.digestion_rate * 100
        lines.append(f"| 完成率 | {digest_pct:.0f}% |")
        lines.append("")

        # ---- 排泄状态 ----
        lines.append("## 排泄状态")
        lines.append("")
        lines.append("| 指标 | 值 |")
        lines.append("|------|------|")
        lines.append(f"| 待排泄文件 | {m.excreted_count} |")
        excretion_pct = m.excretion_rate * 100
        lines.append(f"| 排泄率 | {excretion_pct:.1f}% |")
        lines.append("")

        # ---- 知识增长 ----
        lines.append("## 知识增长")
        lines.append("")
        lines.append("| 时间范围 | 新增 | 增长率 |")
        lines.append("|---------|------|--------|")
        growth_7d = m.growth_rate * 100 if m.total_notes > 0 else 0.0
        growth_30d = (m.new_notes_30d / max(1, m.total_notes)) * 100
        lines.append(f"| 最近 7 天 | {m.new_notes_7d} | {growth_7d:.1f}% |")
        lines.append(f"| 最近 30 天 | {m.new_notes_30d} | {growth_30d:.1f}% |")
        lines.append("")

        return "\n".join(lines)

    def _compute_trends(self) -> dict:
        """
        计算当前指标与上次指标之间的趋势变化。

        Returns:
            包含各指标变化值的字典。
        """
        if not self.previous_metrics:
            return {}

        p = self.previous_metrics
        m = self.metrics
        return {
            "health_score": round(m.health_score - p.health_score, 1),
            "total_notes": m.total_notes - p.total_notes,
            "total_concepts": m.total_concepts - p.total_concepts,
            "total_topics": m.total_topics - p.total_topics,
            "link_density": round(m.link_density - p.link_density, 2),
            "lint_errors": m.lint_errors - p.lint_errors,
            "lint_warnings": m.lint_warnings - p.lint_warnings,
            "total_hunger_items": m.total_hunger_items - p.total_hunger_items,
            "new_notes_7d": m.new_notes_7d,
            "new_notes_30d": m.new_notes_30d,
        }

    @staticmethod
    def _trend_str(
        field_name: str,
        previous: Optional[DashboardMetrics],
        current_value: float,
        suffix: str = "",
    ) -> str:
        """
        生成趋势指示字符串。

        比较当前值与上次值，生成带箭头的变化指示。
        正向变化显示绿色上箭头，负向变化显示红色下箭头。

        Args:
            field_name:    指标字段名称
            previous:      上次报告的指标（可为 None）
            current_value: 当前值
            suffix:        值的后缀（如 " 篇"、"/100"）

        Returns:
            趋势字符串，如 "↑ +3" 或 "↓ -2" 或 "-"（无上次数据时）
        """
        if previous is None:
            return "-"

        old_value = getattr(previous, field_name, None)
        if old_value is None:
            return "-"

        diff = current_value - old_value
        if diff > 0:
            return f"↑ +{diff:.0f}{suffix}" if diff == int(diff) else f"↑ +{diff:.1f}{suffix}"
        elif diff < 0:
            return f"↓ {diff:.0f}{suffix}" if diff == int(diff) else f"↓ {diff:.1f}{suffix}"
        else:
            return "→ 持平"


# ---------------------------------------------------------------------------
# DashboardEngine 核心引擎
# ---------------------------------------------------------------------------


class DashboardEngine:
    """
    知识系统健康度仪表盘引擎。

    聚合所有工具模块的数据源，生成综合健康报告。
    支持历史趋势对比和多种输出格式。

    数据源：
        1. 文件系统统计（各目录 .md 文件数量）
        2. DensityEngine.compute_density()（链接密度）
        3. LintEngine.run_all()（Lint 结果）
        4. HungerEngine.scan_all()（Hunger 信号）
        5. DigestionGate.list_active_sessions()（消化会话）
        6. ExcretionEngine.list_excreted()（排泄状态）
        7. 历史报告对比（如果存在）

    Attributes:
        vault_path: 知识库根目录的绝对路径
    """

    def __init__(self, vault_path: str):
        """
        初始化仪表盘引擎。

        Args:
            vault_path: 知识库根目录路径。
        """
        self.vault_path = Path(vault_path).resolve()

        if not self.vault_path.exists():
            raise FileNotFoundError(f"知识库目录不存在: {self.vault_path}")

        # 确保状态目录存在
        self._state_dir = self.vault_path / STATE_DIR
        self._state_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"仪表盘引擎初始化，知识库路径: {self.vault_path}")

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    def _count_files(self, directory: str) -> int:
        """
        统计目录下的 .md 文件数量。

        使用 _common.scan_md_files 递归扫描指定目录（相对于 vault_path），
        计算其中所有 .md 文件的数量。如果目录不存在，返回 0。

        Args:
            directory: 相对于 vault_path 的目录路径。

        Returns:
            .md 文件数量。
        """
        dir_path = self.vault_path / directory
        if not dir_path.exists():
            return 0

        return len(scan_md_files(self.vault_path, directory))

    def _count_recent_files(self, directory: str, days: int) -> int:
        """
        统计最近 N 天内修改的文件数量。

        递归扫描指定目录（相对于 vault_path），统计在最近 days 天内
        文件修改时间（mtime）落在该范围内的 .md 文件数量。

        Args:
            directory: 相对于 vault_path 的目录路径。
            days:      统计最近多少天内的文件。

        Returns:
            符合条件的 .md 文件数量。
        """
        dir_path = self.vault_path / directory
        if not dir_path.exists():
            return 0

        cutoff = datetime.now().timestamp() - (days * 86400)
        count = 0

        for root, dirs, files in os.walk(dir_path):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fname in files:
                if fname.endswith(".md"):
                    fpath = os.path.join(root, fname)
                    try:
                        mtime = os.path.getmtime(fpath)
                        if mtime >= cutoff:
                            count += 1
                    except OSError:
                        continue
        return count

    def _count_total_md_files(self) -> int:
        """
        统计整个知识库中的 .md 文件总数。

        使用 _common.scan_md_files 递归扫描 vault_path 下所有 .md 文件，
        自动跳过 SKIP_DIRS 中定义的系统目录。

        Returns:
            .md 文件总数。
        """
        return len(scan_md_files(self.vault_path))

    def _count_recent_total(self, days: int) -> int:
        """
        统计整个知识库中最近 N 天内修改的 .md 文件数量。

        Args:
            days: 统计最近多少天内的文件。

        Returns:
            符合条件的 .md 文件数量。
        """
        cutoff = datetime.now().timestamp() - (days * 86400)
        count = 0

        for root, dirs, files in os.walk(self.vault_path):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fname in files:
                if fname.endswith(".md"):
                    fpath = os.path.join(root, fname)
                    try:
                        mtime = os.path.getmtime(fpath)
                        if mtime >= cutoff:
                            count += 1
                    except OSError:
                        continue
        return count

    def _load_previous_report(self) -> Optional[DashboardMetrics]:
        """
        加载上次的仪表盘报告。

        从 .myco_state/dashboard-history.json 中读取最近一条历史记录，
        反序列化为 DashboardMetrics 对象。如果文件不存在或格式错误，
        返回 None。

        Returns:
            上次报告的 DashboardMetrics，无历史记录时返回 None。
        """
        history_file = self._state_dir / HISTORY_FILE
        if not history_file.exists():
            return None

        try:
            with open(history_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            history = data.get("history", [])
            if not history:
                return None

            # 取最近一条记录
            last_entry = history[-1]
            metrics_data = last_entry.get("metrics", {})
            return DashboardMetrics(**metrics_data)
        except (json.JSONDecodeError, IOError, TypeError) as e:
            logger.warning(f"加载历史报告失败: {e}")
            return None

    def _save_report(self, report: DashboardReport) -> None:
        """
        保存报告到历史记录。

        将当前报告追加到 .myco_state/dashboard-history.json 的 history 数组中。
        最多保留最近 90 天的历史记录，超出部分自动清理。

        Args:
            report: 要保存的 DashboardReport 实例。
        """
        history_file = self._state_dir / HISTORY_FILE

        # 加载已有历史
        history = []
        if history_file.exists():
            try:
                with open(history_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                history = data.get("history", [])
            except (json.JSONDecodeError, IOError):
                history = []

        # 追加新记录
        history.append({
            "timestamp": report.timestamp,
            "metrics": report.metrics.to_dict(),
        })

        # 清理超过 90 天的旧记录
        cutoff = datetime.now() - timedelta(days=90)
        cutoff_str = cutoff.strftime("%Y-%m-%d %H:%M:%S")
        history = [
            entry for entry in history
            if entry.get("timestamp", "") >= cutoff_str
        ]

        # 保存
        try:
            with open(history_file, "w", encoding="utf-8") as f:
                json.dump({"history": history}, f, ensure_ascii=False, indent=2)
            logger.info(f"仪表盘报告已保存，历史记录数: {len(history)}")
        except IOError as e:
            logger.error(f"保存仪表盘报告失败: {e}")

    def _compute_health_score(self, m: DashboardMetrics) -> float:
        """
        计算综合健康评分。

        基于各维度指标加权计算 0~100 的健康评分：
        - 链接密度（25 分）：密度达标得满分，按比例折算
        - Lint 通过率（25 分）：无错误得满分，有错误扣分
        - 饥饿信号（20 分）：无信号得满分，按数量扣分
        - 消化完成率（15 分）：完成率越高得分越高
        - 知识增长（15 分）：有增长得满分，无增长适当扣分

        Args:
            m: 仪表盘指标集合。

        Returns:
            综合健康评分（0.0 ~ 100.0）。
        """
        score = 0.0

        # 1. 链接密度评分（25 分）
        if m.density_available:
            if m.total_notes > 0:
                density_ratio = m.link_density / max(0.1, m.target_density)
                density_score = min(25.0, density_ratio * 25.0)
            else:
                density_score = 0.0
        else:
            # 引擎不可用，使用中间值
            density_score = 12.5
        score += density_score

        # 2. Lint 通过率评分（25 分）
        if m.lint_available:
            total_lint_items = m.lint_errors + m.lint_warnings + m.lint_info
            if total_lint_items > 0:
                # 错误权重更高
                lint_score = max(0.0, 25.0 - (m.lint_errors * 5 + m.lint_warnings * 1))
            else:
                lint_score = 25.0
        else:
            # 引擎不可用，使用中间值
            lint_score = 12.5
        score += lint_score

        # 3. 饥饿信号评分（20 分）
        if m.hunger_available:
            hunger_penalty = min(20.0, m.total_hunger_items * 2)
            hunger_score = max(0.0, 20.0 - hunger_penalty)
        else:
            # 引擎不可用，使用中间值
            hunger_score = 10.0
        score += hunger_score

        # 4. 消化完成率评分（15 分）
        if m.digestion_available:
            total_sessions = m.active_sessions + m.completed_sessions
            if total_sessions > 0:
                digest_score = m.digestion_rate * 15.0
            else:
                # 没有会话视为正常（不需要消化）
                digest_score = 15.0
        else:
            # 引擎不可用，使用中间值
            digest_score = 7.5
        score += digest_score

        # 5. 知识增长评分（15 分）
        if m.new_notes_7d > 0:
            growth_score = 15.0
        elif m.new_notes_30d > 0:
            growth_score = 10.0
        else:
            growth_score = 5.0
        score += growth_score

        return round(min(100.0, max(0.0, score)), 1)

    def _try_import_engine(self, module_name: str):
        """
        尝试导入工具模块中的引擎类。

        使用 importlib 从 tools 目录动态加载指定模块，
        避免直接修改 sys.path。
        如果导入失败（模块不存在或依赖缺失），返回 None。

        Args:
            module_name: 模块名称（如 "density", "lint" 等）。

        Returns:
            引擎类或 None。
        """
        try:
            import importlib.util

            # 模块名到（文件名, 类名）的映射
            module_map = {
                "density": ("density", "DensityEngine"),
                "lint": ("lint", "LintEngine"),
                "hunger": ("hunger", "HungerEngine"),
                "digestion_gate": ("digestion_gate", "DigestionGate"),
                "excretion": ("excretion", "ExcretionEngine"),
            }

            if module_name not in module_map:
                return None

            mod_name, class_name = module_map[module_name]
            tools_dir = Path(__file__).parent
            spec = importlib.util.spec_from_file_location(mod_name, tools_dir / f"{mod_name}.py")
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                sys.modules[mod_name] = mod
                spec.loader.exec_module(mod)
                return getattr(mod, class_name, None)
            return None
        except Exception as e:
            logger.debug(f"导入引擎 {module_name} 失败: {e}")
            return None

    # ------------------------------------------------------------------
    # 公开接口
    # ------------------------------------------------------------------

    def generate(self, save: bool = True) -> DashboardReport:
        """
        生成完整的仪表盘报告。

        聚合以下数据源：
        1. 文件系统统计（各目录 .md 文件数量）
        2. DensityEngine.compute_density()（链接密度）
        3. LintEngine.run_all()（Lint 结果）
        4. HungerEngine.scan_all()（Hunger 信号）
        5. DigestionGate.list_active_sessions()（消化会话）
        6. ExcretionEngine.list_excreted()（排泄状态）
        7. 历史报告对比（如果存在）

        如果某个引擎不可用，对应指标保持默认值（0 或 N/A）。

        Args:
            save: 是否保存报告到历史记录，默认为 True。

        Returns:
            DashboardReport 实例，包含完整的健康报告。
        """
        metrics = DashboardMetrics()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # ---- 1. 文件系统统计 ----
        logger.info("正在统计文件系统...")
        metrics.total_concepts = self._count_files(CONCEPTS_DIR)
        metrics.total_topics = self._count_files(TOPICS_DIR)
        metrics.total_summaries = self._count_files(LITERATURE_DIR)
        metrics.total_raw = self._count_files(RAW_DIR)
        metrics.total_outputs = self._count_files(OUTPUTS_DIR)
        metrics.total_notes = self._count_total_md_files()

        # 知识增长统计
        metrics.new_notes_7d = self._count_recent_total(days=7)
        metrics.new_notes_30d = self._count_recent_total(days=30)
        if metrics.total_notes > 0:
            metrics.growth_rate = metrics.new_notes_30d / metrics.total_notes

        # ---- 2. 链接密度 ----
        logger.info("正在计算链接密度...")
        density_cls = self._try_import_engine("density")
        if density_cls:
            try:
                density_engine = density_cls(str(self.vault_path))
                density_report = density_engine.compute_density()
                metrics.link_density = density_report.overall_density
                metrics.target_density = density_report.target_density
                metrics.density_meets_target = density_report.meets_target
                metrics.weak_node_count = len(density_report.weak_nodes)
                metrics.density_available = True
            except Exception as e:
                logger.warning(f"链接密度计算失败: {e}")
        else:
            logger.info("DensityEngine 不可用，跳过链接密度计算")

        # ---- 3. Lint 检查 ----
        logger.info("正在运行 Lint 检查...")
        lint_cls = self._try_import_engine("lint")
        if lint_cls:
            try:
                lint_engine = lint_cls(str(self.vault_path))
                lint_report = lint_engine.run_all()
                metrics.lint_errors = lint_report.total_errors
                metrics.lint_warnings = lint_report.total_warnings
                # 计算 info 数量
                metrics.lint_info = sum(
                    d.info_count for d in lint_report.dimensions
                )
                # 计算通过率：仅 error 视为不通过，warning 和 info 不影响通过率
                # 公式：1 - errors / (errors + warnings + info)
                total_items = (
                    metrics.lint_errors
                    + metrics.lint_warnings
                    + metrics.lint_info
                )
                if total_items > 0:
                    metrics.lint_pass_rate = (
                        (total_items - metrics.lint_errors) / total_items
                    )
                else:
                    metrics.lint_pass_rate = 1.0
                metrics.lint_available = True
            except Exception as e:
                logger.warning(f"Lint 检查失败: {e}")
        else:
            logger.info("LintEngine 不可用，跳过 Lint 检查")

        # ---- 4. Hunger 信号 ----
        logger.info("正在扫描饥饿信号...")
        hunger_cls = self._try_import_engine("hunger")
        if hunger_cls:
            try:
                hunger_engine = hunger_cls(str(self.vault_path))
                hunger_report = hunger_engine.scan_all()
                for signal in hunger_report.signals:
                    if signal.name == "stale_knowledge":
                        metrics.stale_count = signal.count
                    elif signal.name == "orphan_notes":
                        metrics.orphan_count = signal.count
                    elif signal.name == "compression_opportunity":
                        metrics.compression_count = signal.count
                    elif signal.name == "coverage_gap":
                        metrics.coverage_gap_count = signal.count
                metrics.total_hunger_items = sum(
                    s.count for s in hunger_report.signals
                )
                metrics.hunger_available = True
            except Exception as e:
                logger.warning(f"饥饿信号扫描失败: {e}")
        else:
            logger.info("HungerEngine 不可用，跳过饥饿信号扫描")

        # ---- 5. 消化管道 ----
        logger.info("正在查询消化管道状态...")
        digestion_cls = self._try_import_engine("digestion_gate")
        if digestion_cls:
            try:
                gate = digestion_cls(str(self.vault_path))
                active = gate.list_active_sessions()
                metrics.active_sessions = len(active)
                # 统计已完成会话
                completed = [
                    s for s in gate.sessions.values()
                    if s.status == "completed"
                ]
                metrics.completed_sessions = len(completed)
                total_sessions = metrics.active_sessions + metrics.completed_sessions
                if total_sessions > 0:
                    metrics.digestion_rate = (
                        metrics.completed_sessions / total_sessions
                    )
                else:
                    metrics.digestion_rate = 1.0
                metrics.digestion_available = True
            except Exception as e:
                logger.warning(f"消化管道查询失败: {e}")
        else:
            logger.info("DigestionGate 不可用，跳过消化管道查询")

        # ---- 6. 排泄状态 ----
        logger.info("正在查询排泄状态...")
        excretion_cls = self._try_import_engine("excretion")
        if excretion_cls:
            try:
                excretion_engine = excretion_cls(str(self.vault_path))
                excreted = excretion_engine.list_excreted()
                metrics.excreted_count = len(excreted)
                if metrics.total_notes > 0:
                    metrics.excretion_rate = (
                        metrics.excreted_count / metrics.total_notes
                    )
            except Exception as e:
                logger.warning(f"排泄状态查询失败: {e}")
        else:
            logger.info("ExcretionEngine 不可用，跳过排泄状态查询")

        # ---- 7. 计算综合评分 ----
        metrics.health_score = self._compute_health_score(metrics)

        # ---- 8. 加载上次报告用于趋势对比 ----
        previous_metrics = self._load_previous_report()

        # ---- 9. 构建报告 ----
        report = DashboardReport(
            metrics=metrics,
            timestamp=timestamp,
            vault_path=str(self.vault_path),
            previous_metrics=previous_metrics,
        )

        # 保存到历史记录（仅在 save=True 时）
        if save:
            self._save_report(report)

        logger.info(f"仪表盘报告生成完成，健康评分: {metrics.health_score:.1f}")
        return report

    def get_trend(self, days: int = 30) -> list[dict]:
        """
        获取指定天数内的健康趋势数据。

        从历史记录中读取最近 days 天内的所有报告，
        返回包含时间戳和关键指标的列表。

        Args:
            days: 查询最近多少天的数据，默认为 30 天。

        Returns:
            趋势数据列表，每项包含 timestamp 和关键指标字典。
            按时间升序排列。
        """
        history_file = self._state_dir / HISTORY_FILE
        if not history_file.exists():
            return []

        try:
            with open(history_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            history = data.get("history", [])
            if not history:
                return []

            # 过滤时间范围
            cutoff = datetime.now() - timedelta(days=days)
            cutoff_str = cutoff.strftime("%Y-%m-%d %H:%M:%S")

            trend = []
            for entry in history:
                ts = entry.get("timestamp", "")
                if ts >= cutoff_str:
                    m = entry.get("metrics", {})
                    trend.append({
                        "timestamp": ts,
                        "health_score": m.get("health_score", 0),
                        "total_notes": m.get("total_notes", 0),
                        "link_density": m.get("link_density", 0),
                        "lint_errors": m.get("lint_errors", 0),
                        "total_hunger_items": m.get("total_hunger_items", 0),
                    })

            return trend
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"读取趋势数据失败: {e}")
            return []


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------


def main():
    """
    命令行入口函数。

    用法:
        python dashboard.py /path/to/vault                    # 生成报告（Markdown）
        python dashboard.py /path/to/vault --format json      # JSON 格式
        python dashboard.py /path/to/vault --save             # 保存到 inspection/
        python dashboard.py /path/to/vault --trend 30         # 查看趋势
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="知识系统健康度仪表盘",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
功能:
  聚合所有工具模块的数据，生成综合健康报告。

示例:
  python dashboard.py /path/to/vault                        # Markdown 报告
  python dashboard.py /path/to/vault --format json          # JSON 格式
  python dashboard.py /path/to/vault --save                 # 保存到 inspection/
  python dashboard.py /path/to/vault --trend 30             # 查看趋势
        """,
    )
    parser.add_argument("vault_path", help="知识库根目录路径")
    parser.add_argument(
        "--format", default="markdown",
        choices=["markdown", "json"],
        help="输出格式（默认: markdown）",
    )
    parser.add_argument(
        "--save", action="store_true",
        help="保存 Markdown 报告到 inspection/dashboard-YYYY-MM-DD.md",
    )
    parser.add_argument(
        "--trend", type=int, default=0,
        help="查看指定天数内的健康趋势（如 --trend 30）",
    )

    args = parser.parse_args()

    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    try:
        engine = DashboardEngine(vault_path=args.vault_path)

        # 趋势模式
        if args.trend > 0:
            trend_data = engine.get_trend(days=args.trend)
            if not trend_data:
                print(f"最近 {args.trend} 天内无历史数据。")
                return

            print(f"# 健康趋势（最近 {args.trend} 天）")
            print("")
            print("| 时间 | 评分 | 知识总量 | 密度 | 错误 | 饥饿信号 |")
            print("|------|------|---------|------|------|---------|")
            for entry in trend_data:
                print(
                    f"| {entry['timestamp']} "
                    f"| {entry['health_score']:.0f} "
                    f"| {entry['total_notes']} "
                    f"| {entry['link_density']:.2f} "
                    f"| {entry['lint_errors']} "
                    f"| {entry['total_hunger_items']} |"
                )
            return

        # 生成报告
        report = engine.generate()

        if args.format == "json":
            print(report.to_json())
        else:
            print(report.to_markdown())

        # 保存到 inspection/ 目录
        if args.save:
            inspection_dir = Path(args.vault_path) / "inspection"
            inspection_dir.mkdir(parents=True, exist_ok=True)

            date_str = datetime.now().strftime("%Y-%m-%d")
            save_path = inspection_dir / f"dashboard-{date_str}.md"

            with open(save_path, "w", encoding="utf-8") as f:
                f.write(report.to_markdown())

            print(f"\n报告已保存到: {save_path}")

    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"意外错误: {e}", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
