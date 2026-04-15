"""
_common.py - 知识系统工具集公共模块

本模块统一了各工具模块（digestion_gate、excretion、hunger 等）中
重复定义的常量与工具函数，包括：

- SKIP_DIRS / WIKILINK_PATTERN：全局共享常量
- parse_frontmatter：YAML frontmatter 解析（支持嵌套字典、列表、布尔值、数字）
- extract_wikilinks：从 Markdown 内容中提取去重保序的 wikilink 目标
- scan_md_files：递归扫描指定目录下的 .md 文件，自动跳过 SKIP_DIRS
- read_file：安全读取文件内容，失败返回空字符串
- build_frontmatter：将字典构建为 YAML frontmatter 文本块
- write_frontmatter：将 metadata + content 写回文件
- update_file_frontmatter：读取文件、合并 frontmatter 更新后写回
- parse_frontmatter_file：便利函数，读取文件并解析 frontmatter
"""

import logging
import re
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 1. 全局常量
# ---------------------------------------------------------------------------

# 扫描文件时需要跳过的目录集合
SKIP_DIRS = {".obsidian", ".git", ".myco_state", "node_modules", "__pycache__", ".trash"}

# 匹配 Obsidian 风格的 [[wikilink]] 或 [[wikilink|显示文本]]
WIKILINK_PATTERN = re.compile(r'\[\[([^\]\|]+)(?:\|[^\]]+)?\]\]')


# ---------------------------------------------------------------------------
# 2. YAML frontmatter 解析
# ---------------------------------------------------------------------------

def _simple_yaml_parse(text: str) -> dict[str, Any]:
    """
    将 YAML 风格的纯文本解析为字典。

    支持的类型：
    - 嵌套字典（缩进键值对）
    - 列表（以 - 开头的行）
    - 布尔值（true/false）
    - 数字（int / float）
    - 纯字符串

    Args:
        text: YAML frontmatter 区域内的纯文本（不含 --- 分隔符）。

    Returns:
        解析后的字典。
    """
    result: dict[str, Any] = {}
    lines = text.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 跳过空行和注释
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        # 顶层键值对
        if ":" in stripped and not stripped.startswith("-"):
            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip()

            if not value:
                # 值为空 —— 可能是嵌套字典或列表
                # 前瞻：检查下一行是否以 - 开头（列表）
                if i + 1 < len(lines) and lines[i + 1].strip().startswith("- "):
                    # 收集列表项
                    items: list[str] = []
                    i += 1
                    while i < len(lines) and lines[i].strip().startswith("- "):
                        items.append(lines[i].strip()[2:].strip())
                        i += 1
                    result[key] = items
                    continue
                else:
                    # 收集嵌套字典
                    sub_dict: dict[str, Any] = {}
                    i += 1
                    while i < len(lines):
                        sub_line = lines[i]
                        sub_stripped = sub_line.strip()
                        # 遇到空行或回到顶层缩进时结束
                        if not sub_stripped:
                            i += 1
                            continue
                        if not sub_line.startswith(" ") and not sub_line.startswith("\t"):
                            break
                        if ":" in sub_stripped and not sub_stripped.startswith("-"):
                            sk, _, sv = sub_stripped.partition(":")
                            sub_dict[sk.strip()] = _parse_value(sv.strip())
                            i += 1
                        else:
                            i += 1
                    result[key] = sub_dict
                    continue
            else:
                result[key] = _parse_value(value)
                i += 1
                continue

        i += 1

    return result


def _parse_value(value: str) -> Any:
    """
    将字符串值转换为合适的 Python 类型。

    依次尝试布尔值、整数、浮点数，都不匹配则返回原始字符串。

    Args:
        value: 待转换的字符串值。

    Returns:
        转换后的 Python 对象。
    """
    if value.lower() in ("true", "false"):
        return value.lower() == "true"
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value


def parse_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """
    从 Markdown 内容字符串中解析 YAML frontmatter。

    解析规则：
    - 内容必须以 '---' 开头
    - 第二个 '---' 标记 frontmatter 结束
    - frontmatter 与 body 之间的空行会被保留在 body 中

    Args:
        content: 完整的 Markdown 文件内容字符串。

    Returns:
        二元组 (metadata, body)：
        - metadata: 解析后的 frontmatter 字典，无 frontmatter 时为空字典。
        - body: 去除 frontmatter 后的正文内容。
    """
    if not content.startswith("---"):
        return {}, content

    # 找到第二个 ---
    end = content.find("---", 3)
    if end == -1:
        return {}, content

    yaml_text = content[3:end].strip()
    body = content[end + 3:]
    if body.startswith("\n"):
        body = body[1:]

    metadata = _simple_yaml_parse(yaml_text) if yaml_text else {}
    return metadata, body


# ---------------------------------------------------------------------------
# 3. Wikilink 提取
# ---------------------------------------------------------------------------

def extract_wikilinks(content: str) -> list[str]:
    """
    从 Markdown 内容中提取所有 wikilink 的目标名称。

    使用 WIKILINK_PATTERN 进行匹配，返回去重保序的链接目标列表。
    不会去除 .md 后缀。

    Args:
        content: Markdown 内容字符串。

    Returns:
        去重保序的 wikilink 目标名称列表。
    """
    seen: set[str] = set()
    result: list[str] = []
    for match in WIKILINK_PATTERN.finditer(content):
        target = match.group(1).strip()
        if target and target not in seen:
            seen.add(target)
            result.append(target)
    return result


# ---------------------------------------------------------------------------
# 4. 文件扫描
# ---------------------------------------------------------------------------

