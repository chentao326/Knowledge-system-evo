---
id: concept-knowledge-immune-system
title: "知识免疫系统"
type: concept
created_at: 2026-04-15
updated_at: 2026-04-15
aliases:
  - Knowledge Immune System
  - 知识免疫
related:
  - "[[concept-biomimetic-metabolism]]"
  - "[[concept-cognitive-substrate]]"
  - "[[concept-inspection-over-repair]]"
sources:
  - "2026-04-15-myco-research-report-006"
  - "2026-04-15-myco-design-philosophy-007"
---

## Definition

知识免疫系统采用"机械 Lint + Agent Review"双层防御模式，自动检测和修复知识库中的异常。机械层覆盖 26 个维度（L0-L25）处理可形式化的规则，智能层由 Agent 提供语义判断。

## Why It Matters

解决了知识库健康维护的自动化问题。与 [[concept-inspection-over-repair]] 互补：巡检是定期审计，免疫是实时防御。没有免疫系统的知识库会随时间积累错误和过时信息。

## Where It Appears

- Myco 26 维 Lint：Canon Schema、Vision Anchor、Link Integrity、Absorption Gate、Phantom Digestion、Synaptogenesis、Interconnection 等
- Agent Review 4 项：语义一致性、概念漂移、缺口检测
- Bitter Lesson 体现：能自动检查的绝不用人工判断，需要智能判断的由 Agent 提供

## Notes

当前覆盖率：lint_coverage_confidence 0.85（26 维全绿 + 282 测试 + Agent Review）。
