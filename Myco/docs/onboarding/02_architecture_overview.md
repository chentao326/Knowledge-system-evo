# 四支柱架构详解

> Myco 由四个核心支柱支撑，每个支柱对应一个子系统。理解这四个支柱就能理解整个系统。

## 支柱 1：摄入（Ingestion）——"吃"

**做什么**：把一切 Agent 能指向的东西变成原始笔记。

**核心命令**：
- `myco eat "内容"` — 记录一条原始笔记
- `myco hunger` — 查看底物当前缺什么
- `myco sense "关键词"` — 搜索底物中的内容
- `myco forage` — 列出可摄入的文件

**最小可用循环**：
```bash
myco eat "今天决定使用 PostgreSQL 而非 MongoDB" --tags "decision,database"
myco eat "PostgreSQL 的 JSONB 类型可以替代 MongoDB 的文档存储" --tags "research,database"
```

## 支柱 2：消化（Digestion）——"煮"

**做什么**：把原始笔记加工成结构化、交叉引用的知识。

**核心命令**：
- `myco reflect` — 批量提升原始笔记为已消化
- `myco digest <note-id>` — 提升单条笔记
- `myco distill <slug>` — 从多条笔记中提炼教义

**最小可用循环**：
```bash
myco reflect              # 把所有 raw 笔记提升为 integrated
myco digest 2026-04-15_decision_database  # 提升指定笔记
```

## 支柱 3：循环（Circulation）——"连"

**做什么**：维护知识图谱的连接性，跨项目传播知识。

**核心命令**：
- `myco perfuse` — 检查图谱健康度
- `myco propagate --to <path>` — 发布到下游底物

**最小可用循环**：
```bash
myco perfuse              # 查看断链和孤立文件
myco perfuse --fix        # 自动修复可修复的问题
```

## 支柱 4：稳态（Homeostasis）——"防"

**做什么**：检测底物漂移，保持系统健康。

**核心命令**：
- `myco immune` — 运行 8 维 lint 检查
- `myco immune --fix` — 自动修复可修复的问题

**最小可用循环**：
```bash
myco immune               # 运行所有检查
myco immune --fix         # 自动修复
```

## 最小可用循环（端到端）

一个完整的 Myco 工作循环只需要四步：

```bash
# 1. 感知：底物缺什么？
myco hunger

# 2. 摄入：记录新知识
myco eat "今天学到的关键洞察" --tags "insight"

# 3. 消化：加工成结构化知识
myco reflect

# 4. 观察：检查健康度
myco perfuse
```

## 会话仪式

每个 Agent 会话有两个固定仪式：

**开始时**（自动触发）：
```bash
myco hunger --execute     # 感知饥饿 + 写入引导简报
```

**结束时**（自动触发）：
```bash
myco session-end          # 反思 + 免疫修复
```

## 底物文件结构

```
your-project/
├── _canon.yaml           # 单一事实来源（配置）
├── MYCO.md               # Agent 入口页
├── notes/
│   ├── raw/              # 原始笔记（刚吃进来的）
│   ├── integrated/       # 已消化笔记（结构化的）
│   └── distilled/        # 蒸馏产物（提炼的教义）
├── docs/
│   └── architecture/     # 架构文档（L0-L3）
└── .myco_state/          # 运行时状态
```
