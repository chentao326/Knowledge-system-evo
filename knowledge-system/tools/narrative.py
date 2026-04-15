"""
知识系统操作叙事记录与流程变异机制。

文件描述：
    本模块实现了知识系统的两个核心元机制：
    1. 操作叙事记录机制（Phase 3.1）：记录每次知识系统操作的完整叙事，
       包括操作类型、阶段、输入输出、遇到的问题与解决方案、结果和耗时。
    2. 流程变异机制（Phase 3.2）：当某个流程步骤的成功率低于阈值时，
       自动评估并触发变异（修改提示词、schema 或 lint 检查项），
       以持续优化知识系统的运行质量。

功能列表：
    - NarrativeEngine: 操作叙事记录引擎
        - record()          记录一条操作叙事
        - query()           查询叙事记录（支持按操作类型和结果过滤）
        - get_operation_stats()  获取指定操作类型的统计数据
        - get_recent()      获取最近 N 天的叙事记录
        - export_summary()  导出叙事摘要为 Markdown 格式
    - MutationEngine: 流程变异引擎
        - evaluate()        评估所有操作类型的成功率，返回需要变异的操作列表
        - propose_mutation()    提出一个变异建议（不自动应用）
        - apply_mutation()      应用指定的变异（修改对应的 prompts/ 或 schemas/ 文件）
        - revert_mutation()     回滚指定的变异
        - get_history()     获取变异历史记录
        - get_config()      获取当前变异配置
        - update_config()   更新变异配置
    - 命令行入口：支持 record/query/stats/summary/evaluate/propose/apply/revert/history 子命令

存储格式：
    - 叙事日志：.myco_state/narratives/YYYY-MM-DD.json（每天一个文件）
    - 变异记录：.myco_state/mutations.json
    - 变异配置：.myco_state/mutation-config.json

依赖说明：
    - 所有路径相对于 vault_path
    - 变异操作会自动记录到叙事日志中
    - apply_mutation() 实际修改文件时会备份原始内容

作者: Knowledge System Automation
"""

import argparse
import fcntl
import json
import logging
import os
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional
from uuid import uuid4

from _common import parse_frontmatter, build_frontmatter, write_frontmatter

# 模块级日志
logger = logging.getLogger(__name__)


# ==================== 常量定义 ====================

# 叙事日志存储目录（相对于 vault_path）
NARRATIVES_DIR = ".myco_state/narratives"

# 变异记录存储路径（相对于 vault_path）
MUTATIONS_FILE = ".myco_state/mutations.json"

# 变异配置存储路径（相对于 vault_path）
MUTATION_CONFIG_FILE = ".myco_state/mutation-config.json"

# 备份目录（相对于 vault_path）
BACKUP_DIR = ".myco_state/backups"

# 支持的操作类型
VALID_OPERATIONS = {"ingest", "digest", "output", "inspect", "lint", "excrete", "density"}

# 支持的操作结果
VALID_OUTCOMES = {"success", "partial", "failure"}

# 支持的变异类型
VALID_MUTATION_TYPES = {"prompt", "schema", "check_add", "check_remove"}

# 支持的变异状态
VALID_MUTATION_STATUSES = {"proposed", "applied", "reverted"}


# ==================== 数据类定义 ====================


@dataclass
class NarrativeEntry:
    """
    单条操作叙事记录。

    Attributes:
        id:               唯一 ID（UUID 前 8 位）
        timestamp:        ISO 格式时间戳
        operation:        操作类型（ingest/digest/output/inspect/lint/excrete/density）
        phase:            操作阶段（如 digest→absorb→seal→verify）
        action:           具体动作描述
        input_files:      输入文件列表
        output_files:     输出文件列表
        problems:         遇到的问题
        solutions:        最终的解决方案
        outcome:          结果（success/partial/failure）
        duration_seconds: 操作耗时（秒）
        metadata:         额外元数据
    """

    id: str = ""
    timestamp: str = ""
    operation: str = ""
    phase: str = ""
    action: str = ""
    input_files: list[str] = field(default_factory=list)
    output_files: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    solutions: list[str] = field(default_factory=list)
    outcome: str = ""
    duration_seconds: float = 0.0
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        """初始化后处理：自动生成 ID 和时间戳（如果未提供）。"""
        if not self.id:
            self.id = uuid4().hex[:8]
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> dict:
        """
        将叙事条目转换为字典格式。

        Returns:
            包含所有字段的字典
        """
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "operation": self.operation,
            "phase": self.phase,
            "action": self.action,
            "input_files": self.input_files,
            "output_files": self.output_files,
            "problems": self.problems,
            "solutions": self.solutions,
            "outcome": self.outcome,
            "duration_seconds": self.duration_seconds,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "NarrativeEntry":
        """
        从字典创建叙事条目。

        Args:
            data: 包含叙事条目字段的字典

        Returns:
            NarrativeEntry 实例
        """
        return cls(
            id=data.get("id", ""),
            timestamp=data.get("timestamp", ""),
            operation=data.get("operation", ""),
            phase=data.get("phase", ""),
            action=data.get("action", ""),
            input_files=data.get("input_files", []),
            output_files=data.get("output_files", []),
            problems=data.get("problems", []),
            solutions=data.get("solutions", []),
            outcome=data.get("outcome", ""),
            duration_seconds=data.get("duration_seconds", 0.0),
            metadata=data.get("metadata", {}),
        )


