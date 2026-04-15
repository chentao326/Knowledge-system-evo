"""
知识排泄机制模块 (Knowledge Excretion Engine)。

文件描述：
    实现知识系统中"排泄"流程的核心引擎。排泄是指将已不再需要的知识文件
    （标记为 lifecycle_status: excreted）移动到归档目录，并记录排泄理由，
    以保持知识库的精简和高效。同时支持从归档中恢复文件。

功能列表：
    1. 标记文件为待排泄（mark_for_excretion）：在文件 frontmatter 中添加排泄标记和理由
    2. 执行排泄（execute_excretion）：将标记文件移动到 raw/_archived/YYYY/MM/ 归档目录
    3. 列出待排泄文件（list_excreted）：查看所有已标记但尚未移动的文件
    4. 恢复已排泄文件（restore_file）：从归档目录恢复文件到原始位置
    5. 维护排泄日志（_update_excretion_log）：在 inspection/excretion-log.md 中追加记录

依赖：
    - Python 标准库（os, shutil, re, datetime, dataclasses, pathlib）
    - 无第三方依赖

用法示例：
    from excretion import ExcretionEngine

    engine = ExcretionEngine(vault_path="/path/to/knowledge-system")

    # 标记文件为待排泄
    engine.mark_for_excretion("knowledge/permanent/concepts/old-idea.md", "内容已被整合")

    # 预览排泄结果
    report = engine.execute_excretion(dry_run=True)
    print(report.to_markdown())

    # 执行排泄
    report = engine.execute_excretion()
    print(report.to_markdown())

    # 恢复文件
    engine.restore_file("raw/_archived/2026/04/old-idea.md")
"""

import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from _common import (
    SKIP_DIRS, parse_frontmatter, parse_frontmatter_file,
    build_frontmatter, write_frontmatter
)


# ==================== 数据类 ====================

@dataclass
class ExcretionRecord:
    """
    单条排泄记录。

    Attributes:
        original_path: 文件在知识库中的原始相对路径
        archived_path: 文件在归档目录中的相对路径
        reason: 排泄理由
        excreted_at: 排泄执行时间（ISO 格式字符串）
        file_size: 文件大小（字节）
        tags: 文件原始标签列表
    """
    original_path: str
    archived_path: str
    reason: str
    excreted_at: str
    file_size: int
    tags: list[str] = field(default_factory=list)


@dataclass
class ExcretionReport:
    """
    排泄执行报告。

    Attributes:
        moved: 成功排泄的文件记录列表
        skipped: 跳过的文件及原因列表，每项为 {"path": str, "reason": str}
        dry_run: 是否为预演模式（True 表示未实际移动文件）
    """
    moved: list[ExcretionRecord] = field(default_factory=list)
    skipped: list[dict] = field(default_factory=list)
    dry_run: bool = False

    def to_markdown(self) -> str:
        """
        将排泄报告转换为 Markdown 格式字符串。

        Returns:
            包含排泄结果的 Markdown 文本
        """
        lines = []
        header = "## 排泄报告（预演模式）" if self.dry_run else "## 排泄报告"
        lines.append(header)
        lines.append("")

        # 已排泄文件
        if self.moved:
            lines.append(f"### 已排泄文件（{len(self.moved)} 个）")
            lines.append("")
            for record in self.moved:
                lines.append(f"- `{record.original_path}` → `{record.archived_path}`")
                lines.append(f"  - 理由：{record.reason}")
                if record.tags:
                    lines.append(f"  - 标签：{', '.join(record.tags)}")
                size_kb = record.file_size / 1024
                lines.append(f"  - 文件大小：{size_kb:.1f} KB")
                lines.append(f"  - 排泄时间：{record.excreted_at}")
                lines.append("")
        else:
            lines.append("### 已排泄文件")
            lines.append("")
            lines.append("（无）")
            lines.append("")

        # 跳过的文件
        if self.skipped:
            lines.append(f"### 跳过的文件（{len(self.skipped)} 个）")
            lines.append("")
            for item in self.skipped:
                lines.append(f"`{item['path']}`：{item['reason']}")
            lines.append("")

        return "\n".join(lines)

    def to_dict(self) -> dict:
        """
        将排泄报告转换为字典格式。

        Returns:
            包含排泄结果的字典，含 moved 和 skipped 两个列表
        """
        return {
            "dry_run": self.dry_run,
            "moved": [
                {
                    "original_path": r.original_path,
                    "archived_path": r.archived_path,
                    "reason": r.reason,
                    "excreted_at": r.excreted_at,
                    "file_size": r.file_size,
                    "tags": r.tags,
                }
                for r in self.moved
            ],
            "skipped": self.skipped,
        }


