"""``myco tour`` — interactive getting-started tutorial.

Guides the user through the first complete eat→digest→hunger→observe
cycle with explanations at each step.

Governing doc: improvement proposal §2.1 (learning curve problem).
"""

from __future__ import annotations

from typing import Mapping

from myco.core.context import MycoContext, Result

__all__ = ["TOUR_STEPS", "run"]


#: The tour steps, each with a description and the command to run.
TOUR_STEPS: list[dict[str, str]] = [
    {
        "step": "1/4",
        "title": "感知饥饿",
        "description": (
            "首先，让 Myco 感知当前底物的状态。"
            "hunger 命令会分析底物缺少什么，并给出建议。"
        ),
        "command": "myco hunger",
        "what_happens": "Myco 扫描底物，报告契约漂移、原始笔记积压等状态。",
        "why_important": "每次会话都应从 hunger 开始（硬契约 R1），这是 Myco 的心跳。",
    },
    {
        "step": "2/4",
        "title": "摄入知识",
        "description": (
            "使用 eat 命令记录一条原始笔记。"
            "Myco 不设过滤——Agent 能指向的一切都是原料。"
        ),
        "command": 'myco eat "这是一条测试笔记，记录我对 Myco 的初步理解" --tags "tour,test"',
        "what_happens": "笔记被写入 notes/raw/ 目录，带有时间戳和标签。",
        "why_important": "即时捕获是硬契约 R4——延迟记录等于丢失知识。",
    },
    {
        "step": "3/4",
        "title": "消化知识",
        "description": (
            "使用 reflect 命令将原始笔记提升为结构化的已消化笔记。"
            "消化过程会验证交叉引用并更新 frontmatter。"
        ),
        "command": "myco reflect",
        "what_happens": "raw 笔记被移动到 notes/integrated/，状态更新为 integrated。",
        "why_important": "消化是代谢管道的核心——raw 只是原料，integrated 才是知识。",
    },
    {
        "step": "4/4",
        "title": "观察健康",
        "description": (
            "使用 perfuse 命令检查知识图谱的健康度。"
            "这会检测断链和孤立文件。"
        ),
        "command": "myco perfuse",
        "what_happens": "Myco 构建交叉引用图，报告连通性和异常。",
        "why_important": "万物互联是根本原则 5——图谱是 Agent 读取知识的方式。",
    },
]


def run(args: Mapping[str, object], *, ctx: MycoContext) -> Result:
    """Manifest handler for ``myco tour``.

    Returns the tour steps as a structured payload. The CLI or MCP
    surface formats this for the user.
    """
    substrate_id = ctx.substrate.canon.identity.get("substrate_id", "unknown")
    return Result(
        exit_code=0,
        payload={
            "welcome": (
                f"欢迎来到 Myco 交互式入门教程！\n"
                f"当前底物: {substrate_id}\n"
                f"本教程将引导你完成第一个完整的 "
                f"eat → digest → hunger → observe 循环。\n"
                f"每一步都附带解释：发生了什么、为什么重要、下一步是什么。"
            ),
            "steps": TOUR_STEPS,
            "next_steps": (
                "教程完成！接下来你可以：\n"
                "• 运行 `myco immune` 检查底物健康\n"
                "• 运行 `myco seed --list` 查看可用的种子知识包\n"
                "• 阅读 docs/onboarding/ 了解更多概念\n"
                "• 运行 `myco session-end` 结束会话"
            ),
        },
    )
