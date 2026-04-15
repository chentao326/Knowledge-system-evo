---
id: concept-double-loop-learning
title: "双环学习"
type: concept
created_at: 2026-04-15
updated_at: 2026-04-15
aliases:
  - "Double-Loop Learning"
  - "双圈学习"
related:
  - "[[concept-compound-engineering]]"
  - "[[concept-non-parametric-evolution]]"
  - "[[concept-bitter-lesson]]"
sources:
  - "2026-04-15-myco-design-philosophy-007"
  - "2026-04-15-myco-research-report-006"
---

## Definition

双环学习（Double-Loop Learning）由 Chris Argyris 提出，指不仅修正行为（单环学习），更修正产生行为的底层规则和假设。在知识系统语境中，双环学习意味着不仅修正知识内容，还修正知识管理的流程和规则本身。

## Why It Matters

单环学习只解决表面问题——"这个知识过时了，更新它"。双环学习追问更深层的问题——"为什么我们的系统会让知识过时而无人知晓？如何让系统自身具备检测和修复的能力？"

Myco 的进化引擎是双环学习的工程实现：里程碑回顾（Milestone Retrospective）审查架构假设，而非仅审查项目内容（来源：[[2026-04-15-myco-design-philosophy-007]] §4.2）。

## Where It Appears

- Myco 进化引擎的四个代谢阶段（来源：[[2026-04-15-myco-research-report-006]] §4.1）
- Myco 设计哲学中的理论源流（来源：[[2026-04-15-myco-design-philosophy-007]] §6.1）
- 知识系统的巡检机制——巡检发现流程问题后修改流程本身

## Notes

- 与 [[concept-compound-engineering]] 的关系：复利工程要求持续改进，双环学习是持续改进的理论基础
- 与 [[concept-non-parametric-evolution]] 的关系：非参数进化是双环学习的工程实现方式
- 与 [[concept-bitter-lesson]] 的关系：Bitter Lesson 主张不硬编码智能，双环学习主张不固化规则
