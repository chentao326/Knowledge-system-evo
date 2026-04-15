"""
消化门控模块 — 四阶段消化流程控制器。

管理知识系统中原始材料从摄入到完全消化的完整生命周期。
通过严格的阶段门控机制，确保每一步的前置条件满足后才允许推进。

功能列表：
    1. DIGEST（消化）：读取 raw 文件，提取关键信息，生成摘要
    2. ABSORB（吸收）：将摘要与现有知识网络关联，创建概念卡
    3. SEAL（封存）：验证概念卡质量，更新索引
    4. VERIFY（验证）：检查新概念是否正确链接到知识网络
    5. 会话管理：创建、查询、中止消化会话，支持持久化存储
    6. 来源追溯：在摘要和概念卡中记录完整的来源链路信息
    7. 验证报告：生成结构化的消化报告（Markdown / Dict 格式）

使用示例：
    gate = DigestionGate("/path/to/vault")
    session = gate.start_digestion("raw/2026/04/2026-04-10-topic-001.md")
    gate.advance_to_absorb(session.session_id, "knowledge/literature/2026-04-10-topic-summary.md")
    gate.advance_to_seal(session.session_id, ["knowledge/concepts/topic-concept.md"])
    gate.advance_to_verify(session.session_id)
    report = gate.complete_digestion(session.session_id)
"""

import json
import logging
import os
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from _common import (
    SKIP_DIRS, WIKILINK_PATTERN, parse_frontmatter, extract_wikilinks,
    scan_md_files, read_file, build_frontmatter, update_file_frontmatter,
    parse_frontmatter_file
)

# 模块级日志
logger = logging.getLogger(__name__)

# ==================== 常量定义 ====================

# 四个消化阶段
STAGE_DIGEST = "digest"
STAGE_ABSORB = "absorb"
STAGE_SEAL = "seal"
STAGE_VERIFY = "verify"

# 会话状态
STATUS_ACTIVE = "active"
STATUS_COMPLETED = "completed"
STATUS_ABORTED = "aborted"

# 生命周期状态（写入文件 frontmatter）
LIFECYCLE_DIGESTING = "digesting"
LIFECYCLE_ABSORBING = "absorbing"
LIFECYCLE_SEALING = "sealing"
LIFECYCLE_VERIFYING = "verifying"
LIFECYCLE_DIGESTED = "digested"

# 阶段到生命周期状态的映射
STAGE_TO_LIFECYCLE = {
    STAGE_DIGEST: LIFECYCLE_DIGESTING,
    STAGE_ABSORB: LIFECYCLE_ABSORBING,
    STAGE_SEAL: LIFECYCLE_SEALING,
    STAGE_VERIFY: LIFECYCLE_VERIFYING,
}

# 会话持久化目录
STATE_DIR = ".myco_state"
SESSIONS_FILE = "digestion-sessions.json"


# ==================== 辅助函数 ====================
# （parse_frontmatter、build_frontmatter、update_file_frontmatter、extract_wikilinks
#   等已迁移至 _common.py 并通过顶部 import 引入）


def generate_session_id(raw_file: str) -> str:
    """
    基于 raw 文件名生成会话 ID。

    从 raw 文件路径中提取文件名（不含扩展名）作为会话 ID。
    如果文件名不符合预期格式，则追加 UUID 后缀。

    Args:
        raw_file: raw 文件的相对路径。

    Returns:
        生成的会话 ID 字符串。
    """
    stem = Path(raw_file).stem
    if stem and re.match(r"^\d{4}-\d{2}-\d{2}", stem):
        return stem
    return f"{stem}-{uuid.uuid4().hex[:8]}"


# ==================== 数据类 ====================