def scan_md_files(vault_path, *subdirs: str) -> list[Path]:
    """
    递归扫描指定目录下的 .md 文件。

    自动跳过 SKIP_DIRS 中定义的目录。支持传入多个子目录名称，
    仅在这些子目录范围内扫描。

    Args:
        vault_path: 知识库根目录路径（Path 或 str）。
        *subdirs: 可选的子目录名称，不传则扫描整个 vault_path。

    Returns:
        扫描到的 .md 文件路径列表（绝对路径）。
    """
    results: list[Path] = []

    vault_path = Path(vault_path) if not isinstance(vault_path, Path) else vault_path

    if subdirs:
        search_roots = [vault_path / sd for sd in subdirs]
    else:
        search_roots = [vault_path]

    for root in search_roots:
        if not root.is_dir():
            logger.warning("扫描路径不存在或非目录: %s", root)
            continue
        for file_path in root.rglob("*.md"):
            # 检查路径中的每个父目录是否在跳过列表中
            if any(part in SKIP_DIRS for part in file_path.parts):
                continue
            results.append(file_path)

    return results


# ---------------------------------------------------------------------------
# 5. 文件读取
# ---------------------------------------------------------------------------

def read_file(file_path: Path) -> str:
    """
    安全读取文件内容。

    捕获 OSError 和 UnicodeDecodeError，失败时记录 warning 日志并返回空字符串。

    Args:
        file_path: 文件路径（Path 对象）。

    Returns:
        文件内容字符串，读取失败时返回 ""。
    """
    try:
        return file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("读取文件失败 [%s]: %s", file_path, exc)
        return ""


# ---------------------------------------------------------------------------
# 6. YAML 生成与写入
# ---------------------------------------------------------------------------

def _dict_to_yaml(d: dict[str, Any], indent: int = 0) -> str:
    """
    将字典递归转换为 YAML 格式字符串。

    Args:
        d: 待转换的字典。
        indent: 当前缩进层级（空格数）。

    Returns:
        YAML 格式的字符串。
    """
    lines: list[str] = []
    prefix = " " * indent

    for key, value in d.items():
        if isinstance(value, dict):
            lines.append(f"{prefix}{key}:")
            lines.append(_dict_to_yaml(value, indent + 2))
        elif isinstance(value, list):
            lines.append(f"{prefix}{key}:")
            for item in value:
                lines.append(f"{prefix}  - {item}")
        elif isinstance(value, bool):
            lines.append(f"{prefix}{key}: {'true' if value else 'false'}")
        elif isinstance(value, (int, float)):
            lines.append(f"{prefix}{key}: {value}")
        else:
            # 字符串：包含特殊字符时用引号包裹
            str_val = str(value)
            if any(ch in str_val for ch in (":", "#", "{", "}", "[", "]", ",", "&", "*", "?", "|", "-", "<", ">", "=", "!", "%", "@", "`")):
                str_val = f'"{str_val}"'
            lines.append(f"{prefix}{key}: {str_val}")

    return "\n".join(lines)


def build_frontmatter(fmeta: dict[str, Any]) -> str:
    """
    将字典构建为完整的 YAML frontmatter 文本块。

    生成的文本包含 --- 分隔符，可直接拼接到文件开头。

    Args:
        fmeta: frontmatter 元数据字典。

    Returns:
        包含 --- 分隔符的 YAML frontmatter 字符串。
    """
    yaml_body = _dict_to_yaml(fmeta)
    return f"---\n{yaml_body}\n---\n"


def write_frontmatter(file_path: str, metadata: dict[str, Any], content: str) -> None:
    """
    将 metadata 和 content 写入文件。

    metadata 会被转换为 YAML frontmatter 格式，放置在文件开头。

    Args:
        file_path: 目标文件路径。
        metadata: 要写入的 frontmatter 元数据字典。
        content: 正文内容。
    """
    yaml_text = _dict_to_yaml(metadata)
    full_content = f"---\n{yaml_text}\n---\n{content}"
    try:
        # 确保父目录存在
        parent = os.path.dirname(file_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(full_content)
    except OSError as exc:
        logger.warning("写入文件失败 [%s]: %s", file_path, exc)


def update_file_frontmatter(file_path: str, updates: dict[str, Any]) -> bool:
    """
    读取文件、合并 frontmatter 更新后写回。

    如果文件没有 frontmatter，会新建一个。已有的键值对会被 updates 中的
    同名键覆盖，updates 中新增的键会被追加。

    Args:
        file_path: 目标文件路径。
        updates: 要合并的更新字典。

    Returns:
        更新成功返回 True，失败返回 False。
    """
    try:
        raw = Path(file_path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("读取文件失败 [%s]: %s", file_path, exc)
        return False

    metadata, body = parse_frontmatter(raw)
    metadata.update(updates)
    write_frontmatter(file_path, metadata, body)
    return True


# ---------------------------------------------------------------------------
# 7. 便利函数
# ---------------------------------------------------------------------------

def parse_frontmatter_file(file_path: str) -> tuple[dict[str, Any], str]:
    """
    读取文件并解析其 YAML frontmatter。

    这是 parse_frontmatter 的文件级便利封装，等价于
    excretion.py 中原来的 parse_frontmatter(file_path) 功能。

    Args:
        file_path: 文件路径字符串。

    Returns:
        二元组 (metadata, body)：
        - metadata: 解析后的 frontmatter 字典。
        - body: 去除 frontmatter 后的正文内容。
    """
    content = read_file(Path(file_path))
    return parse_frontmatter(content)
