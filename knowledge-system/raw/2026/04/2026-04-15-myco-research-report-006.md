---
id: 2026-04-15-myco-research-report-006
title: "Myco 项目深度研究报告"
source_type: pdf
source_url: "https://github.com/Battam1111/Myco"
author: "Battam1111"
published_at: 2026-04-14
captured_at: 2026-04-15
content_type: article
status: complete
lifecycle_status: raw
tags:
  - "myco"
  - "ai-agent"
  - "knowledge-management"
  - "cognitive-substrate"
  - "biomimetics"
  - "mcp"
  - "self-evolving"
attachments:
  - "Myco_Research_Report.docx"
---

## Raw Content

**Myco 项目深度研究报告**

Agent-First 共生认知基质框架

*"Devour everything. Evolve forever. You just talk."*

项目地址：https://github.com/Battam1111/Myco

当前版本：v0.3.1 | 许可证：MIT

报告日期：2026-04-14

### 1. 执行摘要

Myco 是一个开源的 Agent-First 共生认知基质框架，由开发者 Battam1111 于 2026 年 4 月创建。它的核心理念是为 AI Agent 提供持久记忆、结构化知识和跨会话的自进化能力。与市面上其他知识管理工具不同，Myco 不仅仅是"存储"知识，而是建立了一套完整的"代谢---验证---压缩---淘汰"生物学代谢管道，让知识系统像有机体一样自主运转。

项目已发布至 PyPI（v0.3.1），支持 9 个主流 AI 开发环境，提供 19 个 MCP 工具、26 维 Lint 检查、282 个测试用例。核心特性包括：自主代谢管道、免疫系统、菌丝知识网络、技能自进化引擎等。当前处于 Beta 阶段，尚未进行 1.0 正式发布。

### 2. 项目概览

#### 2.1 基本信息

| **属性** | **详情** |
|---------|---------|
| 项目名称 | Myco |
| 仓库地址 | https://github.com/Battam1111/Myco |
| 当前版本 | v0.3.1 (PyPI 已发布) |
| 开源许可证 | MIT |
| 主要语言 | Python (99.4%) + Shell (0.6%) |
| 支持 Python 版本 | 3.10, 3.11, 3.12, 3.13 |
| 提交次数 | 265 commits |
| 开发状态 | Beta (Development Status 4) |
| 关键依赖 | pyyaml >= 5.0, mcp >= 1.0.0 (optional) |
| 构建系统 | hatchling |

#### 2.2 定位与愿景

Myco 的定位是"Agent-First 共生认知基质"，这四个词各自承重：

| **关键词** | **含义** |
|-----------|---------|
| Agent-First | Agent 是唯一操作者，人类只需自然语言提供方向 |
| Symbiotic | Agent 提供智能，Myco 提供记忆、代谢、免疫、进化，缺一不可 |
| Cognitive | 不只是存储，它代谢、验证、自我建模、进化规则本身 |
| Substrate | 满足全部 7 条生物学生命标准 + 4 项基质结构特征，自主运转不等触发 |

其核心愿景是解决 AI 开发中的"知识腐烂"问题：笔记不会自动检测过时、书签不会合并重复、AI 不记得上次的决策。Myco 让知识系统像生物体一样自主运转：自动摄取、消化、验证、压缩、淘汰过时知识。

### 3. 核心架构

#### 3.1 四支柱 + 进化引擎

