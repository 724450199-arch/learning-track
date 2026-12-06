# 投稿级写作（submission-ready-paper）

> 本地自建的**调度技能**，把 `英文写技巧-AIPOCH-writing-skills/` 里 14 个单节技能串成一条带质量门的流水线，并补上它们都不负责的三层：参考文献、数字溯源、组装导出。
>
> 不是 AIPOCH 官方技能；是我按本机资产（写作引擎、网药流水线、模板③）拼出来的工种。

## 它解决什么问题

14 个单节技能各自都很强，但单独用会停在三处：

| 断点 | 单节技能的表现 | 本技能怎么补 |
|---|---|---|
| 数字无处校验 | 只判断措辞对不对 | 交给写作引擎比对 `results.json`，要求 0 error / 0 warning |
| 参考文献 | 只能检查已给的引用，不能生成 | 内置检索—核对—插入—反查四步协议 |
| 组装导出 | 输出对话文本 | 走 `writing_engine` 出 md/tex/docx/pdf |

## 九个步骤

```
Step 0 盘点与追问 → 缺口清单
Step 1 定骨架     → 报告规范 + 章节 + 字数上限
Step 2 引言       → introduction-logic-builder → introduction-section-writer
Step 3 方法       → methods-section-writer
Step 4 结果       → results-section-structurer → results-section-writer
Step 5 讨论与局限 → discussion-composer → study-limitations-drafter
Step 6 标题摘要   → title-and-abstract-optimizer
Step 7 文献       → citation-protocol.md + reference-integrity-checker
Step 8 合规       → reporting-guideline-compliance-checker
Step 9 组装校验   → run_pipeline.py（0 error / 0 warning）
```

## 七道质量门

G1 数字 · G2 文献 · G3 图表 · G4 结构 · G5 合规 · G6 语言 · G7 边界

判据与检查命令见 `references/quality-gates.md`。**七门全过才叫"能投"，否则只能叫"草稿"。**

## 三条铁律

1. 数字只能来自数据文件
2. 文献只能来自真实检索或用户提供，逐条核对
3. 结论不得越过证据层级（计算 ≠ 体外 ≠ 动物 ≠ 人体因果）

## 安装位置

| 用途 | 路径 |
|---|---|
| OpenCode 实际加载 | `C:\Users\yang\.config\opencode\skills\submission-ready-paper\` |
| 归档副本（本目录） | `E:\learning-track\写作AI模版\投稿级写作-submission-ready-paper\` |

两份内容逐文件校验一致（SHA-256）。改这里不生效，需同步回 skills 目录。

## 调用方式

对话里说"把我的结果写成论文""出稿""写一篇能投的稿""生成投稿版"，或直接点名 `submission-ready-paper`。
