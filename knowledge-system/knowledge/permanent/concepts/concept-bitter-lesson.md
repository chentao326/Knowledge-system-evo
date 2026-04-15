---
id: concept-bitter-lesson
title: "Bitter Lesson"
type: concept
created_at: 2026-04-15
updated_at: 2026-04-15
aliases:
  - Rich Sutton Bitter Lesson
  - 苦涩的教训
related:
  - "[[concept-non-parametric-evolution]]"
  - "[[concept-absorption-gating]]"
  - "[[concept-knowledge-immune-system]]"
sources:
  - "2026-04-15-myco-design-philosophy-007"
---

## Definition

Rich Sutton 提出的核心观点：手工编写的规则最终会被系统发现的规则替代。在知识系统设计中体现为——工具提供结构，Agent 提供智能；不试图把所有检查都硬编码，而是让 Agent 的智能补充机械的不足。

## Why It Matters

是 Myco 最重要的理论基础之一，指导了多个关键设计决策：吸收门控 Phase 2 由 Agent 自主判断、机械 Lint + Agent Review 双层免疫、进化引擎让系统自己发现更好的规则。

## Where It Appears

- 吸收门控：Phase 1/3/4 由工具处理结构，Phase 2 由 Agent 提供智能
- 免疫系统：机械层处理形式化规则，智能层处理需要理解力的规则
- 进化引擎：W1-W13 是合法的引导热启动，但每条都应被系统进化逐渐替代

## Notes

Myco 对 Bitter Lesson 的理解比原始论文更具体：不是"不用手工规则"，而是"手工规则是热启动，系统进化是目标"。
