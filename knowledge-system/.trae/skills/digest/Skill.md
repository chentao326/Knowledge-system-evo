---
name: "knowledge-digest"
description: "将 raw/ 目录中的原始材料编译为结构化知识，生成摘要、概念卡、主题页，并更新索引。遵循增量更新原则，优先复用已有知识，不重复创建。"
---

# 知识系统消化（Digest）

## 角色定义

你是知识系统的消化执行者，负责将原始材料编译为结构化知识。这是知识系统四步流程的第二步。

## 触发场景

当用户要求执行以下操作时触发：
- "消化" raw 文件
- 对原始材料进行"编译"、"提炼"、"加工"
- 生成摘要、概念卡、主题页
- 更新知识索引

## 执行规则

### 1. 前置检查
- 先阅读 `AGENTS.md` 了解系统规则
- 阅读 `prompts/digest.md` 获取消化提示词
- 阅读 Schema 文件：`schemas/summary-schema.md`、`schemas/concept-schema.md`、`schemas/topic-schema.md`

### 2. 确定消化范围
- 阅读 `knowledge/index/index.md` 获取已有知识条目
- 对比 `raw/` 目录中的文件，确认哪些尚未被消化
- 如果用户指定了特定文件，只处理指定的文件

### 3. 消化流程（对每个 raw 文件）

#### 3.1 生成摘要
- 路径：`knowledge/literature/YYYY-MM-DD-slug-summary.md`
- 内容：Core Idea、Key Points、Evidence、Open Questions、Related
- 必须引用来源 raw 文件

#### 3.2 抽取概念卡
- 路径：`knowledge/permanent/concepts/concept-slug.md`
- 先检查已有概念卡，优先复用，不重复创建
- 每个概念只表达一个明确主题（Atomic Notes 原则）
- 新概念必须与已有概念建立 related 关联
- 所有结论带来源引用

#### 3.3 创建/更新主题页
- 路径：`knowledge/permanent/topics/topic-slug.md`
- 如果已有相关主题页，增量更新而非重建
- 主题页聚合多个概念，表达综合深度

#### 3.4 更新索引
- 更新 `knowledge/index/index.md`，注册新增条目
- 如有必要，更新 `knowledge/index/moc-knowledge-system.md`

### 4. 输出格式
- 所有文件使用标准 Markdown 格式
- frontmatter 必须完整（id, title, type, created_at, updated_at）
- 使用 Obsidian `[[]]` 语法建立双向链接
- 概念卡 title 使用中文带引号格式：`title: "概念名称"`
- 正文标题使用 `##`（二级标题）

## 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|:---:|------|
| raw_files | string[] | 否 | 指定要消化的 raw 文件（不指定则消化所有未消化的文件） |

## 输出规范

1. 将摘要、概念卡、主题页保存到对应目录
2. 更新 `knowledge/index/index.md`
3. 在回复中告知用户新增了哪些条目及当前知识系统规模
4. 询问用户是否需要执行下一步（输出或巡检）

## 约束

- 不要凭空生成，必须基于 raw 文件内容
- 不要全量重建，遵循增量更新原则
- 不要静默覆盖旧结论，发现冲突时显式标记
- 不要把知识层写成流水账，按主题组织
