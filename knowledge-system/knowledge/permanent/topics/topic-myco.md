---
id: topic-myco
title: "Myco：Agent-First 共生认知基质"
type: topic
created_at: 2026-04-15
updated_at: 2026-04-15
related:
  - "[[concept-cognitive-substrate]]"
  - "[[concept-biomimetic-metabolism]]"
  - "[[concept-knowledge-immune-system]]"
  - "[[concept-mycelial-knowledge-network]]"
  - "[[concept-non-parametric-evolution]]"
  - "[[concept-bitter-lesson]]"
  - "[[concept-symbiotic-cognition]]"
  - "[[concept-absorption-gating]]"
  - "[[topic-llm-knowledge-system]]"
  - "[[topic-knowledge-management]]"
sources:
  - "2026-04-15-myco-research-report-006"
  - "2026-04-15-myco-design-philosophy-007"
  - "2026-04-15-myco-github-readme-008"
---

## Thesis

Myco 是一个开源的 Agent-First 共生认知基质框架，其核心创新在于将生物学代谢概念引入 AI 知识管理——建立"发现→评估→萃取→整合→压缩→验证→淘汰"的七步自主代谢管道，配合 26 维免疫系统和菌丝知识网络，让知识系统像有机体一样自主运转。它不是存储工具、不是运行时、不是技能框架，而是满足生物学生命标准的认知基础设施。

## Main Structure

### 1. 问题定位：知识腐烂

AI 开发面临的核心问题不是缺乏工具，而是知识的加速腐烂：

- **存储型方案**（Notion、Obsidian）：只存不动，知识静默过时无人知晓
- **编译型方案**（Karpathy Wiki、Cursor Rules）：整理一次就结束，缺乏持续维护
- **记忆层**（Mem0、Zep）：提供记忆但不提供代谢和进化
- **共同缺陷**：都把知识当作"静态存储"而非"活的有机体"

### 2. 核心架构：四支柱 + 进化引擎

| 支柱 | 类比 | 职责 |
|------|------|------|
| 元协议层 | 操作系统 | MYCO.md 自动加载，定义行为边界 |
| 知识库层 | 长期记忆 | wiki/ + docs/，编译后的知识 |
| 经验层 | 肌肉记忆 | 操作叙事、失败路径、命名模式 |
| 时间线 | 生物钟 | log.md + _canon.yaml，单一信息源 |

进化引擎通过四个代谢阶段实现持续改进：摩擦感知（实时）→ 会话反思（每次结束）→ 里程碑回顾（Phase 转换）→ 跨项目蒸馏（项目结束）。

### 3. 关键机制

**仿生代谢管道**（[[concept-biomimetic-metabolism]]）：七步生命周期，核心是第七步"排泄"——没有排泄的知识系统是肿瘤。

**知识免疫系统**（[[concept-knowledge-immune-system]]）：26 维 Lint + Agent Review 双层防御，与 [[concept-inspection-over-repair]] 理念互补。

**菌丝知识网络**（[[concept-mycelial-knowledge-network]]）：219 节点 / 845 边，通过突触生成和跨层互联保障知识互联，与 [[concept-zettelkasten]] 双向链接理念一致但更进一步。

**非参数进化**（[[concept-non-parametric-evolution]]）：所有学习在有机体内（md/yaml），不触碰权重，与 [[concept-knowledge-compound]] 互补。

**吸收门控**（[[concept-absorption-gating]]）：四阶段流程防止"幻灵消化"，是 Bitter Lesson 的典型工程体现。

### 4. 理论基础

六大智慧源流：Karpathy LLM Wiki（索引分离）、Polanyi 隐性知识（经验层）、Argyris 双环学习（里程碑回顾）、Toyota PDCA（代谢循环）、Rich Sutton Bitter Lesson（工具提供结构 Agent 提供智能）、Voyager Skill Library（技能进化）。

### 5. 三条不可变宪法

1. **入口始终可达**：Agent 总能通过 MYCO.md 找到方向
2. **对人类透明**：纯文本 Markdown + YAML，可读可审计可编辑
3. **永恒进化**：系统自我进化包括规则本身，停滞即死

### 6. 工程实现

- Python 3.10+，唯一必要依赖 pyyaml，可选 mcp
- 19 个 MCP 工具，282 个测试，26 维 Lint
- 支持 9 个 AI 开发环境自动检测
- v0.3.1 已发布 PyPI，MIT 许可证

## Tensions

- **生物学隐喻的一致性 vs 过度工程化**：代谢、免疫、菌丝等术语对新手不友好，学习曲线陡峭
- **十三原则的热启动 vs 自主进化**：W1-W13 是引导还是天花板？目前仍是 open question
- **极简依赖 vs 功能完备**：唯一必要依赖 pyyaml，但概念体系复杂度极高
- **冷启动问题**：无摩擦历史时如何触发 absorb？v2.0 级 open problem
- **与现有知识系统的关系**：Myco 不是 [[concept-llm-knowledge-compiler]] 的替代，而是在其基础上增加了代谢、免疫和进化能力
- **社区与生态**：目前无外部贡献者，缺少多类型项目的实际应用案例

## Related

- [[concept-cognitive-substrate]] — 认知基质（核心定位）
- [[concept-biomimetic-metabolism]] — 仿生代谢管道（核心机制）
- [[concept-knowledge-immune-system]] — 知识免疫系统（健康保障）
- [[concept-mycelial-knowledge-network]] — 菌丝知识网络（互联机制）
- [[concept-non-parametric-evolution]] — 非参数进化（进化机制）
- [[concept-bitter-lesson]] — Bitter Lesson（理论基础）
- [[concept-symbiotic-cognition]] — 共生认知（协作模型）
- [[concept-absorption-gating]] — 吸收门控（质量保障）
- [[topic-llm-knowledge-system]] — LLM 知识系统设计（上游主题）
- [[topic-knowledge-management]] — 个人知识管理（相关主题）
