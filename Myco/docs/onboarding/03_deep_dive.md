# 深度参考

> 本页是 Myco 深度学习的入口索引。每个链接指向官方架构文档。

## 五条根本宗旨（L0）

Myco 的身份由五条原则完全定义。所有规则、子系统、模块都是这五条的投影。

| # | 原则 | 含义 |
|---|------|------|
| 1 | Only For Agent（人类无感知） | 所有表面为 Agent 设计，不是给人看的 |
| 2 | 永恒吞噬 | 不设过滤，Agent 能指向什么就吃什么 |
| 3 | 永恒进化 | 底物自身形态可变，僵死即死亡 |
| 4 | 永恒迭代 | 没有最终版，integrated 是状态不是终点 |
| 5 | 万物互联 | 底物是连通图，孤儿是死组织 |

📄 完整文档：[`L0_VISION.md`](../architecture/L0_VISION.md)

## 七条硬契约（L1）

| 规则 | 名称 | 含义 |
|------|------|------|
| R1 | 会话启动仪式化 | 每次会话从 `hunger --execute` 开始 |
| R2 | 会话结束仪式化 | 每次会话以 `reflect` + `immune --fix` 结束 |
| R3 | 断言前先感知 | 对底物做事实声明前先调 `sense` |
| R4 | 洞察即时捕获 | 决策和洞察立刻 `eat`，不延迟 |
| R5 | 创建时交叉引用 | 新文件必须链接到相关文件 |
| R6 | 只写入允许的表面 | 写入路径必须在 `_canon.yaml` 中声明 |
| R7 | 自顶向下从属不可协商 | L0 > L1 > L2 > L3 > L4，冲突以上层为准 |

📄 完整文档：[`protocol.md`](../architecture/L1_CONTRACT/protocol.md)

## 子系统教义（L2）

| 子系统 | 教义文档 | 核心职责 |
|--------|----------|----------|
| Genesis | [`genesis.md`](../architecture/L2_DOCTRINE/genesis.md) | 底物诞生，一次性初始化 |
| Ingestion | [`ingestion.md`](../architecture/L2_DOCTRINE/ingestion.md) | 无过滤摄入，饥饿感知 |
| Digestion | [`digestion.md`](../architecture/L2_DOCTRINE/digestion.md) | raw→integrated→distilled 管道 |
| Circulation | [`circulation.md`](../architecture/L2_DOCTRINE/circulation.md) | 菌丝图谱维护，跨底物传播 |
| Homeostasis | [`homeostasis.md`](../architecture/L2_DOCTRINE/homeostasis.md) | 免疫检查，漂移检测 |

## 实现层（L3）

| 文档 | 内容 |
|------|------|
| [`command_manifest.md`](../architecture/L3_IMPLEMENTATION/command_manifest.md) | 命令清单（12 个动词） |
| [`package_map.md`](../architecture/L3_IMPLEMENTATION/package_map.md) | 代码包结构映射 |
| [`migration_strategy.md`](../architecture/L3_IMPLEMENTATION/migration_strategy.md) | v0.4.0 迁移策略 |

## 契约层（L1 细节）

| 文档 | 内容 |
|------|------|
| [`canon_schema.md`](../architecture/L1_CONTRACT/canon_schema.md) | _canon.yaml 结构规范 |
| [`exit_codes.md`](../architecture/L1_CONTRACT/exit_codes.md) | 退出码和严重度策略 |
| [`versioning.md`](../architecture/L1_CONTRACT/versioning.md) | 版本号管理契约 |
| [`protocol.md`](../architecture/L1_CONTRACT/protocol.md) | R1-R7 完整条文 |

## 严重度体系

```
CRITICAL (4) > HIGH (3) > MEDIUM (2) > LOW (1)
```

| 退出码 | 含义 |
|--------|------|
| 0 | 无问题 |
| 1 | 发现 HIGH 级问题 |
| 2 | 发现 CRITICAL 级问题 |
| ≥3 | 操作性错误（参数错误、I/O 错误等） |

## Lint 四大类别

| 类别 | 含义 | 典型维度 |
|------|------|----------|
| mechanical | 结构完整性 | M1, M2, M3 |
| shipped | 发布完整性 | SH1 |
| metabolic | 代谢健康 | MB1, MB2 |
| semantic | 语义正确性 | SE1, SE2 |
