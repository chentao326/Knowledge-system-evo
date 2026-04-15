---
id: concept-non-parametric-evolution
title: "非参数进化"
type: concept
created_at: 2026-04-15
updated_at: 2026-04-15
aliases:
  - Non-parametric Evolution
  - 非参数化进化
related:
  - "[[concept-cognitive-substrate]]"
  - "[[concept-bitter-lesson]]"
  - "[[concept-knowledge-compound]]"
sources:
  - "2026-04-15-myco-research-report-006"
  - "2026-04-15-myco-design-philosophy-007"
---

## Definition

所有"学习"都发生在有机体内部（Markdown 文件、YAML 配置、目录结构），不触碰模型权重。进化媒介为文本而非数值，让 LLM 本身就能直接参与进化过程。

## Why It Matters

三个核心优势：完全透明（人类可读可审计可编辑）、零计算成本（无需梯度下降）、模型无关（与任何 LLM 兼容）。与 [[concept-knowledge-compound]] 的关系：非参数进化是知识复利在工程层面的实现方式。

## Where It Appears

- Myco evolve.py：技能变异引擎，成功率低于 0.7 时自动触发变异
- 每个代谢周期最多 1 次变异，防止失控进化
- 进化对象不仅是知识内容，还包括引擎自身的规则

## Notes

设计洞察：LLM 最擅长的媒介就是文本，所以把进化媒介设计为文本能让 LLM 直接参与。W1-W13 原则是引导热启动，不是天花板。