# ==================== 核心引擎 ====================

class ExcretionEngine:
    """
    知识排泄引擎。

    负责管理知识库中文件的排泄（归档）和恢复流程。
    排泄是指将不再需要的知识文件移动到归档目录，
    以保持知识库的精简和高效。

    Attributes:
        vault_path: 知识库根目录的绝对路径
        archived_dir: 归档目录的绝对路径（raw/_archived/）
        log_path: 排泄日志文件的绝对路径（inspection/excretion-log.md）
    """

    def __init__(self, vault_path: str):
        """
        初始化排泄引擎。

        Args:
            vault_path: 知识库根目录的绝对路径
        """
        self.vault_path = os.path.abspath(vault_path)
        self.archived_dir = os.path.join(self.vault_path, "raw", "_archived")
        self.log_path = os.path.join(self.vault_path, "inspection", "excretion-log.md")

    def mark_for_excretion(self, file_path: str, reason: str) -> dict:
        """
        标记文件为待排泄。

        在文件的 YAML frontmatter 中添加或更新以下字段：
        - lifecycle_status: excreted
        - excretion_reason: <用户提供的理由>

        Args:
            file_path: 文件相对于知识库根目录的路径
            reason: 排泄理由

        Returns:
            操作结果字典，包含 success、file_path、message 字段

        Raises:
            FileNotFoundError: 文件不存在时返回失败结果
        """
        abs_path = os.path.join(self.vault_path, file_path)

        if not os.path.isfile(abs_path):
            return {
                "success": False,
                "file_path": file_path,
                "message": f"文件不存在：{file_path}",
            }

        # 解析现有 frontmatter
        metadata, content = parse_frontmatter_file(abs_path)

        # 更新排泄标记
        metadata["lifecycle_status"] = "excreted"
        metadata["excretion_reason"] = reason

        # 写回文件
        write_frontmatter(abs_path, metadata, content)

        return {
            "success": True,
            "file_path": file_path,
            "message": f"已标记为待排泄，理由：{reason}",
        }

    def execute_excretion(self, dry_run: bool = False) -> ExcretionReport:
        """
        执行排泄操作。

        扫描知识库中所有 lifecycle_status 为 excreted 的 Markdown 文件，
        将它们移动到 raw/_archived/YYYY/MM/ 归档目录，
        并在排泄日志中记录。

        Args:
            dry_run: 是否为预演模式。
                     True 时只扫描并报告，不实际移动文件；
                     False 时执行实际移动操作。

        Returns:
            ExcretionReport 对象，包含排泄和跳过的文件记录
        """
        report = ExcretionReport(dry_run=dry_run)
        now = datetime.now()
        year_month = now.strftime("%Y/%m")

        # 扫描所有标记为 excreted 的文件
        excreted_files = self._scan_excreted_files()

        for rel_path in excreted_files:
            abs_path = os.path.join(self.vault_path, rel_path)

            try:
                # 解析文件获取元信息和正文
                metadata, content = parse_frontmatter_file(abs_path)
                reason = metadata.get("excretion_reason", "未提供理由")
                tags = metadata.get("tags", [])
                if isinstance(tags, str):
                    tags = [tags]
                file_size = os.path.getsize(abs_path)

                # 构建归档路径
                filename = os.path.basename(rel_path)
                archived_rel = os.path.join("raw", "_archived", year_month, filename)
                archived_abs = os.path.join(self.vault_path, archived_rel)

                # 处理文件名冲突：如果归档目录中已存在同名文件，添加序号
                archived_abs, archived_rel = self._resolve_conflict(
                    archived_abs, archived_rel
                )

                if dry_run:
                    # 预演模式：只记录不移动
                    record = ExcretionRecord(
                        original_path=rel_path,
                        archived_path=archived_rel,
                        reason=reason,
                        excreted_at=now.isoformat(),
                        file_size=file_size,
                        tags=tags,
                    )
                    report.moved.append(record)
                else:
                    # 实际执行：在 frontmatter 中记录原始路径，然后移动文件
                    metadata["original_path"] = rel_path
                    write_frontmatter(abs_path, metadata, content)

                    # 创建目录并移动文件
                    os.makedirs(os.path.dirname(archived_abs), exist_ok=True)
                    shutil.move(abs_path, archived_abs)

                    record = ExcretionRecord(
                        original_path=rel_path,
                        archived_path=archived_rel,
                        reason=reason,
                        excreted_at=now.isoformat(),
                        file_size=file_size,
                        tags=tags,
                    )
                    report.moved.append(record)

            except Exception as e:
                report.skipped.append({
                    "path": rel_path,
                    "reason": f"处理失败：{str(e)}",
                })

        # 更新排泄日志（仅非预演模式）
        if report.moved and not dry_run:
            self._update_excretion_log(report.moved)

        return report

    def list_excreted(self) -> list[dict]:
        """
        列出所有标记为 excreted 但尚未移动的文件。

        扫描知识库中所有包含 lifecycle_status: excreted 的 Markdown 文件，
        返回它们的路径和排泄信息。

        Returns:
            文件信息字典列表，每项包含：
            - path: 文件相对路径
            - reason: 排泄理由
            - tags: 文件标签
            - file_size: 文件大小（字节）
        """
        excreted_files = self._scan_excreted_files()
        result = []

        for rel_path in excreted_files:
            abs_path = os.path.join(self.vault_path, rel_path)
            try:
                metadata, _ = parse_frontmatter_file(abs_path)
                reason = metadata.get("excretion_reason", "未提供理由")
                tags = metadata.get("tags", [])
                if isinstance(tags, str):
                    tags = [tags]
                file_size = os.path.getsize(abs_path)

                result.append({
                    "path": rel_path,
                    "reason": reason,
                    "tags": tags,
                    "file_size": file_size,
                })
            except Exception:
                result.append({
                    "path": rel_path,
                    "reason": "（无法解析文件）",
                    "tags": [],
                    "file_size": 0,
                })

        return result

    def restore_file(self, archived_path: str) -> dict:
        """
        从归档目录恢复文件到原始位置。

        将 raw/_archived/ 中的文件移动回其原始路径，
        并移除 lifecycle_status 和 excretion_reason 字段。

        Args:
            archived_path: 归档文件相对于知识库根目录的路径

        Returns:
            操作结果字典，包含 success、archived_path、restored_path、message 字段
        """
        abs_archived = os.path.join(self.vault_path, archived_path)

        if not os.path.isfile(abs_archived):
            return {
                "success": False,
                "archived_path": archived_path,
                "restored_path": None,
                "message": f"归档文件不存在：{archived_path}",
            }

        # 解析归档文件的 frontmatter，获取原始路径
        metadata, content = parse_frontmatter_file(abs_archived)
        original_path = metadata.get("original_path", "")

        if not original_path:
            return {
                "success": False,
                "archived_path": archived_path,
                "restored_path": None,
                "message": "归档文件中未找到 original_path 字段，无法确定恢复位置",
            }

        abs_original = os.path.join(self.vault_path, original_path)

        # 检查目标位置是否已存在文件，防止覆盖
        if os.path.exists(abs_original):
            return {
                "success": False,
                "archived_path": archived_path,
                "restored_path": None,
                "message": f"恢复目标位置已存在文件：{original_path}，请手动处理后重试",
            }

        try:
            # 确保目标目录存在
            os.makedirs(os.path.dirname(abs_original), exist_ok=True)

            # 移除排泄相关字段
            metadata.pop("lifecycle_status", None)
            metadata.pop("excretion_reason", None)
            metadata.pop("original_path", None)

            # 写回清理后的 frontmatter
            write_frontmatter(abs_archived, metadata, content)

            # 移动文件回原始位置
            shutil.move(abs_archived, abs_original)

            # 记录恢复操作到日志
            self._update_restoration_log(archived_path, original_path)

            return {
                "success": True,
                "archived_path": archived_path,
                "restored_path": original_path,
                "message": f"文件已恢复到：{original_path}",
            }

        except Exception as e:
            return {
                "success": False,
                "archived_path": archived_path,
                "restored_path": original_path,
                "message": f"恢复失败：{str(e)}",
            }

    def _update_excretion_log(self, records: list[ExcretionRecord]) -> None:
        """
        更新排泄日志文件。

        在 inspection/excretion-log.md 中追加排泄记录。
        如果日志文件不存在，则创建并写入标准头部。

        Args:
            records: 排泄记录列表
        """
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")

        # 确保日志目录存在
        log_dir = os.path.dirname(self.log_path)
        os.makedirs(log_dir, exist_ok=True)

        # 如果日志文件不存在，创建并写入头部
        if not os.path.isfile(self.log_path):
            header = f"""---
id: excretion-log
title: "知识排泄日志"
type: log
created_at: {date_str}
---

## 排泄记录

"""
            with open(self.log_path, "w", encoding="utf-8") as f:
                f.write(header)

        # 追加排泄记录
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(f"### {date_str}\n")
            for record in records:
                size_kb = record.file_size / 1024
                tags_str = ", ".join(record.tags) if record.tags else "无"
                f.write(f"- `{record.original_path}` → `{record.archived_path}`\n")
                f.write(f"  - 理由：{record.reason}\n")
                f.write(f"  - 标签：{tags_str}\n")
                f.write(f"  - 文件大小：{size_kb:.1f} KB\n")
                f.write("\n")

    def _update_restoration_log(self, archived_path: str, original_path: str) -> None:
        """
        在排泄日志中追加恢复记录。

        Args:
            archived_path: 归档文件的相对路径
            original_path: 恢复目标的相对路径
        """
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")

        # 确保日志文件存在
        if not os.path.isfile(self.log_path):
            self._update_excretion_log([])

        # 追加恢复记录
        with open(self.log_path, "a", encoding="utf-8") as f:
            # 检查是否已有恢复记录章节
            with open(self.log_path, "r", encoding="utf-8") as rf:
                content = rf.read()

            if "## 恢复记录" not in content:
                f.write("\n## 恢复记录\n\n")

            f.write(f"### {date_str}\n")
            f.write(f"- `{archived_path}` → `{original_path}`\n")
            f.write(f"  - 理由：需要重新参考\n")
            f.write("\n")

    def _scan_excreted_files(self) -> list[str]:
        """
        扫描知识库中所有标记为 excreted 的 Markdown 文件。

        递归遍历知识库目录，查找所有 .md 文件中
        lifecycle_status 为 excreted 的文件。
        跳过 .obsidian、.git、.myco_state 等系统目录，
        同时跳过 raw/_archived/ 归档目录。

        Returns:
            匹配文件的相对路径列表（相对于知识库根目录）
        """
        excreted = []

        for root, dirs, files in os.walk(self.vault_path):
            # 跳过系统目录和归档目录
            dirs[:] = [
                d for d in dirs
                if d not in SKIP_DIRS
                and not root.startswith(self.archived_dir)
            ]

            # 同时跳过归档目录下的子目录
            rel_root = os.path.relpath(root, self.vault_path)
            if rel_root.startswith("raw" + os.sep + "_archived"):
                dirs[:] = []
                continue

            for filename in files:
                if not filename.endswith(".md"):
                    continue

                file_abs = os.path.join(root, filename)
                rel_path = os.path.relpath(file_abs, self.vault_path)

                try:
                    metadata, _ = parse_frontmatter_file(file_abs)
                    if metadata.get("lifecycle_status") == "excreted":
                        excreted.append(rel_path)
                except Exception:
                    # 无法解析的文件跳过
                    continue

        return excreted

    def _resolve_conflict(
        self, archived_abs: str, archived_rel: str
    ) -> tuple[str, str]:
        """
        解决归档路径中的文件名冲突。

        如果目标位置已存在同名文件，自动在文件名中添加序号后缀。

        Args:
            archived_abs: 归档文件的绝对路径
            archived_rel: 归档文件的相对路径

        Returns:
            (resolved_abs, resolved_rel) 元组，为解决冲突后的路径
        """
        if not os.path.exists(archived_abs):
            return archived_abs, archived_rel

        # 分离文件名和扩展名
        base, ext = os.path.splitext(archived_abs)
        rel_base, _ = os.path.splitext(archived_rel)

        counter = 1
        while True:
            new_abs = f"{base}_{counter}{ext}"
            new_rel = f"{rel_base}_{counter}{ext}"
            if not os.path.exists(new_abs):
                return new_abs, new_rel
            counter += 1