| **层级** | **位置** | **功能** |
|---------|---------|---------|
| 支柱 1：元协议层 | MYCO.md, WORKFLOW.md | Agent 的"操作系统"，新会话自动加载，定义行为边界 |
| 支柱 2：知识库层 | wiki/*.md, docs/primordia/ | 编译后的知识 + 完整的推理记录 |
| 支柱 3：经验层 | operational_narratives | Polanyi 隐性知识编码，让 Agent 无需亲自踩坑 |
| 支柱 4：时间线 + 基础设施 | log.md, _canon.yaml | Append-only 时间线 + 规范值 SSoT |
| 进化引擎 (L-meta) | 跨层协调 | 摩擦感知 → 会话反思 → 里程碑回顾 → 跨项目蒸馏 |

#### 3.2 知识系统分层

| **层级** | **位置** | **加载方式** | **说明** |
|---------|---------|------------|---------|
| L1 索引 | MYCO.md | 自动加载 | 纯索引 + schema，agent-agnostic |
| L1.5 Wiki | wiki/*.md | 按需读取 | 结构化知识页（3 pages） |
| L2 Docs | docs/*.md + primordia/ | 按需读取 | 框架文档、辩论记录 |
| L3 Code | src/myco/ + scripts/ | 按需读取 | 包源码 + 工具脚本 |
| Timeline | log.md | 按需读取 | Append-only 时间线 |
| Canon | _canon.yaml | Lint 读取 | 规范值 Single Source of Truth |

#### 3.3 项目目录结构

| **目录/文件** | **用途** |
|-------------|---------|
| src/myco/ | 核心源码（29 个模块） |
| scripts/ | 工具脚本（计算指标等） |
| tests/ | 测试用例（282 个） |
| skills/ | 自进化技能文件 |
| wiki/ | 结构化知识页（identity, design-decisions, architecture-decisions） |
| docs/ | 框架文档 + primordia 决策记录 |
| forage/ | 外部知识觅食暂存区 |
| notes/ | 知识原子（生命周期感知） |
| assets/ | 品牌资产（logo 等） |
| .github/ | CI/CD 配置 |
| _canon.yaml | 规范值 SSoT |
| MYCO.md | 入口索引文件 |
| log.md | Append-only 时间线 |

### 4. 核心功能详解

#### 4.1 生物学代谢管道

七步代谢管道：

| **步骤** | **工具** | **说明** |
|---------|---------|---------|
| 1. 发现 | myco_eat | 捕获任何知识片段（代码、决策、bug 根因等） |
| 2. 评估 | myco_hunger | 自动检测知识缺口、过时知识、压缩机会 |
| 3. 萃取 | myco_digest | 四阶段吸收门控流程（Digest→Absorb→Seal→Verify） |
| 4. 整合 | myco_absorb | 将营养写入目标组织 + 交叉引用 |
| 5. 压缩 | myco_condense | 多条笔记合并为精炼知识 |
| 6. 验证 | myco_immune | 26 维 Lint + Agent Review 混合免疫 |
| 7. 淘汰 | myco_prune | 自动检测并排出过时死亡知识 |

#### 4.2 19 个 MCP 工具

| **类别** | **工具** | **触发条件** |
|---------|---------|------------|
| 反射层 | myco_pulse, myco_trace, myco_reflect, myco_immune | 会话启动/结束、任务完成后 |
| 消化层 | myco_eat, myco_digest, myco_observe, myco_hunger | 知识捕获、消化、查看 |
| 压缩管道 | myco_condense, myco_expand, myco_prune | 笔记合并、恢复、清理 |
| 外部代谢 | myco_absorb, myco_forage, myco_sense | 外部内容摄入、觅食、感知 |
| 结构智能 | myco_mycelium, myco_colony, myco_memory | 链接分析、缺口检测、会话记忆 |
| 进化引擎 | myco_evolve, myco_evolve_list | 技能自进化 |

#### 4.3 26 维 Lint 免疫系统

采用"机械 Lint + Agent Review"混合模式，覆盖 26 个维度（L0-L25），包括：

| **维度编号** | **名称** | **功能** |
|------------|---------|---------|
| L0 | Canon Schema | _canon.yaml 结构合规性检查 |
| L1 | Vision Anchor | 愿景文档存在性和完整性 |
| L4 | Entry Point | 入口文件规范性 |
| L9 | Boot Reflex | 启动反射弧检查 |
| L10 | Notes Schema | 知识原子 frontmatter 合规性 |
| L11 | Write Surface | 写入白名单执行 |
| L12 | Link Integrity | 内部链接完整性 |
| L13 | Craft Protocol | 决策辩论记录规范 |
| L15 | Craft Reflex | 决策辩论触发检查 |
| L18 | Compression | 压缩管道合规性 |
| L22 | Absorption Gate | 吸收门控验证 |
| L23 | Phantom Digestion | 幽灵消化检测 |
| L24 | Synaptogenesis | 突触生成健康度 |
| L25 | Interconnection | 跨层概念互联健康度 |

此外还包括 Agent Review 的 4 个项目（语义层面的检查），形成"机械 + 智能"双层免疫。

#### 4.4 菌丝知识网络

当前网络包含 219 个节点、845 条边，密度为 3.86，孤儿节点仅 1 个。提供：

- 链接分析：查询谁引用了某个文件，检测知识孤岛
- 突触生成（Synaptogenesis）：五层保障机制确保知识互联
- 跨层互联（Interconnection）：知识层、工程层、文档层三层概念一致性
- 结构性退化检测：密度下降 = 结构退化信号

#### 4.5 技能自进化引擎

evolve.py 实现了技能自进化：当某个技能的成功率低于阈值（0.7）时，系统自动触发变异。变异包括：变异提议、门控评分、约束检查。每个代谢周期最多允许 1 次变异，防止失控进化。进化的对象不仅是知识内容，还包括引擎自身的规则。

### 5. 技术实现细节

#### 5.1 技术栈

| **组件** | **技术选型** | **说明** |
|---------|------------|---------|
| 语言 | Python 3.10+ | 主要开发语言，99.4% 代码 |
| 构建系统 | hatchling | 现代 Python 打包工具 |
| 包管理 | pip + editable install | 支持就地可编辑安装 |
| 协议 | MCP (Model Context Protocol) | Agent 通信协议 |
| 核心依赖 | pyyaml >= 5.0 | 唯一必要依赖，极简依赖 |
| 可选依赖 | mcp >= 1.0.0 | MCP 服务器支持 |
| 测试 | pytest >= 7.0 + pytest-xdist | 282 个测试用例 |
| 数据格式 | Markdown + YAML frontmatter | 知识存储格式 |
| 全文搜索 | FTS5 (SQLite) | 会话记忆搜索 |

#### 5.2 安装与集成

```
git clone https://github.com/Battam1111/Myco.git
cd Myco && pip install -e ".[mcp]"
myco seed --auto-detect my-project
```

支持自动检测 9 个平台：Claude Code、Cowork、Cursor、VS Code、Codex、Cline、Continue、Zed、Windsurf。

#### 5.3 知识原子生命周期

| **状态** | **含义** | **转换条件** |
|---------|---------|------------|
| raw | 刚捕获的原始知识 | 通过 myco_digest 进入消化 |
| digesting | 正在被分析和吸收 | 提供吸收证明后转为 extracted/integrated |
| extracted | 已萃取核心洞见 | 需要 absorption_site + nutrient 门控 |
| integrated | 已整合到知识组织 | 终态，可被压缩或排出 |
| excreted | 已淘汰（过时/重复/错误） | 终态，包含排出理由 |

### 6. 理论基础

| **理论来源** | **在 Myco 中的体现** |
|------------|-------------------|
| Karpathy LLM Wiki | 索引与内容分离的知识组织方式 |
| Polanyi 隐性知识 | 经验层（Operational Narratives）编码隐性知识 |
| Argyris 双环学习 | Milestone Retrospective 实现架构层反思 |
| Toyota PDCA | 四个代谢阶段的持续改进循环 |
| Rich Sutton Bitter Lesson | 不把智能硬编码，建造随 agent 能力伸缩的脚手架 |
| Voyager Skill Library | 技能自进化引擎的灵感来源 |

Myco 的三条不可变宪法：

1. 入口始终可达（Entry point is always accessible）—— Agent 总能通过 MYCO.md 找到方向
2. 对人类透明（Transparent to humans）—— 每一片知识都是纯文本，可读、可审计、可编辑
3. 永恒进化（Perpetual evolution）—— 系统自我进化，包括进化规则本身；停滞即死

### 7. 开发状态与里程碑

#### 7.1 版本历史

| **版本** | **日期** | **关键事件** |
|---------|---------|------------|
| v0.1.0 | 2026-04-09 | 首个包，9 维 Lint，十三原则，消化系统运行 |
| v0.2.0 | 2026-04-11 | PyPI 发布，MCP 19 工具，23 维 Lint，122 测试 |
| Metamorphosis | 2026-04-12 | 最大单次进化：17 waves，evolve.py，进化引擎 |
| v0.3.0 | 2026-04-13 | 公开发布准备，三语言 README，9 平台支持 |
| v0.3.1 | 2026-04-13 | 修复 PyPI logo 渲染问题 |

#### 7.2 当前指标面板

| **指标** | **值** | **说明** |
|---------|-------|---------|
| v1_launch_progress | 0.65 | PyPI 已发布，剩余 README 对齐 + Show HN |
| three_channel_maturity | 0.65 | inbound + internal 通道就位，upstream 已废弃 |
| lint_coverage_confidence | 0.85 | 26 维全绿 + 282 测试 + Agent Review |
| compression_discipline | 0.65 | 首次真实排泄：19 notes excreted |
| identity_anchor_confidence | 0.70 | 8 条身份锚点稳定，缺外部确认 |
| mycelium_density | 3.86 | 219 nodes / 845 edges，结构健康 |
| graph_orphan_pressure | 0.00 | 仅 1 个孤儿节点，几乎零孤岛 |

#### 7.3 当前工作方向

| **方向** | **状态** | **关键能力** |
|---------|---------|------------|
| 代谢管道 | ✅ 基本完整 | eat/digest/condense/prune/absorb + hunger auto-execute |
| 主动觅食 | ✅ 已落地 | myco_colony gaps + inlet_ripe + forage manifest |
| 自我进化 | ✅ 框架就位 | evolve.py + auto-evolve config |
| 需求预判 | ✅ 已落地 | predict_knowledge_needs from session history |
| 冷启动 | ⏳ open problem | 无摩擦历史时如何触发 absorb？v2.0 级 |
| 结构性退化检测 | ⏳ open problem | graph orphans 在位，无可计算退化指标 |

### 8. 与市面方案对比

#### 8.1 定位差异

| **类别** | **代表产品** | **Myco 的差异** |
|---------|------------|---------------|
| 记忆层 | Mem0, Zep | Myco 不是记忆层，是完整的认知基质 |
| Agent 运行时 | Hermes, LangGraph | Myco 不是运行时，是基质（如 OS 与应用的关系） |
| 技能框架 | PUA, nuwa | Myco 不是技能框架，技能自进化只是其中一个器官 |
| 知识库 | Notion, Obsidian | 它们不会自动检测过时、不会自我进化 |

#### 8.2 核心差异对比

| **维度** | **存储型** | **编译型** | **Myco** |
|---------|----------|----------|---------|
| 摄入后 | 存在那里 | 整理一次 | 消化、验证、压缩、互联、淘汰 |
| 知识过时 | 无人注意 | 无人注意 | 自动检测、自动排出 |
| 知识增长 | 越来越臃肿 | 越来越过时 | 越来越精炼 |
| 新工具出现 | 手动切换 | 手动迁移 | 自动觅食最佳实践 |
| 时间维度 | 越来越乱 | 越来越旧 | 越来越智慧 |

### 9. 优势与不足

#### 9.1 核心优势

- 极简依赖：唯一必要依赖仅 pyyaml，可选 mcp，降低了安装和维护成本
- 生物学隐喻一致：代谢、免疫、菌丝、进化等概念贯穿始终，设计理念统一
- 非参数进化：所有学习都在有机体内（md/yaml/目录结构），不触碰模型权重
- 完善的免疫系统：26 维 Lint + Agent Review 双层保障，确保知识库健康
- 广泛平台支持：9 个 AI 开发环境自动检测，一键配置
- 可编辑安装：整个系统包括引擎本身都可以被用户修改和重写
- 丰富的理论基础：融合了多个学科的理论，设计有深度

#### 9.2 当前不足

- 学习曲线陡峭：概念体系复杂（生物学隐喻 + 26 维 Lint + 13 原则 + 19 工具），新用户上手难度高
- 尚未 1.0：仍处于 Beta 阶段，部分功能仍是 open problem（冷启动、结构性退化检测）
- 社区尚早：目前无外部贡献者，无已发布包，星标数未知
- 文档复杂度高：内部文档体系庞大（多层索引、craft 记录、各类协议），对新手不友好
- 过度工程化：部分概念和术语可能过于抽象，如"免疫系统""菌丝网络""代谢管道"等生物学术语
- 缺少实际用例：除了项目自身的 dogfood 验证外，缺少多个不同类型项目的实际应用案例

### 10. 总结与展望

Myco 是一个极具野心和深度的项目。它不是简单的知识库工具，而是试图重新定义 AI Agent 如何管理知识的基础设施。其核心创新在于将生物学代谢的概念引入知识管理，建立了一套自主运转的知识生命周期管理系统。

从开发节奏来看，项目在短短 5 天内完成了从 v0.1.0 到 v0.3.1 的快速迭代，265 次提交、282 个测试、26 维 Lint 的工程质量令人印象深刻。开发者对理论的深入理解和对工程质量的极致追求是这个项目的显著特点。

展望未来，Myco 面临的主要挑战包括：降低学习曲线、扩展社区、解决冷启动和结构性退化检测等 open problems、以及推动 1.0 正式发布。如果能够解决这些问题，Myco 有潜力成为 AI Agent 知识管理领域的一个独特而重要的工具。

## Capture Notes

- 完整性说明：完整。文档从 pandoc 转换，内容完整无缺失。
- 来源类型：用户上传文档（docx 格式），基于 GitHub 项目研究整理。
- 缺失说明：无。