@dataclass
class DigestionSession:
    """
    消化会话数据类。

    跟踪单个 raw 文件从消化到验证的完整流程状态。
    包含所有中间产物和来源追溯信息。

    Attributes:
        session_id: 会话 ID，基于 raw 文件名生成。
        raw_file: 原始 raw 文件的相对路径。
        current_stage: 当前所处阶段（digest/absorb/seal/verify）。
        started_at: 会话创建时间（ISO 格式字符串）。
        updated_at: 最后更新时间（ISO 格式字符串）。
        summary_files: 消化阶段生成的摘要文件路径列表。
        concept_files: 吸收阶段生成的概念卡文件路径列表。
        source_trace: 来源追溯信息字典。
        status: 会话状态（active/completed/aborted）。
    """

    session_id: str
    raw_file: str
    current_stage: str = STAGE_DIGEST
    started_at: str = ""
    updated_at: str = ""
    summary_files: list = field(default_factory=list)
    concept_files: list = field(default_factory=list)
    source_trace: dict = field(default_factory=dict)
    verification_results: list = field(default_factory=list)
    status: str = STATUS_ACTIVE

    def __post_init__(self):
        """初始化后处理：设置默认时间戳。"""
        now = datetime.now().isoformat()
        if not self.started_at:
            self.started_at = now
        if not self.updated_at:
            self.updated_at = now

    def to_dict(self) -> dict:
        """
        将会话序列化为字典。

        Returns:
            包含所有会话字段的字典，适合 JSON 持久化。
        """
        return {
            "session_id": self.session_id,
            "raw_file": self.raw_file,
            "current_stage": self.current_stage,
            "started_at": self.started_at,
            "updated_at": self.updated_at,
            "summary_files": self.summary_files,
            "concept_files": self.concept_files,
            "source_trace": self.source_trace,
            "verification_results": self.verification_results,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DigestionSession":
        """
        从字典反序列化创建会话实例。

        Args:
            data: 包含会话字段的字典。

        Returns:
            DigestionSession 实例。
        """
        return cls(
            session_id=data.get("session_id", ""),
            raw_file=data.get("raw_file", ""),
            current_stage=data.get("current_stage", STAGE_DIGEST),
            started_at=data.get("started_at", ""),
            updated_at=data.get("updated_at", ""),
            summary_files=data.get("summary_files", []),
            concept_files=data.get("concept_files", []),
            source_trace=data.get("source_trace", {}),
            verification_results=data.get("verification_results", []),
            status=data.get("status", STATUS_ACTIVE),
        )


@dataclass
class DigestionReport:
    """
    消化报告数据类。

    汇总整个消化流程的验证结果、警告信息和最终判定。

    Attributes:
        session: 关联的消化会话。
        validation_results: 各阶段的验证结果列表。
        warnings: 过程中产生的警告信息列表。
        passed: 整体是否通过验证。
    """

    session: DigestionSession
    validation_results: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    passed: bool = False

    def to_dict(self) -> dict:
        """
        将报告序列化为字典。

        Returns:
            包含所有报告字段的字典。
        """
        return {
            "session_id": self.session.session_id,
            "raw_file": self.session.raw_file,
            "stages_completed": self._get_stages_completed(),
            "validation_results": self.validation_results,
            "warnings": self.warnings,
            "passed": self.passed,
            "summary_files": self.session.summary_files,
            "concept_files": self.session.concept_files,
        }

    def to_markdown(self) -> str:
        """
        将报告格式化为 Markdown 文本。

        Returns:
            结构化的 Markdown 格式报告。
        """
        lines = [
            f"# 消化报告: {self.session.session_id}",
            "",
            f"- **原始文件**: {self.session.raw_file}",
            f"- **开始时间**: {self.session.started_at}",
            f"- **完成时间**: {self.session.updated_at}",
            f"- **摘要文件**: {', '.join(self.session.summary_files) or '无'}",
            f"- **概念卡文件**: {', '.join(self.session.concept_files) or '无'}",
            f"- **最终结果**: {'通过' if self.passed else '未通过'}",
            "",
        ]

        # 验证结果详情
        if self.validation_results:
            lines.append("## 验证结果")
            lines.append("")
            for i, result in enumerate(self.validation_results, 1):
                stage = result.get("stage", "未知")
                passed = result.get("passed", False)
                checks = result.get("checks", [])
                status_icon = "PASS" if passed else "FAIL"
                lines.append(f"### 阶段 {i}: {stage.upper()} [{status_icon}]")
                lines.append("")
                for check in checks:
                    check_name = check.get("name", "")
                    check_passed = check.get("passed", False)
                    check_msg = check.get("message", "")
                    mark = "OK" if check_passed else "X"
                    lines.append(f"- [{mark}] {check_name}: {check_msg}")
                lines.append("")

        # 警告信息
        if self.warnings:
            lines.append("## 警告")
            lines.append("")
            for warning in self.warnings:
                lines.append(f"- {warning}")
            lines.append("")

        return "\n".join(lines)

    def _get_stages_completed(self) -> list[str]:
        """
        获取已完成的阶段列表。

        Returns:
            已完成阶段名称的列表。
        """
        stage_order = [STAGE_DIGEST, STAGE_ABSORB, STAGE_SEAL, STAGE_VERIFY]
        current_idx = stage_order.index(self.session.current_stage) if self.session.current_stage in stage_order else -1
        # 如果会话已完成，返回全部阶段
        if self.session.status == STATUS_COMPLETED:
            return stage_order[:]
        return stage_order[:current_idx + 1]


# ==================== 消化门控主类 ====================

class DigestionGate:
    """
    四阶段消化门控控制器。

    管理知识系统中原始材料的消化流程，通过严格的阶段门控确保质量。
    每个阶段转换都需要验证前置条件，支持会话持久化和来源追溯。

    阶段流程：
        DIGEST -> ABSORB -> SEAL -> VERIFY -> COMPLETED

    Attributes:
        vault_path: 知识库根目录的绝对路径。
        sessions: 当前加载的所有消化会话字典。
    """

    def __init__(self, vault_path: str):
        """
        初始化消化门控控制器。

        Args:
            vault_path: 知识库根目录的绝对路径。
        """
        self.vault_path = Path(vault_path).resolve()
        if not self.vault_path.exists():
            raise FileNotFoundError(f"知识库目录不存在: {self.vault_path}")

        # 确保状态目录存在
        self._state_dir = self.vault_path / STATE_DIR
        self._state_dir.mkdir(parents=True, exist_ok=True)

        # 加载已有会话
        self.sessions: dict[str, DigestionSession] = {}
        self._load_sessions()

        logger.info(f"消化门控初始化完成，知识库路径: {self.vault_path}")

    # ==================== 会话持久化 ====================

    def _sessions_file_path(self) -> Path:
        """
        获取会话持久化文件的路径。

        Returns:
            会话 JSON 文件的 Path 对象。
        """
        return self._state_dir / SESSIONS_FILE

    def _load_sessions(self):
        """
        从磁盘加载所有消化会话。

        读取 digestion-sessions.json 文件，反序列化为 DigestionSession 对象。
        文件不存在或格式错误时静默处理。
        """
        sessions_file = self._sessions_file_path()
        if not sessions_file.exists():
            logger.debug("无已有会话文件，初始化空会话列表")
            return

        try:
            with open(sessions_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            sessions_dict = data.get("sessions", {})
            for sid, sdata in sessions_dict.items():
                self.sessions[sid] = DigestionSession.from_dict(sdata)
            logger.info(f"已加载 {len(self.sessions)} 个消化会话")
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"加载会话文件失败: {e}")

    def _save_sessions(self):
        """
        将所有消化会话持久化到磁盘。

        将当前内存中的会话序列化为 JSON 并写入 digestion-sessions.json。
        """
        sessions_file = self._sessions_file_path()
        data = {
            "sessions": {
                sid: session.to_dict()
                for sid, session in self.sessions.items()
            }
        }
        try:
            with open(sessions_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.debug(f"已保存 {len(self.sessions)} 个会话到磁盘")
        except IOError as e:
            logger.error(f"保存会话文件失败: {e}")

    # ==================== 文件操作辅助 ====================

    def _resolve_path(self, relative_path: str) -> Path:
        """
        将相对路径解析为基于 vault_path 的绝对路径。

        Args:
            relative_path: 相对于知识库根目录的路径。

        Returns:
            解析后的绝对 Path 对象。
        """
        return (self.vault_path / relative_path).resolve()

    def _file_exists(self, relative_path: str) -> bool:
        """
        检查文件是否存在。

        Args:
            relative_path: 相对于知识库根目录的文件路径。

        Returns:
            文件存在返回 True。
        """
        return self._resolve_path(relative_path).exists()

    def _read_file(self, relative_path: str) -> Optional[str]:
        """
        读取文件内容。

        委托给 _common.read_file，失败时返回 None 以保持向后兼容。

        Args:
            relative_path: 相对于知识库根目录的文件路径。

        Returns:
            文件文本内容，失败返回 None。
        """
        content = read_file(self._resolve_path(relative_path))
        return content if content else None

    def _is_markdown_file(self, relative_path: str) -> bool:
        """
        检查文件是否为 Markdown 格式。

        Args:
            relative_path: 文件路径。

        Returns:
            是 Markdown 文件返回 True。
        """
        return relative_path.lower().endswith(".md")

    def _validate_raw_file(self, raw_file: str) -> tuple[bool, str]:
        """
        验证 raw 文件的存在性和格式。

        检查文件是否存在、是否为 Markdown 格式、是否包含 frontmatter。

        Args:
            raw_file: raw 文件的相对路径。

        Returns:
            (是否通过验证, 错误信息) 元组。
        """
        if not self._file_exists(raw_file):
            return False, f"Raw 文件不存在: {raw_file}"

        if not self._is_markdown_file(raw_file):
            return False, f"Raw 文件不是 Markdown 格式: {raw_file}"

        content = self._read_file(raw_file)
        if content is None:
            return False, f"无法读取 Raw 文件: {raw_file}"

        fmeta, _ = parse_frontmatter(content)
        if not fmeta:
            return False, f"Raw 文件缺少 frontmatter: {raw_file}"

        return True, ""

    def _validate_concept_file(self, concept_file: str) -> tuple[bool, str]:
        """
        验证概念卡文件的存在性和格式。

        检查文件是否存在、是否为 Markdown 格式、是否包含 frontmatter。

        Args:
            concept_file: 概念卡文件的相对路径。

        Returns:
            (是否通过验证, 错误信息) 元组。
        """
        if not self._file_exists(concept_file):
            return False, f"概念卡文件不存在: {concept_file}"

        if not self._is_markdown_file(concept_file):
            return False, f"概念卡文件不是 Markdown 格式: {concept_file}"

        content = self._read_file(concept_file)
        if content is None:
            return False, f"无法读取概念卡文件: {concept_file}"

        fmeta, _ = parse_frontmatter(content)
        if not fmeta:
            return False, f"概念卡文件缺少 frontmatter: {concept_file}"

        return True, ""

    # ==================== 阶段转换核心逻辑 ====================

    def start_digestion(self, raw_file: str) -> DigestionSession:
        """
        开始消化流程，创建消化会话。

        验证 raw 文件存在且格式正确，在 raw 文件的 frontmatter 中
        设置 lifecycle_status: digesting。

        Args:
            raw_file: 要消化的 raw 文件相对路径。

        Returns:
            创建的 DigestionSession 实例。

        Raises:
            ValueError: raw 文件验证失败或已有活跃会话时。
        """
        # 验证 raw 文件
        valid, error_msg = self._validate_raw_file(raw_file)
        if not valid:
            raise ValueError(f"无法开始消化: {error_msg}")

        # 检查是否已有该文件的活跃会话
        session_id = generate_session_id(raw_file)
        if session_id in self.sessions and self.sessions[session_id].status == STATUS_ACTIVE:
            raise ValueError(
                f"该文件已有活跃的消化会话: {session_id}，"
                f"请先完成或中止现有会话"
            )

        # 创建会话
        session = DigestionSession(
            session_id=session_id,
            raw_file=raw_file,
            current_stage=STAGE_DIGEST,
        )

        # 设置 raw 文件的 lifecycle_status
        abs_path = str(self._resolve_path(raw_file))
        update_file_frontmatter(abs_path, {"lifecycle_status": LIFECYCLE_DIGESTING})

        # 保存会话
        self.sessions[session_id] = session
        self._save_sessions()

        logger.info(f"消化会话已创建: {session_id}, 文件: {raw_file}")
        return session

    def advance_to_absorb(self, session_id: str, summary_file: str) -> dict:
        """
        从 DIGEST 阶段推进到 ABSORB 阶段。

        验证会话存在且处于 digest 阶段，验证 summary_file 存在，
        更新 lifecycle_status 为 absorbing，在 summary 文件中添加
        source_trace 标记。

        Args:
            session_id: 消化会话 ID。
            summary_file: 生成的摘要文件相对路径。

        Returns:
            包含操作结果的字典：
            {
                "success": bool,
                "session_id": str,
                "stage": "absorb",
                "message": str,
                "checks": list[dict]
            }

        Raises:
            ValueError: 会话不存在或前置条件不满足时。
        """
        checks = []

        # 验证会话存在且处于正确阶段
        session = self._get_active_session(session_id, STAGE_DIGEST)
        checks.append({
            "name": "会话状态验证",
            "passed": session is not None,
            "message": "会话存在且处于 digest 阶段" if session else "会话不存在或不在 digest 阶段",
        })
        if session is None:
            raise ValueError(f"会话 {session_id} 不存在或不在 digest 阶段")

        # 验证 summary_file 存在
        summary_exists = self._file_exists(summary_file)
        checks.append({
            "name": "摘要文件存在性",
            "passed": summary_exists,
            "message": f"摘要文件 {summary_file} 存在" if summary_exists else f"摘要文件不存在: {summary_file}",
        })
        if not summary_exists:
            raise ValueError(f"摘要文件不存在: {summary_file}")

        # 验证 summary_file 格式
        summary_valid, summary_error = self._validate_raw_file(summary_file)
        checks.append({
            "name": "摘要文件格式",
            "passed": summary_valid,
            "message": "摘要文件格式正确" if summary_valid else summary_error,
        })
        if not summary_valid:
            raise ValueError(f"摘要文件格式无效: {summary_error}")

        # 更新会话状态
        session.current_stage = STAGE_ABSORB
        session.updated_at = datetime.now().isoformat()
        session.summary_files.append(summary_file)

        # 构建 source_trace 信息
        raw_id = Path(session.raw_file).stem
        today = datetime.now().strftime("%Y-%m-%d")
        source_trace = {
            "raw_file": session.raw_file,
            "raw_id": raw_id,
            "digested_at": today,
            "digested_by": "digestion-gate",
        }
        session.source_trace = source_trace

        # 更新 raw 文件 lifecycle_status
        raw_abs_path = str(self._resolve_path(session.raw_file))
        update_file_frontmatter(raw_abs_path, {"lifecycle_status": LIFECYCLE_ABSORBING})

        # 在 summary 文件中添加 source_trace
        summary_abs_path = str(self._resolve_path(summary_file))
        update_file_frontmatter(summary_abs_path, {"source_trace": source_trace})
        update_file_frontmatter(summary_abs_path, {"lifecycle_status": LIFECYCLE_ABSORBING})

        # 保存会话
        self._save_sessions()

        logger.info(f"会话 {session_id} 已推进到 ABSORB 阶段")

        return {
            "success": True,
            "session_id": session_id,
            "stage": STAGE_ABSORB,
            "message": f"已推进到 ABSORB 阶段，摘要文件: {summary_file}",
            "checks": checks,
        }

    def advance_to_seal(self, session_id: str, concept_files: list) -> dict:
        """
        从 ABSORB 阶段推进到 SEAL 阶段。

        验证会话存在且处于 absorb 阶段，验证所有 concept_files 存在且格式正确，
        更新 lifecycle_status 为 sealing，检查概念卡之间的链接。

        Args:
            session_id: 消化会话 ID。
            concept_files: 生成的概念卡文件相对路径列表。

        Returns:
            包含操作结果的字典：
            {
                "success": bool,
                "session_id": str,
                "stage": "seal",
                "message": str,
                "checks": list[dict]
            }

        Raises:
            ValueError: 会话不存在或前置条件不满足时。
        """
        checks = []

        # 验证会话存在且处于正确阶段
        session = self._get_active_session(session_id, STAGE_ABSORB)
        checks.append({
            "name": "会话状态验证",
            "passed": session is not None,
            "message": "会话存在且处于 absorb 阶段" if session else "会话不存在或不在 absorb 阶段",
        })
        if session is None:
            raise ValueError(f"会话 {session_id} 不存在或不在 absorb 阶段")

        # 验证 concept_files 不为空
        if not concept_files:
            raise ValueError("概念卡文件列表不能为空")

        # 验证所有概念卡文件存在且格式正确
        all_concepts_valid = True
        for cf in concept_files:
            valid, error = self._validate_concept_file(cf)
            checks.append({
                "name": f"概念卡验证: {cf}",
                "passed": valid,
                "message": "格式正确" if valid else error,
            })
            if not valid:
                all_concepts_valid = False

        if not all_concepts_valid:
            raise ValueError("部分概念卡文件验证失败，请检查错误信息")

        # 更新会话状态
        session.current_stage = STAGE_SEAL
        session.updated_at = datetime.now().isoformat()
        session.concept_files = list(concept_files)

        # 在每个概念卡中添加 source_trace
        today = datetime.now().strftime("%Y-%m-%d")
        for cf in concept_files:
            concept_source_trace = {
                "raw_file": session.raw_file,
                "summary_file": session.summary_files[0] if session.summary_files else "",
                "created_via": "digestion-gate",
                "created_at": today,
            }
            cf_abs_path = str(self._resolve_path(cf))
            update_file_frontmatter(cf_abs_path, {"source_trace": concept_source_trace})
            update_file_frontmatter(cf_abs_path, {"lifecycle_status": LIFECYCLE_SEALING})

        # 更新 raw 文件 lifecycle_status
        raw_abs_path = str(self._resolve_path(session.raw_file))
        update_file_frontmatter(raw_abs_path, {"lifecycle_status": LIFECYCLE_SEALING})

        # 检查概念卡之间的链接
        link_checks = self._check_concept_links(concept_files)
        checks.extend(link_checks)

        # 保存会话
        self._save_sessions()

        logger.info(f"会话 {session_id} 已推进到 SEAL 阶段，共 {len(concept_files)} 个概念卡")

        return {
            "success": True,
            "session_id": session_id,
            "stage": STAGE_SEAL,
            "message": f"已推进到 SEAL 阶段，{len(concept_files)} 个概念卡已验证",
            "checks": checks,
        }

    def advance_to_verify(self, session_id: str) -> dict:
        """
        从 SEAL 阶段推进到 VERIFY 阶段。

        执行最终验证：
        - 概念卡 frontmatter 完整性
        - 概念卡之间的 wikilink 有效性
        - 概念卡与已有知识网络的连接（入链检查）
        - 索引更新检查

        Args:
            session_id: 消化会话 ID。

        Returns:
            包含验证结果的字典：
            {
                "success": bool,
                "session_id": str,
                "stage": "verify",
                "message": str,
                "checks": list[dict],
                "warnings": list[str]
            }

        Raises:
            ValueError: 会话不存在或前置条件不满足时。
        """
        checks = []
        warnings = []

        # 验证会话存在且处于正确阶段
        session = self._get_active_session(session_id, STAGE_SEAL)
        checks.append({
            "name": "会话状态验证",
            "passed": session is not None,
            "message": "会话存在且处于 seal 阶段" if session else "会话不存在或不在 seal 阶段",
        })
        if session is None:
            raise ValueError(f"会话 {session_id} 不存在或不在 seal 阶段")

        # 更新会话状态
        session.current_stage = STAGE_VERIFY
        session.updated_at = datetime.now().isoformat()

        # 更新所有相关文件的 lifecycle_status
        raw_abs_path = str(self._resolve_path(session.raw_file))
        update_file_frontmatter(raw_abs_path, {"lifecycle_status": LIFECYCLE_VERIFYING})

        for cf in session.concept_files:
            cf_abs_path = str(self._resolve_path(cf))
            update_file_frontmatter(cf_abs_path, {"lifecycle_status": LIFECYCLE_VERIFYING})

        for sf in session.summary_files:
            sf_abs_path = str(self._resolve_path(sf))
            update_file_frontmatter(sf_abs_path, {"lifecycle_status": LIFECYCLE_VERIFYING})

        # ---- 验证 1: 概念卡 frontmatter 完整性 ----
        fmeta_check = self._verify_concept_frontmatter(session.concept_files)
        checks.append(fmeta_check)
        if not fmeta_check["passed"]:
            warnings.append("部分概念卡 frontmatter 不完整")

        # ---- 验证 2: 概念卡之间的 wikilink 有效性 ----
        wikilink_check = self._verify_wikilinks(session.concept_files)
        checks.append(wikilink_check)
        if not wikilink_check["passed"]:
            warnings.append("部分概念卡之间的 wikilink 无效")

        # ---- 验证 3: 概念卡与已有知识网络的连接（入链检查） ----
        network_check = self._verify_network_connection(session.concept_files)
        checks.append(network_check)
        if not network_check["passed"]:
            warnings.append("部分概念卡未连接到已有知识网络")

        # ---- 验证 4: 索引更新检查 ----
        index_check = self._verify_index_update(session)
        checks.append(index_check)
        if not index_check["passed"]:
            warnings.append("索引文件可能需要更新")

        # 保存验证结果到会话，避免 complete_digestion 重复执行
        session.verification_results = [
            {"stage": STAGE_SEAL, **self._verify_concept_frontmatter(session.concept_files)},
            {"stage": STAGE_VERIFY, **self._verify_wikilinks(session.concept_files)},
            {"stage": STAGE_VERIFY, **self._verify_network_connection(session.concept_files)},
            {"stage": STAGE_VERIFY, **self._verify_index_update(session)},
        ]

        # 保存会话
        self._save_sessions()

        all_passed = all(c["passed"] for c in session.verification_results)
        logger.info(
            f"会话 {session_id} 已推进到 VERIFY 阶段，"
            f"验证结果: {'全部通过' if all_passed else '存在问题'}"
        )

        return {
            "success": True,
            "session_id": session_id,
            "stage": STAGE_VERIFY,
            "message": f"已推进到 VERIFY 阶段，验证: {'通过' if all_passed else '存在问题'}",
            "checks": checks,
            "warnings": warnings,
        }

    def complete_digestion(self, session_id: str) -> dict:
        """
        完成消化流程。

        将所有相关文件的 lifecycle_status 更新为 digested，
        将会话标记为 completed，生成并返回消化报告。

        Args:
            session_id: 消化会话 ID。

        Returns:
            消化报告字典，包含：
            {
                "success": bool,
                "session_id": str,
                "report": DigestionReport.to_dict(),
                "report_markdown": DigestionReport.to_markdown()
            }

        Raises:
            ValueError: 会话不存在或不在 verify 阶段时。
        """
        # 验证会话存在且处于 verify 阶段
        session = self._get_active_session(session_id, STAGE_VERIFY)
        if session is None:
            raise ValueError(f"会话 {session_id} 不存在或不在 verify 阶段")

        # 优先使用 advance_to_verify 中缓存的验证结果，避免重复执行
        if session.verification_results:
            validation_results = session.verification_results
            warnings = []
            for r in validation_results:
                if not r.get("passed", False):
                    if "wikilink" in r.get("name", "").lower():
                        warnings.append("部分概念卡之间的 wikilink 无效")
                    elif "网络" in r.get("name", ""):
                        warnings.append("部分概念卡未连接到已有知识网络")
                    elif "索引" in r.get("name", ""):
                        warnings.append("索引文件可能需要更新")
                    elif "frontmatter" in r.get("name", "").lower():
                        warnings.append("部分概念卡 frontmatter 不完整")
        else:
            # 回退：重新执行验证（兼容未经过 advance_to_verify 的场景）
            validation_results = []
            warnings = []

            fmeta_check = self._verify_concept_frontmatter(session.concept_files)
            validation_results.append({"stage": STAGE_SEAL, **fmeta_check})

            wikilink_check = self._verify_wikilinks(session.concept_files)
            validation_results.append({"stage": STAGE_VERIFY, **wikilink_check})
            if not wikilink_check["passed"]:
                warnings.append("部分概念卡之间的 wikilink 无效")

            network_check = self._verify_network_connection(session.concept_files)
            validation_results.append({"stage": STAGE_VERIFY, **network_check})
            if not network_check["passed"]:
                warnings.append("部分概念卡未连接到已有知识网络")

            index_check = self._verify_index_update(session)
            validation_results.append({"stage": STAGE_VERIFY, **index_check})
            if not index_check["passed"]:
                warnings.append("索引文件可能需要更新")

        all_passed = all(r.get("passed", False) for r in validation_results)

        # 更新所有文件的 lifecycle_status 为 digested
        raw_abs_path = str(self._resolve_path(session.raw_file))
        update_file_frontmatter(raw_abs_path, {"lifecycle_status": LIFECYCLE_DIGESTED})

        for cf in session.concept_files:
            cf_abs_path = str(self._resolve_path(cf))
            update_file_frontmatter(cf_abs_path, {"lifecycle_status": LIFECYCLE_DIGESTED})

        for sf in session.summary_files:
            sf_abs_path = str(self._resolve_path(sf))
            update_file_frontmatter(sf_abs_path, {"lifecycle_status": LIFECYCLE_DIGESTED})

        # 更新会话状态
        session.status = STATUS_COMPLETED
        session.updated_at = datetime.now().isoformat()
        self._save_sessions()

        # 生成报告
        report = DigestionReport(
            session=session,
            validation_results=validation_results,
            warnings=warnings,
            passed=all_passed,
        )

        logger.info(
            f"消化会话 {session_id} 已完成，"
            f"结果: {'通过' if all_passed else '未通过'}"
        )

        return {
            "success": True,
            "session_id": session_id,
            "passed": all_passed,
            "report": report.to_dict(),
            "report_markdown": report.to_markdown(),
        }

    # ==================== 会话查询与管理 ====================

    def get_session(self, session_id: str) -> Optional[DigestionSession]:
        """
        获取指定 ID 的消化会话。

        Args:
            session_id: 会话 ID。

        Returns:
            DigestionSession 实例，不存在返回 None。
        """
        return self.sessions.get(session_id)

    def list_active_sessions(self) -> list:
        """
        列出所有活跃的消化会话。

        Returns:
            状态为 active 的 DigestionSession 列表，
            按更新时间降序排列。
        """
        active = [
            s for s in self.sessions.values()
            if s.status == STATUS_ACTIVE
        ]
        active.sort(key=lambda s: s.updated_at, reverse=True)
        return active

    def abort_session(self, session_id: str, reason: str) -> dict:
        """
        中止消化会话，回滚所有相关文件的 lifecycle_status。

        将会话标记为 aborted，移除所有相关文件中的 lifecycle_status 字段。

        Args:
            session_id: 要中止的会话 ID。
            reason: 中止原因说明。

        Returns:
            包含操作结果的字典：
            {
                "success": bool,
                "session_id": str,
                "message": str,
                "reason": str
            }

        Raises:
            ValueError: 会话不存在时。
        """
        session = self.sessions.get(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")

        if session.status != STATUS_ACTIVE:
            return {
                "success": False,
                "session_id": session_id,
                "message": f"会话当前状态为 {session.status}，无法中止",
                "reason": reason,
            }

        # 回滚 raw 文件的 lifecycle_status
        raw_abs_path = str(self._resolve_path(session.raw_file))
        if os.path.exists(raw_abs_path):
            content = self._resolve_path(session.raw_file).read_text(encoding="utf-8")
            fmeta, body = parse_frontmatter(content)
            if "lifecycle_status" in fmeta:
                del fmeta["lifecycle_status"]
                new_frontmatter = build_frontmatter(fmeta)
                self._resolve_path(session.raw_file).write_text(
                    new_frontmatter + "\n" + body, encoding="utf-8"
                )

        # 回滚 summary 文件的 lifecycle_status 和 source_trace
        for sf in session.summary_files:
            sf_abs_path = str(self._resolve_path(sf))
            if os.path.exists(sf_abs_path):
                content = self._resolve_path(sf).read_text(encoding="utf-8")
                fmeta, body = parse_frontmatter(content)
                fmeta.pop("lifecycle_status", None)
                fmeta.pop("source_trace", None)
                new_frontmatter = build_frontmatter(fmeta)
                self._resolve_path(sf).write_text(
                    new_frontmatter + "\n" + body, encoding="utf-8"
                )

        # 回滚概念卡的 lifecycle_status 和 source_trace
        for cf in session.concept_files:
            cf_abs_path = str(self._resolve_path(cf))
            if os.path.exists(cf_abs_path):
                content = self._resolve_path(cf).read_text(encoding="utf-8")
                fmeta, body = parse_frontmatter(content)
                fmeta.pop("lifecycle_status", None)
                fmeta.pop("source_trace", None)
                new_frontmatter = build_frontmatter(fmeta)
                self._resolve_path(cf).write_text(
                    new_frontmatter + "\n" + body, encoding="utf-8"
                )

        # 更新会话状态
        session.status = STATUS_ABORTED
        session.updated_at = datetime.now().isoformat()
        self._save_sessions()

        logger.info(f"会话 {session_id} 已中止，原因: {reason}")

        return {
            "success": True,
            "session_id": session_id,
            "message": f"会话已中止，所有 lifecycle_status 已回滚",
            "reason": reason,
        }

    # ==================== 内部验证方法 ====================

    def _get_active_session(self, session_id: str, expected_stage: str) -> Optional[DigestionSession]:
        """
        获取活跃会话并验证其当前阶段。

        Args:
            session_id: 会话 ID。
            expected_stage: 期望的当前阶段。

        Returns:
            验证通过的 DigestionSession，否则返回 None。
        """
        session = self.sessions.get(session_id)
        if session is None:
            return None
        if session.status != STATUS_ACTIVE:
            return None
        if session.current_stage != expected_stage:
            return None
        return session

    def _check_concept_links(self, concept_files: list) -> list:
        """
        检查概念卡之间的 wikilink 交叉引用。

        提取每个概念卡中的 wikilink，验证链接目标是否在概念卡列表中
        或知识库中实际存在。

        Args:
            concept_files: 概念卡文件路径列表。

        Returns:
            验证检查结果列表。
        """
        checks = []

        # 构建概念卡文件名集合（不含扩展名，用于 wikilink 匹配）
        concept_names = set()
        for cf in concept_files:
            name = Path(cf).stem
            concept_names.add(name)
            # 也添加不含路径前缀的文件名
            concept_names.add(Path(cf).name.replace(".md", ""))

        for cf in concept_files:
            content = self._read_file(cf)
            if content is None:
                continue

            links = extract_wikilinks(content)
            if not links:
                checks.append({
                    "name": f"链接检查: {cf}",
                    "passed": True,
                    "message": "无 wikilink（可接受）",
                })
                continue

            # 检查每个链接目标是否存在
            broken_links = []
            for link in links:
                # 在概念卡列表中查找
                if link in concept_names:
                    continue
                # 在知识库中查找对应文件
                found = self._find_note_by_name(link)
                if not found:
                    broken_links.append(link)

            if broken_links:
                checks.append({
                    "name": f"链接检查: {cf}",
                    "passed": False,
                    "message": f"断链: {', '.join(broken_links)}",
                })
            else:
                checks.append({
                    "name": f"链接检查: {cf}",
                    "passed": True,
                    "message": f"所有 {len(links)} 个 wikilink 有效",
                })

        return checks

    def _find_note_by_name(self, name: str) -> bool:
        """
        在知识库中按名称查找笔记文件。

        搜索知识库中是否存在文件名（不含扩展名）匹配的 Markdown 文件。

        Args:
            name: 笔记名称（wikilink 目标）。

        Returns:
            找到返回 True。
        """
        # 在常见目录中搜索
        search_dirs = [
            self.vault_path / "knowledge" / "permanent" / "concepts",
            self.vault_path / "knowledge" / "literature",
        ]

        for search_dir in search_dirs:
            if not search_dir.exists():
                continue
            for md_file in search_dir.rglob("*.md"):
                if md_file.stem == name:
                    return True

        # 全局搜索（仅在子目录中搜索，避免搜索过深）
        for md_file in self.vault_path.rglob("*.md"):
            if any(skip in md_file.parts for skip in SKIP_DIRS):
                continue
            if md_file.stem == name:
                return True

        return False

    def _verify_concept_frontmatter(self, concept_files: list) -> dict:
        """
        验证概念卡 frontmatter 的完整性。

        检查每个概念卡是否包含必要的 frontmatter 字段：
        - source_trace
        - title 或 aliases

        Args:
            concept_files: 概念卡文件路径列表。

        Returns:
            验证结果字典 {"name", "passed", "message"}。
        """
        required_fields = ["source_trace"]
        optional_but_recommended = ["title", "aliases", "tags"]

        all_valid = True
        details = []

        for cf in concept_files:
            content = self._read_file(cf)
            if content is None:
                all_valid = False
                details.append(f"{cf}: 无法读取")
                continue

            fmeta, _ = parse_frontmatter(content)
            missing_required = [f for f in required_fields if f not in fmeta]
            missing_recommended = [f for f in optional_but_recommended if f not in fmeta]

            if missing_required:
                all_valid = False
                details.append(f"{cf}: 缺少必要字段 {missing_required}")
            elif missing_recommended:
                details.append(f"{cf}: 建议添加字段 {missing_recommended}")
            else:
                details.append(f"{cf}: frontmatter 完整")

        return {
            "name": "概念卡 frontmatter 完整性",
            "passed": all_valid,
            "message": "; ".join(details),
        }

    def _verify_wikilinks(self, concept_files: list) -> dict:
        """
        验证概念卡之间的 wikilink 有效性。

        Args:
            concept_files: 概念卡文件路径列表。

        Returns:
            验证结果字典 {"name", "passed", "message"}。
        """
        link_checks = self._check_concept_links(concept_files)
        all_passed = all(c["passed"] for c in link_checks)
        messages = [c["message"] for c in link_checks]

        return {
            "name": "Wikilink 有效性",
            "passed": all_passed,
            "message": "; ".join(messages),
        }

    def _verify_network_connection(self, concept_files: list) -> dict:
        """
        验证概念卡与已有知识网络的连接。

        通过入链检查：扫描知识库中其他文件是否引用了新创建的概念卡。
        至少需要摘要文件或已有概念卡引用新概念。

        Args:
            concept_files: 概念卡文件路径列表。

        Returns:
            验证结果字典 {"name", "passed", "message"}。
        """
        # 获取新概念卡的名称
        concept_names = set()
        for cf in concept_files:
            name = Path(cf).stem
            concept_names.add(name)

        # 在知识库中搜索对这些概念的引用（单次全库扫描）
        connected_concepts = set()
        concept_files_set = {str(Path(cf).resolve()) for cf in concept_files}

        # 收集所有非概念文件中的 wikilink
        all_links: dict[str, set[str]] = {}
        for md_file in self.vault_path.rglob("*.md"):
            if str(md_file.resolve()) in concept_files_set:
                continue
            if any(skip in md_file.parts for skip in SKIP_DIRS):
                continue
            try:
                content = md_file.read_text(encoding="utf-8")
                links = extract_wikilinks(content)
                if links:
                    all_links[str(md_file)] = set(links)
            except (IOError, OSError):
                continue

        # 检查每个概念是否被其他文件引用（支持别名链接 [[name|alias]]）
        for name in concept_names:
            for _, links in all_links.items():
                if name in links:
                    connected_concepts.add(name)
                    break

        disconnected = concept_names - connected_concepts
        if disconnected:
            return {
                "name": "知识网络连接（入链检查）",
                "passed": False,
                "message": f"未连接到知识网络的概念: {', '.join(disconnected)}",
            }

        return {
            "name": "知识网络连接（入链检查）",
            "passed": True,
            "message": f"所有 {len(concept_names)} 个概念均已连接到知识网络",
        }

    def _verify_index_update(self, session: DigestionSession) -> dict:
        """
        验证索引文件是否需要更新。

        检查知识库的索引文件（如 index.md）是否包含了新创建的概念卡引用。
        如果索引文件存在但未引用新概念，则发出警告。

        Args:
            session: 当前消化会话。

        Returns:
            验证结果字典 {"name", "passed", "message"}。
        """
        # 查找索引文件
        index_files = [
            self.vault_path / "knowledge" / "index" / "index.md",
            self.vault_path / "knowledge" / "index.md",
            self.vault_path / "index.md",
        ]

        existing_index = None
        for idx in index_files:
            if idx.exists():
                existing_index = idx
                break

        if existing_index is None:
            return {
                "name": "索引更新检查",
                "passed": True,
                "message": "未找到索引文件，跳过检查",
            }

        # 检查索引文件是否引用了新概念
        try:
            index_content = existing_index.read_text(encoding="utf-8")
        except IOError:
            return {
                "name": "索引更新检查",
                "passed": True,
                "message": "无法读取索引文件，跳过检查",
            }

        # 获取新概念卡名称
        concept_names = set()
        for cf in session.concept_files:
            concept_names.add(Path(cf).stem)

        # 检查索引中是否引用了新概念
        referenced = set()
        for name in concept_names:
            if name in index_content or f"[[{name}]]" in index_content:
                referenced.add(name)

        unreferenced = concept_names - referenced
        if unreferenced:
            return {
                "name": "索引更新检查",
                "passed": False,
                "message": f"索引中未引用的概念: {', '.join(unreferenced)}",
            }

        return {
            "name": "索引更新检查",
            "passed": True,
            "message": f"所有 {len(concept_names)} 个新概念已在索引中引用",
        }