# ==================== 命令行入口 ====================

def main():
    """
    命令行入口函数。

    支持的命令：
        mark <file_path> <reason>    标记文件为待排泄
        execute [--dry-run]          执行排泄
        list                        列出待排泄文件
        restore <archived_path>      恢复已排泄文件

    用法：
        python excretion.py mark knowledge/permanent/concepts/old.md "内容已整合"
        python excretion.py execute
        python excretion.py execute --dry-run
        python excretion.py list
        python excretion.py restore raw/_archived/2026/04/old.md
    """
    import argparse
    import sys

    # 确定知识库路径：优先使用环境变量，否则使用上级目录
    default_vault = os.environ.get(
        "KS_VAULT_PATH",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
    )

    parser = argparse.ArgumentParser(
        description="知识排泄工具 - 管理知识库文件的归档与恢复",
    )
    parser.add_argument(
        "--vault",
        default=default_vault,
        help="知识库根目录路径（默认：上级目录）",
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # mark 命令
    mark_parser = subparsers.add_parser("mark", help="标记文件为待排泄")
    mark_parser.add_argument("file_path", help="文件相对路径")
    mark_parser.add_argument("reason", help="排泄理由")

    # execute 命令
    exec_parser = subparsers.add_parser("execute", help="执行排泄")
    exec_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="预演模式，只报告不实际移动",
    )

    # list 命令
    subparsers.add_parser("list", help="列出待排泄文件")

    # restore 命令
    restore_parser = subparsers.add_parser("restore", help="恢复已排泄文件")
    restore_parser.add_argument("archived_path", help="归档文件相对路径")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    engine = ExcretionEngine(vault_path=args.vault)

    if args.command == "mark":
        result = engine.mark_for_excretion(args.file_path, args.reason)
        if result["success"]:
            print(f"[成功] {result['message']}")
        else:
            print(f"[失败] {result['message']}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "execute":
        report = engine.execute_excretion(dry_run=args.dry_run)
        print(report.to_markdown())
        print(f"\n总计：{len(report.moved)} 个文件排泄，{len(report.skipped)} 个跳过")

    elif args.command == "list":
        files = engine.list_excreted()
        if not files:
            print("当前没有待排泄的文件。")
        else:
            print(f"待排泄文件（{len(files)} 个）：\n")
            for f in files:
                size_kb = f["file_size"] / 1024
                tags_str = ", ".join(f["tags"]) if f["tags"] else "无"
                print(f"  - `{f['path']}`")
                print(f"    理由：{f['reason']}")
                print(f"    标签：{tags_str}")
                print(f"    大小：{size_kb:.1f} KB")
                print()

    elif args.command == "restore":
        result = engine.restore_file(args.archived_path)
        if result["success"]:
            print(f"[成功] {result['message']}")
        else:
            print(f"[失败] {result['message']}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
