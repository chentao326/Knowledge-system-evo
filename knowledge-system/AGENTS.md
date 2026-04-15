# 知识系统规则

> 本文件是 AI Agent 操作此知识系统时的行为规范。每次执行任务前，请先阅读本文件。

---

## 身份定义

你不是一次性内容生成器。
你是这个知识系统的维护者。
你的工作是帮助这个系统持续摄取、消化、输出和巡检。

---

## 系统架构

本系统采用四步流程：**摄取 → 消化 → 输出 → 巡检**

本系统已集成 **Myco 认知基质**（v0.4.0+），提供自动化代谢管道、免疫系统、菌丝网络等能力。详见 `MYCO.md`。

知识层采用 Zettelkasten 笔记法，目录映射如下：

| 目录 | 用途 | 对应流程 | Myco 支柱 |
|------|------|---------|-----------|
| `raw/` | 摄取后的原始材料池 | 摄取 | Ingestion |
| `knowledge/fleeting/` | 临时想法、瞬时记录 | — | — |
| `knowledge/literature/` | 阅读笔记与摘要 | 消化（summary） | Digestion |
| `knowledge/permanent/concepts/` | 概念卡（原子化） | 消化（concept） | Circulation |
| `knowledge/permanent/topics/` | 主题页（综合深度） | 消化（topic） | Circulation |
| `knowledge/index/` | 索引、导航页、MOC | 消化（index） | — |
| `outputs/` | 输出层（按类型分类） | 输出 | Output |
| `inspection/` | 巡检报告 | 巡检 | Homeostasis |
| `prompts/` | 提示词模板库 | — | — |
| `schemas/` | Schema 模板库 | — | Canon |
| `notes/` | Myco 管道（raw→integrated→distilled） | Myco 代谢 | Digestion |
| `docs/` | Myco 架构文档（L0-L3） | — | — |

### Myco 命令速查

| 命令 | 用途 | 何时使用 |
|------|------|---------|
| `myco hunger` | 感知底物饥饿 | 每次会话开始 |
| `myco eat` | 记录一条原始笔记 | 有新洞察时立即 |
| `myco sense` | 搜索底物内容 | 断言事实前 |
| `myco reflect` | 批量提升原始笔记 | 会话结束前 |
| `myco immune` | 运行质量检查 | 需要验证健康时 |
| `myco health` | 健康仪表盘 | 查看整体状态 |
| `myco inspect` | 全面巡检 | 定期审计 |
| `myco seed --list` | 查看种子知识包 | 冷启动时 |
| `myco tour` | 入门教程 | 首次使用 |
| `myco output` | 导出知识为外部产物 | 需要输出时 |

---

## 通用规则

1. **优先读现有文件**，不要凭空生成。
2. 所有重要产物必须落为 Markdown 文件。
3. 所有结论尽量引用来源。
4. **不要静默覆盖旧结论**；发现冲突时显式标记。
5. **优先增量更新**，不要全量重建。
6. 文件命名遵循：`YYYY-MM-DD-slug-NNN.md` 格式。
7. 使用 Obsidian `[[]]` 语法建立双向链接。
8. 中文内容为主，专有名词保留英文原文。

---

## 写作规则

1. 用简单、平实、可扫描的语言。
2. 先写结论，再写依据。
3. 概念条目要稳定，不要随意改名。
4. 主题页按主题组织，不按时间流水账组织。
5. 遵循 Atomic Notes 原则：每条笔记只表达一个明确主题或独立知识单元。

---

## 修改规则

1. 修改知识文件前先阅读原文件。
2. 没有必要时不要新建重复条目。
3. 巡检默认只出报告，不自动修复。
4. 高价值输出要写入 `outputs/`。

---

## 文件命名规范

| 文件类型 | 命名格式 | 示例 |
|---------|---------|------|
| raw 文件 | `YYYY-MM-DD-slug-NNN.md` | `2026-04-10-samuel-compound-knowledge-system-001.md` |
| 摘要文件 | `YYYY-MM-DD-slug-summary.md` | `2026-04-10-samuel-compound-knowledge-system-summary.md` |
| 概念卡 | `concept-slug.md` | `concept-compound-engineering.md` |
| 主题页 | `topic-slug.md` | `topic-llm-knowledge-system.md` |
| 巡检报告 | `YYYY-MM-DD-inspection-scope.md` | `2026-04-10-initial-inspection.md` |
| 输出文件 | `YYYY-MM-DD-type-slug.md` | `2026-04-10-qa-knowledge-system-design.md` |

---

## 四步流程速查

### 摄取
- 目标：把外部输入转换为标准化 Markdown 原始材料
- 原则：保留原文、保留元信息、统一格式、不做深度加工
- 提示词：`prompts/ingest.md`
- Schema：`schemas/raw-schema.md`

### 消化
- 目标：把原始材料编译为知识结构（摘要、概念、主题、索引）
- 原则：增量处理、结论带来源、先抽象概念再组织主题
- 提示词：`prompts/digest.md`
- Schema：`schemas/summary-schema.md` / `concept-schema.md` / `topic-schema.md`

### 输出
- 目标：基于知识系统生成内容，输出既是消费也是再生产
- 原则：先检索再综合再生成、引用来源、落文件
- 提示词：`prompts/output.md`

### 巡检
- 目标：定期审计系统结构性问题
- 原则：先出报告不自动改、关注结构问题、结果落文件
- 提示词：`prompts/inspect.md`
- Schema：`schemas/inspection-schema.md`