@dataclass
class NarrativeLog:
    """
    操作叙事日志。

    Attributes:
        entries:   叙事条目列表
        vault_path: 知识库根路径
    """

    entries: list[NarrativeEntry] = field(default_factory=list)
    vault_path: str = ""

    def to_dict(self) -> dict:
        """
        将叙事日志转换为字典格式。

        Returns:
            包含 entries 列表的字典
        """
        return {
            "entries": [entry.to_dict() for entry in self.entries],
        }

    def to_markdown(self) -> str:
        """
        将叙事日志转换为 Markdown 格式的可读报告。

        Returns:
            Markdown 格式的字符串
        """
        if not self.entries:
            return "# 操作叙事日志\n\n暂无记录。\n"

        lines = ["# 操作叙事日志\n"]
        lines.append(f"共 {len(self.entries)} 条记录\n")

        for entry in self.entries:
            lines.append(f"## [{entry.id}] {entry.operation}")
            lines.append(f"- **时间**: {entry.timestamp}")
            if entry.phase:
                lines.append(f"- **阶段**: {entry.phase}")
            lines.append(f"- **动作**: {entry.action}")
            lines.append(f"- **结果**: {entry.outcome}")
            lines.append(f"- **耗时**: {entry.duration_seconds:.2f}s")
            if entry.input_files:
                lines.append(f"- **输入**: {', '.join(entry.input_files)}")
            if entry.output_files:
                lines.append(f"- **输出**: {', '.join(entry.output_files)}")
            if entry.problems:
                lines.append(f"- **问题**: {', '.join(entry.problems)}")
            if entry.solutions:
                lines.append(f"- **方案**: {', '.join(entry.solutions)}")
            if entry.metadata:
                lines.append(f"- **元数据**: {json.dumps(entry.metadata, ensure_ascii=False)}")
            lines.append("")

        return "\n".join(lines)

    def get_stats(self) -> dict:
        """
        按操作类型统计成功率、平均耗时等指标。

        Returns:
            以操作类型为键的统计字典，包含 total、success、partial、failure、
            success_rate、avg_duration、common_problems 等字段
        """
        stats: dict[str, dict] = {}

        for entry in self.entries:
            op = entry.operation
            if op not in stats:
                stats[op] = {
                    "total": 0,
                    "success": 0,
                    "partial": 0,
                    "failure": 0,
                    "total_duration": 0.0,
                    "problems": [],
                }

            stats[op]["total"] += 1
            stats[op][entry.outcome] += 1
            stats[op]["total_duration"] += entry.duration_seconds
            stats[op]["problems"].extend(entry.problems)

        # 计算衍生指标
        for op, s in stats.items():
            s["success_rate"] = s["success"] / s["total"] if s["total"] > 0 else 0.0
            s["avg_duration"] = s["total_duration"] / s["total"] if s["total"] > 0 else 0.0

            # 统计常见问题（出现频次 Top 5）
            problem_counts: dict[str, int] = {}
            for p in s["problems"]:
                if p:
                    problem_counts[p] = problem_counts.get(p, 0) + 1
            s["common_problems"] = sorted(
                problem_counts.items(), key=lambda x: x[1], reverse=True
            )[:5]

            # 移除中间字段
            del s["total_duration"]
            del s["problems"]

        return stats


@dataclass
class MutationRecord:
    """
    单条变异记录。

    Attributes:
        id:            唯一 ID
        timestamp:     变异时间
        operation:     受影响的操作类型
        trigger:       触发原因（如 "success_rate_below_threshold"）
        mutation_type: 变异类型（prompt/schema/check_add/check_remove）
        before:        变异前的配置
        after:         变异后的配置
        rationale:     变异理由
        status:        状态（proposed/applied/reverted）
    """

    id: str = ""
    timestamp: str = ""
    operation: str = ""
    trigger: str = ""
    mutation_type: str = ""
    before: dict = field(default_factory=dict)
    after: dict = field(default_factory=dict)
    rationale: str = ""
    status: str = "proposed"

    def __post_init__(self):
        """初始化后处理：自动生成 ID 和时间戳（如果未提供）。"""
        if not self.id:
            self.id = uuid4().hex[:12]
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> dict:
        """
        将变异记录转换为字典格式。

        Returns:
            包含所有字段的字典
        """
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "operation": self.operation,
            "trigger": self.trigger,
            "mutation_type": self.mutation_type,
            "before": self.before,
            "after": self.after,
            "rationale": self.rationale,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MutationRecord":
        """
        从字典创建变异记录。

        Args:
            data: 包含变异记录字段的字典

        Returns:
            MutationRecord 实例
        """
        return cls(
            id=data.get("id", ""),
            timestamp=data.get("timestamp", ""),
            operation=data.get("operation", ""),
            trigger=data.get("trigger", ""),
            mutation_type=data.get("mutation_type", ""),
            before=data.get("before", {}),
            after=data.get("after", {}),
            rationale=data.get("rationale", ""),
            status=data.get("status", "proposed"),
        )


@dataclass
class MutationConfig:
    """
    变异配置。

    Attributes:
        success_rate_threshold:   成功率低于此值触发变异（默认 0.7）
        min_samples:              至少需要 N 次操作记录才评估（默认 5）
        max_mutations_per_cycle:  每个周期最多变异次数（默认 1）
        cooldown_days:            两次变异之间的冷却天数（默认 7）
    """

    success_rate_threshold: float = 0.7
    min_samples: int = 5
    max_mutations_per_cycle: int = 1
    cooldown_days: int = 7

    def to_dict(self) -> dict:
        """
        将变异配置转换为字典格式。

        Returns:
            包含所有配置字段的字典
        """
        return {
            "success_rate_threshold": self.success_rate_threshold,
            "min_samples": self.min_samples,
            "max_mutations_per_cycle": self.max_mutations_per_cycle,
            "cooldown_days": self.cooldown_days,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MutationConfig":
        """
        从字典创建变异配置。

        Args:
            data: 包含配置字段的字典

        Returns:
            MutationConfig 实例
        """
        return cls(
            success_rate_threshold=data.get("success_rate_threshold", 0.7),
            min_samples=data.get("min_samples", 5),
            max_mutations_per_cycle=data.get("max_mutations_per_cycle", 1),
            cooldown_days=data.get("cooldown_days", 7),
        )


# ==================== 操作叙事记录引擎 ====================


class NarrativeEngine:
    """
    操作叙事记录引擎（Phase 3.1）。

    负责记录、查询和统计知识系统操作的完整叙事。
    每次执行知识系统操作后，调用 record() 记录操作叙事，
    以便后续分析和流程优化。

    存储格式：
        - 每条叙事保存为 .myco_state/narratives/YYYY-MM-DD.json
        - 每天一个文件，包含当天所有叙事条目
        - 格式：{"date": "YYYY-MM-DD", "entries": [entry_dict, ...]}
    """

    def __init__(self, vault_path: str):
        """
        初始化叙事引擎。

        Args:
            vault_path: 知识库根路径，叙事日志存储在其下的
                        .myco_state/narratives/ 目录
        """
        self.vault_path = os.path.abspath(vault_path)
        self.narratives_dir = os.path.join(self.vault_path, NARRATIVES_DIR)

        # 确保叙事目录存在
        os.makedirs(self.narratives_dir, exist_ok=True)

    def _get_date_file(self, target_date: Optional[date] = None) -> str:
        """
        获取指定日期的叙事文件路径。

        Args:
            target_date: 目标日期，默认为今天

        Returns:
            叙事文件的完整路径
        """
        if target_date is None:
            target_date = date.today()
        filename = f"{target_date.isoformat()}.json"
        return os.path.join(self.narratives_dir, filename)

    def _load_date_file(self, target_date: Optional[date] = None) -> dict:
        """
        加载指定日期的叙事文件内容。

        Args:
            target_date: 目标日期，默认为今天

        Returns:
            叙事文件内容的字典，格式为 {"date": "...", "entries": [...]}
            如果文件不存在则返回空结构
        """
        filepath = self._get_date_file(target_date)
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"date": target_date.isoformat() if target_date else date.today().isoformat(), "entries": []}

    def _save_date_file(self, data: dict, target_date: Optional[date] = None) -> None:
        """
        保存叙事文件内容。

        Args:
            data:        要保存的叙事数据字典
            target_date: 目标日期，默认为今天
        """
        filepath = self._get_date_file(target_date)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def record(self, entry: NarrativeEntry) -> None:
        """
        记录一条操作叙事。

        将叙事条目追加到对应日期的 JSON 文件中。
        如果未指定时间戳，自动使用当前时间。

        Args:
            entry: 要记录的叙事条目
        """
        # 确保条目有 ID 和时间戳
        if not entry.id:
            entry.id = uuid4().hex[:8]
        if not entry.timestamp:
            entry.timestamp = datetime.now().isoformat()

        # 解析条目日期
        entry_date = date.fromisoformat(entry.timestamp[:10])

        logger.info(
            "记录叙事: id=%s, operation=%s, outcome=%s, phase=%s",
            entry.id, entry.operation, entry.outcome, entry.phase,
        )

        # 使用文件锁保护 load + modify + save 操作，防止竞态条件
        lock_path = self.narratives_dir + ".lock"
        lock_fd = None
        try:
            lock_fd = open(lock_path, 'w')
            fcntl.flock(lock_fd, fcntl.LOCK_EX)

            # 加载当天文件并追加
            data = self._load_date_file(entry_date)
            data["date"] = entry_date.isoformat()
            data["entries"].append(entry.to_dict())
            self._save_date_file(data, entry_date)
        finally:
            if lock_fd:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
                lock_fd.close()

    def query(
        self,
        operation: str = "",
        outcome: str = "",
        limit: int = 20,
    ) -> list[NarrativeEntry]:
        """
        查询叙事记录，支持按操作类型和结果过滤。

        按时间倒序返回最近的记录。

        Args:
            operation: 操作类型过滤（为空则不过滤）
            outcome:   结果过滤（为空则不过滤）
            limit:     最大返回条数

        Returns:
            匹配的 NarrativeEntry 列表
        """
        all_entries: list[NarrativeEntry] = []

        # 遍历所有叙事文件
        if not os.path.exists(self.narratives_dir):
            return []

        for filename in sorted(os.listdir(self.narratives_dir), reverse=True):
            if not filename.endswith(".json"):
                continue

            filepath = os.path.join(self.narratives_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            for entry_dict in data.get("entries", []):
                entry = NarrativeEntry.from_dict(entry_dict)

                # 应用过滤条件
                if operation and entry.operation != operation:
                    continue
                if outcome and entry.outcome != outcome:
                    continue

                all_entries.append(entry)

            # 提前终止：已收集足够条目（limit=0 表示不限制）
            if limit > 0 and len(all_entries) >= limit:
                break

        return all_entries[:limit] if limit > 0 else all_entries

    def get_operation_stats(self, operation: str) -> dict:
        """
        获取指定操作类型的统计数据。

        统计指标包括：总次数、各结果计数、成功率、平均耗时、常见问题。

        Args:
            operation: 操作类型

        Returns:
            统计字典，包含 total、success、partial、failure、
            success_rate、avg_duration、common_problems
        """
        # 查询该操作的所有记录（不限制数量）
        all_entries = self.query(operation=operation, limit=0)

        if not all_entries:
            return {
                "operation": operation,
                "total": 0,
                "success": 0,
                "partial": 0,
                "failure": 0,
                "success_rate": 0.0,
                "avg_duration": 0.0,
                "common_problems": [],
            }

        total = len(all_entries)
        success = sum(1 for e in all_entries if e.outcome == "success")
        partial = sum(1 for e in all_entries if e.outcome == "partial")
        failure = sum(1 for e in all_entries if e.outcome == "failure")
        total_duration = sum(e.duration_seconds for e in all_entries)

        # 统计常见问题
        problem_counts: dict[str, int] = {}
        for entry in all_entries:
            for p in entry.problems:
                if p:
                    problem_counts[p] = problem_counts.get(p, 0) + 1
        common_problems = sorted(
            problem_counts.items(), key=lambda x: x[1], reverse=True
        )[:5]

        return {
            "operation": operation,
            "total": total,
            "success": success,
            "partial": partial,
            "failure": failure,
            "success_rate": success / total if total > 0 else 0.0,
            "avg_duration": total_duration / total if total > 0 else 0.0,
            "common_problems": common_problems,
        }

    def get_recent(self, days: int = 7) -> list[NarrativeEntry]:
        """
        获取最近 N 天的叙事记录。

        Args:
            days: 天数（默认 7 天）

        Returns:
            最近 N 天内的 NarrativeEntry 列表，按时间倒序排列
        """
        all_entries: list[NarrativeEntry] = []
        cutoff = date.today() - timedelta(days=days)

        if not os.path.exists(self.narratives_dir):
            return []

        for filename in sorted(os.listdir(self.narratives_dir), reverse=True):
            if not filename.endswith(".json"):
                continue

            # 从文件名解析日期
            try:
                file_date = date.fromisoformat(filename[:-5])
            except ValueError:
                continue

            # 跳过早于截止日期的文件
            if file_date < cutoff:
                continue

            filepath = os.path.join(self.narratives_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            for entry_dict in data.get("entries", []):
                all_entries.append(NarrativeEntry.from_dict(entry_dict))

        # 按时间戳倒序排列
        all_entries.sort(key=lambda e: e.timestamp, reverse=True)
        return all_entries

    def export_summary(self) -> str:
        """
        导出叙事摘要为 Markdown 格式。

        包含总体统计和各操作类型的详细统计。

        Returns:
            Markdown 格式的摘要字符串
        """
        recent = self.get_recent(days=30)
        log = NarrativeLog(entries=recent, vault_path=self.vault_path)
        stats = log.get_stats()

        lines = ["# 操作叙事摘要\n"]
        lines.append(f"**统计周期**: 最近 30 天")
        lines.append(f"**总记录数**: {len(recent)}\n")

        if not stats:
            lines.append("暂无操作记录。\n")
            return "\n".join(lines)

        # 总体统计表
        lines.append("## 总体统计\n")
        lines.append("| 操作类型 | 总次数 | 成功 | 部分成功 | 失败 | 成功率 | 平均耗时 |")
        lines.append("|---------|--------|------|---------|------|--------|---------|")

        for op in sorted(stats.keys()):
            s = stats[op]
            lines.append(
                f"| {op} | {s['total']} | {s['success']} | {s['partial']} "
                f"| {s['failure']} | {s['success_rate']:.1%} | {s['avg_duration']:.2f}s |"
            )

        lines.append("")

        # 常见问题
        lines.append("## 常见问题\n")
        has_problems = False
        for op in sorted(stats.keys()):
            s = stats[op]
            if s["common_problems"]:
                has_problems = True
                lines.append(f"### {op}\n")
                for problem, count in s["common_problems"]:
                    lines.append(f"- [{count}次] {problem}")
                lines.append("")

        if not has_problems:
            lines.append("暂无常见问题记录。\n")

        return "\n".join(lines)


# ==================== 流程变异引擎 ====================


class MutationEngine:
    """
    流程变异引擎（Phase 3.2）。

    当某个流程步骤的成功率低于阈值时，评估并触发变异。
    变异类型包括：修改提示词（prompt）、修改 schema（schema）、
    增加或移除 lint 检查项（check_add/check_remove）。

    依赖 NarrativeEngine 提供操作统计数据。

    存储格式：
        - 变异记录：.myco_state/mutations.json
        - 变异配置：.myco_state/mutation-config.json
        - 文件备份：.myco_state/backups/<mutation_id>/
    """

    def __init__(self, vault_path: str, narrative_engine: NarrativeEngine):
        """
        初始化变异引擎。

        Args:
            vault_path:        知识库根路径
            narrative_engine:  叙事引擎实例，用于获取操作统计数据
        """
        self.vault_path = vault_path
        self.narrative_engine = narrative_engine
        self.mutations_file = os.path.join(vault_path, MUTATIONS_FILE)
        self.config_file = os.path.join(vault_path, MUTATION_CONFIG_FILE)
        self.backup_dir = os.path.join(vault_path, BACKUP_DIR)

        # 确保目录存在
        os.makedirs(os.path.dirname(self.mutations_file), exist_ok=True)
        os.makedirs(self.backup_dir, exist_ok=True)

        # 加载或初始化配置
        self._config = self._load_config()

    def _load_mutations(self) -> list[MutationRecord]:
        """
        从文件加载所有变异记录。

        Returns:
            MutationRecord 列表，按时间倒序排列
        """
        if not os.path.exists(self.mutations_file):
            return []

        with open(self.mutations_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        records = [MutationRecord.from_dict(d) for d in data.get("mutations", [])]
        records.sort(key=lambda r: r.timestamp, reverse=True)
        return records

    def _save_mutations(self, records: list[MutationRecord]) -> None:
        """
        保存所有变异记录到文件。

        Args:
            records: 要保存的变异记录列表
        """
        data = {
            "mutations": [r.to_dict() for r in records],
        }
        with open(self.mutations_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _load_config(self) -> MutationConfig:
        """
        从文件加载变异配置。

        Returns:
            MutationConfig 实例，如果文件不存在则返回默认配置
        """
        if os.path.exists(self.config_file):
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return MutationConfig.from_dict(data)
        return MutationConfig()

    def _save_config(self) -> None:
        """
        保存当前变异配置到文件。
        """
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self._config.to_dict(), f, ensure_ascii=False, indent=2)

    def _get_last_mutation_date(self, operation: str) -> Optional[date]:
        """
        获取指定操作类型的最后一次变异日期。

        Args:
            operation: 操作类型

        Returns:
            最后一次变异的日期，如果没有则返回 None
        """
        records = self._load_mutations()
        for record in records:
            if record.operation == operation and record.status in ("applied", "proposed"):
                return date.fromisoformat(record.timestamp[:10])
        return None

    def _is_in_cooldown(self, operation: str) -> bool:
        """
        检查指定操作类型是否处于变异冷却期。

        Args:
            operation: 操作类型

        Returns:
            如果处于冷却期返回 True，否则返回 False
        """
        last_date = self._get_last_mutation_date(operation)
        if last_date is None:
            return False

        cooldown_end = last_date + timedelta(days=self._config.cooldown_days)
        return date.today() < cooldown_end

    def _count_recent_mutations(self) -> int:
        """
        统计当前周期内已应用的变异次数。

        Returns:
            当前周期内已应用的变异数量
        """
        records = self._load_mutations()
        cutoff = date.today() - timedelta(days=self._config.cooldown_days)
        count = 0
        for record in records:
            record_date = date.fromisoformat(record.timestamp[:10])
            if record_date >= cutoff and record.status == "applied":
                count += 1
        return count

    def _backup_file(self, file_path: str, mutation_id: str) -> str:
        """
        备份指定文件到变异备份目录。

        Args:
            file_path:   要备份的文件路径（相对于 vault_path）
            mutation_id: 变异 ID，用于创建备份子目录

        Returns:
            备份文件的完整路径
        """
        abs_source = os.path.join(self.vault_path, file_path)
        backup_subdir = os.path.join(self.backup_dir, mutation_id)
        os.makedirs(backup_subdir, exist_ok=True)

        # 保持原始文件名
        backup_path = os.path.join(backup_subdir, os.path.basename(file_path))
        shutil.copy2(abs_source, backup_path)
        return backup_path

    def _restore_file(self, file_path: str, mutation_id: str) -> None:
        """
        从变异备份目录恢复文件。

        Args:
            file_path:   要恢复的文件路径（相对于 vault_path）
            mutation_id: 变异 ID，用于定位备份子目录
        """
        backup_subdir = os.path.join(self.backup_dir, mutation_id)
        backup_path = os.path.join(backup_subdir, os.path.basename(file_path))

        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"备份文件不存在: {backup_path}")

        abs_target = os.path.join(self.vault_path, file_path)
        shutil.copy2(backup_path, abs_target)

    def _get_suggested_mutations(self, operation: str, stats: dict) -> list[dict]:
        """
        根据操作统计数据生成建议的变异类型。

        Args:
            operation: 操作类型
            stats:     操作统计数据

        Returns:
            建议的变异列表，每项包含 mutation_type 和 rationale
        """
        suggestions = []

        if operation == "digest":
            suggestions.append({
                "mutation_type": "prompt",
                "rationale": f"digest 操作成功率 {stats['success_rate']:.1%}，"
                             f"低于阈值 {self._config.success_rate_threshold:.1%}，"
                             f"建议修改消化提示词以提高成功率",
            })
        elif operation == "lint":
            suggestions.append({
                "mutation_type": "check_remove",
                "rationale": f"lint 操作成功率 {stats['success_rate']:.1%}，"
                             f"低于阈值 {self._config.success_rate_threshold:.1%}，"
                             f"建议移除过于严格的检查项",
            })
        elif operation == "ingest":
            suggestions.append({
                "mutation_type": "schema",
                "rationale": f"ingest 操作成功率 {stats['success_rate']:.1%}，"
                             f"低于阈值 {self._config.success_rate_threshold:.1%}，"
                             f"建议调整摄取 schema 以提高兼容性",
            })
        else:
            suggestions.append({
                "mutation_type": "prompt",
                "rationale": f"{operation} 操作成功率 {stats['success_rate']:.1%}，"
                             f"低于阈值 {self._config.success_rate_threshold:.1%}，"
                             f"建议修改相关提示词或配置",
            })

        return suggestions

    def evaluate(self) -> list[dict]:
        """
        评估所有操作类型的成功率，返回需要变异的操作列表。

        遍历所有已知操作类型，检查其成功率是否低于阈值，
        同时考虑最小样本数和冷却期约束。

        Returns:
            需要变异的操作列表，每项包含：
            - operation: 操作类型
            - current_rate: 当前成功率
            - threshold: 阈值
            - suggested_mutations: 建议的变异列表
        """
        results = []

        # 检查当前周期是否已达到变异上限
        recent_mutations = self._count_recent_mutations()
        if recent_mutations >= self._config.max_mutations_per_cycle:
            return results

        for operation in VALID_OPERATIONS:
            stats = self.narrative_engine.get_operation_stats(operation)

            # 样本数不足，跳过评估
            if stats["total"] < self._config.min_samples:
                continue

            # 成功率不低于阈值，无需变异
            if stats["success_rate"] >= self._config.success_rate_threshold:
                continue

            # 处于冷却期，跳过
            if self._is_in_cooldown(operation):
                continue

            # 生成建议变异
            suggestions = self._get_suggested_mutations(operation, stats)

            results.append({
                "operation": operation,
                "current_rate": stats["success_rate"],
                "threshold": self._config.success_rate_threshold,
                "total_samples": stats["total"],
                "suggested_mutations": suggestions,
            })

        return results

    def propose_mutation(
        self,
        operation: str,
        mutation_type: str,
        rationale: str,
    ) -> MutationRecord:
        """
        提出一个变异建议（不自动应用）。

        创建一条状态为 "proposed" 的变异记录。

        Args:
            operation:     受影响的操作类型
            mutation_type: 变异类型（prompt/schema/check_add/check_remove）
            rationale:     变异理由

        Returns:
            创建的 MutationRecord 实例

        Raises:
            ValueError: 如果操作类型或变异类型无效
        """
        if operation not in VALID_OPERATIONS:
            raise ValueError(f"无效的操作类型: {operation}，有效值: {VALID_OPERATIONS}")
        if mutation_type not in VALID_MUTATION_TYPES:
            raise ValueError(f"无效的变异类型: {mutation_type}，有效值: {VALID_MUTATION_TYPES}")

        record = MutationRecord(
            operation=operation,
            trigger="manual_proposal",
            mutation_type=mutation_type,
            before={},
            after={},
            rationale=rationale,
            status="proposed",
        )

        # 保存变异记录
        records = self._load_mutations()
        records.insert(0, record)
        self._save_mutations(records)

        logger.info(
            "提出变异建议: id=%s, operation=%s, mutation_type=%s",
            record.id, record.operation, record.mutation_type,
        )

        # 将变异提议记录到叙事日志
        self.narrative_engine.record(
            NarrativeEntry(
                operation="mutation",
                phase="propose",
                action=f"提出变异建议: {operation}/{mutation_type}",
                problems=[],
                solutions=[rationale],
                outcome="success",
                metadata={"mutation_id": record.id},
            )
        )

        return record

    def apply_mutation(self, mutation_id: str) -> dict:
        """
        应用指定的变异。

        根据变异类型修改对应的 prompts/ 或 schemas/ 文件，
        并在修改前备份原始内容。变异操作会记录到叙事日志中。

        Args:
            mutation_id: 变异记录的 ID

        Returns:
            操作结果字典，包含 success、message、mutation 等字段

        Raises:
            ValueError: 如果变异记录不存在或状态不正确
        """
        records = self._load_mutations()
        target = None
        target_index = -1

        for i, record in enumerate(records):
            if record.id == mutation_id:
                target = record
                target_index = i
                break

        if target is None:
            logger.warning("应用变异失败: 变异记录不存在: %s", mutation_id)
            return {"success": False, "message": f"变异记录不存在: {mutation_id}"}

        if target.status != "proposed":
            logger.warning(
                "应用变异失败: 变异记录状态不正确: id=%s, status=%s",
                target.id, target.status,
            )
            return {
                "success": False,
                "message": f"变异记录状态不正确: {target.status}，只能应用 proposed 状态的变异",
            }

        # 根据变异类型执行不同的修改操作
        try:
            if target.mutation_type == "prompt":
                result = self._apply_prompt_mutation(target)
            elif target.mutation_type == "schema":
                result = self._apply_schema_mutation(target)
            elif target.mutation_type in ("check_add", "check_remove"):
                result = self._apply_check_mutation(target)
            else:
                return {
                    "success": False,
                    "message": f"不支持的变异类型: {target.mutation_type}",
                }
        except Exception as e:
            logger.error("应用变异执行异常: mutation_id=%s, error=%s", mutation_id, e)
            return {"success": False, "message": f"应用变异失败: {str(e)}"}

        # 更新变异记录状态
        target.status = "applied"
        records[target_index] = target
        self._save_mutations(records)

        logger.info(
            "变异已应用: id=%s, operation=%s, mutation_type=%s",
            target.id, target.operation, target.mutation_type,
        )

        # 记录到叙事日志
        self.narrative_engine.record(
            NarrativeEntry(
                operation="mutation",
                phase="apply",
                action=f"应用变异: {target.operation}/{target.mutation_type}",
                input_files=result.get("modified_files", []),
                problems=result.get("problems", []),
                solutions=[target.rationale],
                outcome="success" if result.get("success") else "failure",
                metadata={
                    "mutation_id": target.id,
                    "mutation_type": target.mutation_type,
                },
            )
        )

        return {
            "success": True,
            "message": f"变异 {mutation_id} 已成功应用",
            "mutation": target.to_dict(),
            "details": result,
        }

    def _apply_prompt_mutation(self, record: MutationRecord) -> dict:
        """
        应用 prompt 类型变异。

        在 prompts/ 目录下查找与操作类型对应的提示词文件，
        在文件末尾追加变异说明注释。

        Args:
            record: 变异记录

        Returns:
            操作结果字典
        """
        prompts_dir = os.path.join(self.vault_path, "prompts")
        if not os.path.exists(prompts_dir):
            return {"success": False, "problems": ["prompts/ 目录不存在"]}

        # 查找与操作类型相关的提示词文件
        modified_files = []
        modified_files_info = []
        for filename in os.listdir(prompts_dir):
            if not filename.endswith(".md") and not filename.endswith(".txt"):
                continue

            filepath = os.path.join(prompts_dir, filename)
            if record.operation in filename.lower():
                # 备份原始文件
                rel_path = os.path.relpath(filepath, self.vault_path)
                self._backup_file(rel_path, record.id)

                # 追加变异说明
                with open(filepath, "r", encoding="utf-8") as f:
                    original_content = f.read()

                mutation_note = (
                    f"\n\n<!-- Mutation {record.id} @ {record.timestamp} -->\n"
                    f"<!-- Rationale: {record.rationale} -->\n"
                    f"<!-- Status: applied -->\n"
                )
                with open(filepath, "a", encoding="utf-8") as f:
                    f.write(mutation_note)

                modified_files_info.append({"file": rel_path, "content_preview": original_content[:200]})
                record.after = {"file": rel_path, "mutation_note": mutation_note.strip()}
                modified_files.append(rel_path)

        record.before = {"files": modified_files_info}

        if not modified_files:
            return {
                "success": False,
                "problems": [f"未找到与操作类型 '{record.operation}' 相关的提示词文件"],
            }

        return {"success": True, "modified_files": modified_files}

    def _apply_schema_mutation(self, record: MutationRecord) -> dict:
        """
        应用 schema 类型变异。

        在 schemas/ 目录下查找与操作类型对应的 schema 文件，
        在文件末尾追加变异说明注释。

        Args:
            record: 变异记录

        Returns:
            操作结果字典
        """
        schemas_dir = os.path.join(self.vault_path, "schemas")
        if not os.path.exists(schemas_dir):
            return {"success": False, "problems": ["schemas/ 目录不存在"]}

        # 查找与操作类型相关的 schema 文件
        modified_files = []
        modified_files_info = []
        for filename in os.listdir(schemas_dir):
            if not filename.endswith(".json") and not filename.endswith(".yaml") and not filename.endswith(".yml"):
                continue

            filepath = os.path.join(schemas_dir, filename)
            if record.operation in filename.lower():
                # 备份原始文件
                rel_path = os.path.relpath(filepath, self.vault_path)
                self._backup_file(rel_path, record.id)

                # 读取原始内容
                with open(filepath, "r", encoding="utf-8") as f:
                    original_content = f.read()

                # 追加变异说明（JSON 文件用注释不合适，改为在 metadata 中添加）
                if filename.endswith(".json"):
                    try:
                        data = json.loads(original_content)
                        if "_mutations" not in data:
                            data["_mutations"] = []
                        data["_mutations"].append({
                            "id": record.id,
                            "timestamp": record.timestamp,
                            "rationale": record.rationale,
                            "status": "applied",
                        })
                        with open(filepath, "w", encoding="utf-8") as f:
                            json.dump(data, f, ensure_ascii=False, indent=2)
                    except json.JSONDecodeError:
                        # 非 JSON 内容，追加注释
                        with open(filepath, "a", encoding="utf-8") as f:
                            f.write(
                                f"\n# Mutation {record.id} @ {record.timestamp}\n"
                                f"# Rationale: {record.rationale}\n"
                            )
                else:
                    # YAML 文件追加注释
                    with open(filepath, "a", encoding="utf-8") as f:
                        f.write(
                            f"\n# Mutation {record.id} @ {record.timestamp}\n"
                            f"# Rationale: {record.rationale}\n"
                        )

                modified_files_info.append({"file": rel_path, "content_preview": original_content[:200]})
                record.after = {"file": rel_path, "mutation_id": record.id}
                modified_files.append(rel_path)

        record.before = {"files": modified_files_info}

        if not modified_files:
            return {
                "success": False,
                "problems": [f"未找到与操作类型 '{record.operation}' 相关的 schema 文件"],
            }

        return {"success": True, "modified_files": modified_files}

    def _apply_check_mutation(self, record: MutationRecord) -> dict:
        """
        应用 check_add / check_remove 类型变异。

        在 .myco_state/ 目录下维护一个 lint 检查项配置文件，
        记录需要添加或移除的检查项。

        Args:
            record: 变异记录

        Returns:
            操作结果字典
        """
        check_config_path = os.path.join(self.vault_path, ".myco_state", "lint-check-overrides.json")

        # 加载现有配置
        if os.path.exists(check_config_path):
            with open(check_config_path, "r", encoding="utf-8") as f:
                check_config = json.load(f)
        else:
            check_config = {"added": [], "removed": []}

        # 备份
        rel_path = os.path.relpath(check_config_path, self.vault_path)
        if os.path.exists(check_config_path):
            self._backup_file(rel_path, record.id)

        record.before = {"check_config": check_config.copy()}

        # 根据变异类型修改
        check_entry = {
            "mutation_id": record.id,
            "timestamp": record.timestamp,
            "rationale": record.rationale,
            "operation": record.operation,
        }

        if record.mutation_type == "check_add":
            check_config.setdefault("added", []).append(check_entry)
            action_desc = "添加 lint 检查项"
        else:
            check_config.setdefault("removed", []).append(check_entry)
            action_desc = "移除 lint 检查项"

        # 保存配置
        os.makedirs(os.path.dirname(check_config_path), exist_ok=True)
        with open(check_config_path, "w", encoding="utf-8") as f:
            json.dump(check_config, f, ensure_ascii=False, indent=2)

        record.after = {"check_config": check_config.copy()}

        return {
            "success": True,
            "modified_files": [rel_path],
            "action": action_desc,
        }

    def revert_mutation(self, mutation_id: str) -> dict:
        """
        回滚指定的变异。

        从备份目录恢复被修改的文件，并将变异记录状态更新为 "reverted"。
        回滚操作会记录到叙事日志中。

        Args:
            mutation_id: 变异记录的 ID

        Returns:
            操作结果字典，包含 success、message 等字段
        """
        records = self._load_mutations()
        target = None
        target_index = -1

        for i, record in enumerate(records):
            if record.id == mutation_id:
                target = record
                target_index = i
                break

        if target is None:
            logger.warning("回滚变异失败: 变异记录不存在: %s", mutation_id)
            return {"success": False, "message": f"变异记录不存在: {mutation_id}"}

        if target.status != "applied":
            logger.warning(
                "回滚变异失败: 状态不正确: id=%s, status=%s",
                target.id, target.status,
            )
            return {
                "success": False,
                "message": f"只能回滚已应用的变异，当前状态: {target.status}",
            }

        # 尝试从备份恢复文件
        backup_subdir = os.path.join(self.backup_dir, mutation_id)
        restored_files = []

        if os.path.exists(backup_subdir):
            for filename in os.listdir(backup_subdir):
                backup_path = os.path.join(backup_subdir, filename)
                # 恢复到原始位置
                if target.before and "file" in target.before:
                    abs_target = os.path.join(self.vault_path, target.before["file"])
                elif target.mutation_type in ("check_add", "check_remove"):
                    # check 类型变异修改的是固定的 lint-check-overrides.json
                    abs_target = os.path.join(
                        self.vault_path, ".myco_state", "lint-check-overrides.json"
                    )
                else:
                    # 无法确定原始路径，跳过
                    continue

                shutil.copy2(backup_path, abs_target)
                if target.before and "file" in target.before:
                    restored_files.append(target.before["file"])
                else:
                    restored_files.append(".myco_state/lint-check-overrides.json")
        else:
            logger.warning("回滚变异失败: 备份目录不存在: %s", backup_subdir)
            return {
                "success": False,
                "message": f"备份目录不存在: {backup_subdir}",
            }

        # 更新变异记录状态
        target.status = "reverted"
        records[target_index] = target
        self._save_mutations(records)

        logger.info(
            "变异已回滚: id=%s, operation=%s, mutation_type=%s, restored_files=%s",
            target.id, target.operation, target.mutation_type, restored_files,
        )

        # 记录到叙事日志
        self.narrative_engine.record(
            NarrativeEntry(
                operation="mutation",
                phase="revert",
                action=f"回滚变异: {target.operation}/{target.mutation_type}",
                output_files=restored_files,
                problems=[],
                solutions=[f"从备份恢复 {len(restored_files)} 个文件"],
                outcome="success",
                metadata={
                    "mutation_id": target.id,
                    "mutation_type": target.mutation_type,
                },
            )
        )

        return {
            "success": True,
            "message": f"变异 {mutation_id} 已成功回滚",
            "restored_files": restored_files,
            "mutation": target.to_dict(),
        }

    def get_history(self, limit: int = 20) -> list[MutationRecord]:
        """
        获取变异历史记录。

        Args:
            limit: 最大返回条数

        Returns:
            MutationRecord 列表，按时间倒序排列
        """
        records = self._load_mutations()
        return records[:limit]

    def get_config(self) -> MutationConfig:
        """
        获取当前变异配置。

        Returns:
            MutationConfig 实例
        """
        return self._config

    def update_config(self, **kwargs) -> None:
        """
        更新变异配置。

        支持更新以下字段：
        - success_rate_threshold: float
        - min_samples: int
        - max_mutations_per_cycle: int
        - cooldown_days: int

        Args:
            **kwargs: 要更新的配置字段

        Raises:
            ValueError: 如果提供了无效的配置字段
        """
        valid_fields = {
            "success_rate_threshold",
            "min_samples",
            "max_mutations_per_cycle",
            "cooldown_days",
        }

        for key, value in kwargs.items():
            if key not in valid_fields:
                raise ValueError(f"无效的配置字段: {key}，有效字段: {valid_fields}")
            setattr(self._config, key, value)

        self._save_config()


# ==================== 命令行入口 ====================


def _find_vault_path() -> str:
    """
    自动探测知识库根路径。

    从当前工作目录向上查找包含 .myco_state/ 或 knowledge/ 目录的路径。

    Returns:
        探测到的知识库根路径
    """
    current = os.getcwd()
    while current != os.path.dirname(current):
        if os.path.exists(os.path.join(current, ".myco_state")):
            return current
        if os.path.exists(os.path.join(current, "knowledge")):
            return current
        current = os.path.dirname(current)
    return os.getcwd()


def cmd_record(args):
    """
    处理 record 子命令：记录一条操作叙事。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    engine = NarrativeEngine(vault_path)

    entry = NarrativeEntry(
        operation=args.operation,
        phase=args.phase or "",
        action=args.action,
        input_files=args.input.split(",") if args.input else [],
        output_files=args.output.split(",") if args.output else [],
        problems=args.problems.split(",") if args.problems else [],
        solutions=args.solutions.split(",") if args.solutions else [],
        outcome=args.outcome,
        duration_seconds=args.duration,
        metadata=json.loads(args.metadata) if args.metadata else {},
    )

    engine.record(entry)
    print(f"[OK] 叙事已记录: {entry.id}")
    print(f"     操作: {entry.operation} | 结果: {entry.outcome} | 耗时: {entry.duration_seconds}s")


def cmd_query(args):
    """
    处理 query 子命令：查询叙事记录。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    engine = NarrativeEngine(vault_path)

    entries = engine.query(
        operation=args.operation or "",
        outcome=args.outcome or "",
        limit=args.limit,
    )

    if not entries:
        print("未找到匹配的叙事记录。")
        return

    log = NarrativeLog(entries=entries, vault_path=vault_path)
    print(log.to_markdown())


def cmd_stats(args):
    """
    处理 stats 子命令：获取操作统计数据。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    engine = NarrativeEngine(vault_path)

    stats = engine.get_operation_stats(args.operation)
    print(f"## 操作统计: {args.operation}\n")
    print(f"- 总次数: {stats['total']}")
    print(f"- 成功: {stats['success']}")
    print(f"- 部分成功: {stats['partial']}")
    print(f"- 失败: {stats['failure']}")
    print(f"- 成功率: {stats['success_rate']:.1%}")
    print(f"- 平均耗时: {stats['avg_duration']:.2f}s")

    if stats["common_problems"]:
        print(f"\n### 常见问题")
        for problem, count in stats["common_problems"]:
            print(f"- [{count}次] {problem}")


def cmd_summary(args):
    """
    处理 summary 子命令：导出叙事摘要。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    engine = NarrativeEngine(vault_path)

    print(engine.export_summary())


def cmd_evaluate(args):
    """
    处理 evaluate 子命令：评估需要变异的操作。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    narrative_engine = NarrativeEngine(vault_path)
    mutation_engine = MutationEngine(vault_path, narrative_engine)

    results = mutation_engine.evaluate()

    if not results:
        print("当前无需变异的操作。所有操作成功率均在阈值之上，或处于冷却期。")
        return

    print("## 变异评估结果\n")
    for r in results:
        print(f"### {r['operation']}")
        print(f"- 当前成功率: {r['current_rate']:.1%}")
        print(f"- 阈值: {r['threshold']:.1%}")
        print(f"- 样本数: {r['total_samples']}")
        print(f"- 建议变异:")
        for suggestion in r["suggested_mutations"]:
            print(f"  - [{suggestion['mutation_type']}] {suggestion['rationale']}")
        print()


def cmd_propose(args):
    """
    处理 propose 子命令：提出变异建议。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    narrative_engine = NarrativeEngine(vault_path)
    mutation_engine = MutationEngine(vault_path, narrative_engine)

    record = mutation_engine.propose_mutation(
        operation=args.operation,
        mutation_type=args.mutation_type,
        rationale=args.rationale,
    )

    print(f"[OK] 变异建议已创建: {record.id}")
    print(f"     操作: {record.operation}")
    print(f"     类型: {record.mutation_type}")
    print(f"     状态: {record.status}")
    print(f"     理由: {record.rationale}")


def cmd_apply(args):
    """
    处理 apply 子命令：应用变异。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    narrative_engine = NarrativeEngine(vault_path)
    mutation_engine = MutationEngine(vault_path, narrative_engine)

    result = mutation_engine.apply_mutation(args.mutation_id)

    if result["success"]:
        print(f"[OK] {result['message']}")
        if "details" in result and result["details"].get("modified_files"):
            print(f"     修改的文件: {', '.join(result['details']['modified_files'])}")
    else:
        print(f"[FAIL] {result['message']}")


def cmd_revert(args):
    """
    处理 revert 子命令：回滚变异。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    narrative_engine = NarrativeEngine(vault_path)
    mutation_engine = MutationEngine(vault_path, narrative_engine)

    result = mutation_engine.revert_mutation(args.mutation_id)

    if result["success"]:
        print(f"[OK] {result['message']}")
        if result.get("restored_files"):
            print(f"     恢复的文件: {', '.join(result['restored_files'])}")
    else:
        print(f"[FAIL] {result['message']}")


def cmd_history(args):
    """
    处理 history 子命令：查看变异历史。

    Args:
        args: 命令行参数（argparse 解析结果）
    """
    vault_path = args.vault_path or _find_vault_path()
    narrative_engine = NarrativeEngine(vault_path)
    mutation_engine = MutationEngine(vault_path, narrative_engine)

    records = mutation_engine.get_history(limit=args.limit)

    if not records:
        print("暂无变异历史记录。")
        return

    print(f"## 变异历史（最近 {len(records)} 条）\n")
    print("| ID | 时间 | 操作 | 类型 | 状态 | 理由 |")
    print("|----|------|------|------|------|------|")

    for record in records:
        rationale_short = record.rationale[:40] + "..." if len(record.rationale) > 40 else record.rationale
        print(
            f"| {record.id} | {record.timestamp[:16]} | {record.operation} "
            f"| {record.mutation_type} | {record.status} | {rationale_short} |"
        )


def main():
    """
    命令行入口函数。

    用法：
        # 叙事子命令
        python narrative.py record --operation digest --action "消化 raw 文件" --outcome success --input "raw/xxx.md" --output "knowledge/literature/xxx-summary.md"
        python narrative.py query --operation digest --limit 10
        python narrative.py stats --operation digest
        python narrative.py summary

        # 变异子命令
        python narrative.py evaluate
        python narrative.py propose --operation digest --type prompt --rationale "成功率过低"
        python narrative.py apply <mutation_id>
        python narrative.py revert <mutation_id>
        python narrative.py history
    """
    parser = argparse.ArgumentParser(
        description="知识系统操作叙事记录与流程变异工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--vault-path",
        default="",
        help="知识库根路径（默认自动探测）",
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # ---- record 子命令 ----
    record_parser = subparsers.add_parser("record", help="记录一条操作叙事")
    record_parser.add_argument("--operation", required=True, help="操作类型")
    record_parser.add_argument("--phase", default="", help="操作阶段")
    record_parser.add_argument("--action", required=True, help="具体动作描述")
    record_parser.add_argument("--input", default="", help="输入文件（逗号分隔）")
    record_parser.add_argument("--output", default="", help="输出文件（逗号分隔）")
    record_parser.add_argument("--problems", default="", help="遇到的问题（逗号分隔）")
    record_parser.add_argument("--solutions", default="", help="解决方案（逗号分隔）")
    record_parser.add_argument("--outcome", required=True, help="结果（success/partial/failure）")
    record_parser.add_argument("--duration", type=float, default=0.0, help="操作耗时（秒）")
    record_parser.add_argument("--metadata", default="", help="额外元数据（JSON 格式）")

    # ---- query 子命令 ----
    query_parser = subparsers.add_parser("query", help="查询叙事记录")
    query_parser.add_argument("--operation", default="", help="按操作类型过滤")
    query_parser.add_argument("--outcome", default="", help="按结果过滤")
    query_parser.add_argument("--limit", type=int, default=20, help="最大返回条数")

    # ---- stats 子命令 ----
    stats_parser = subparsers.add_parser("stats", help="获取操作统计数据")
    stats_parser.add_argument("--operation", required=True, help="操作类型")

    # ---- summary 子命令 ----
    subparsers.add_parser("summary", help="导出叙事摘要")

    # ---- evaluate 子命令 ----
    subparsers.add_parser("evaluate", help="评估需要变异的操作")

    # ---- propose 子命令 ----
    propose_parser = subparsers.add_parser("propose", help="提出变异建议")
    propose_parser.add_argument("--operation", required=True, help="受影响的操作类型")
    propose_parser.add_argument("--type", dest="mutation_type", required=True, help="变异类型")
    propose_parser.add_argument("--rationale", required=True, help="变异理由")

    # ---- apply 子命令 ----
    apply_parser = subparsers.add_parser("apply", help="应用变异")
    apply_parser.add_argument("mutation_id", help="变异记录 ID")

    # ---- revert 子命令 ----
    revert_parser = subparsers.add_parser("revert", help="回滚变异")
    revert_parser.add_argument("mutation_id", help="变异记录 ID")

    # ---- history 子命令 ----
    history_parser = subparsers.add_parser("history", help="查看变异历史")
    history_parser.add_argument("--limit", type=int, default=20, help="最大返回条数")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # 路由到对应的处理函数
    command_handlers = {
        "record": cmd_record,
        "query": cmd_query,
        "stats": cmd_stats,
        "summary": cmd_summary,
        "evaluate": cmd_evaluate,
        "propose": cmd_propose,
        "apply": cmd_apply,
        "revert": cmd_revert,
        "history": cmd_history,
    }

    handler = command_handlers.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
