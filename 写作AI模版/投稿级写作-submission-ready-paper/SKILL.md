---
name: submission-ready-paper
description: Orchestrates a full submission-ready biomedical manuscript by chaining the 14 section-level writing skills with a number-traceability engine, a citation verification protocol, and seven quality gates. Use when the user asks to turn finished analysis results into a paper that can actually be submitted ("把我的结果写成论文", "出稿", "写一篇能投的稿", "生成投稿版"), or when a draft manuscript is complete but not yet submittable. Not for single-section rewrites — call the matching section skill directly for that.
license: MIT
author: local
---

# 投稿级论文写作调度

## 定位

这套流程不负责"再写一遍某一节"。它负责三件单节技能都不做的事：

1. **串联**——把引言逻辑、引言、方法、结果结构、结果、讨论、局限、标题摘要按依赖顺序接起来，每步都有出口条件。
2. **补缺**——补上 14 个技能都没有覆盖的三层：参考文献、数字溯源、组装导出。
3. **把关**——用七道质量门判定"这份稿能不能投"，而不是"读起来像不像论文"。

单节技能是"写手"，本技能是"责任编辑 + 生产调度"。

## 何时用 / 何时不用

**用**：已有分析结果（数字、表格、图），要交付一份能提交的稿。
**不用**：
- 只改某一段或某一节 → 直接加载对应单节技能
- 只有想法、没有数据 → `英文论文模板.md`（模板①）先搭骨架
- 只要中文期刊结构、不做数据整合 → `中国药房论文模板.md`（模板③）

## 输入契约

开工前逐项确认。**缺哪项就停在那一步，用 [TBD] 或【待补】占位并写进待补清单，不得自行补全。**

| 项 | 必需 | 缺失时的处理 |
|---|---|---|
| 研究类型（RCT / 队列 / 横断面 / 计算分析 / 病例系列） | 是 | 先问，不能猜；决定报告规范 |
| 核心数字（样本量、效应量、P 值、置信区间） | 是 | 停在 Step 4，列缺数清单 |
| 图表文件（路径 + 每张图表达什么） | 是 | 停在 Step 4，不出图注 |
| 参考文献（用户提供，或授权检索） | 是 | 停在 Step 7，**不得虚构** |
| 目标期刊 / 语言 | 是 | 先跑 `target-journal-matcher` |
| 作者、单位、基金、利益冲突 | 是 | 占位，投稿前必须替换 |
| 伦理批号 / 注册号 | 视研究类型 | 占位并标红 |

**三类信息必须由作者判断，技能不得代劳**：研究缺口是什么、机制怎么解释、局限有哪些。技能可以组织措辞，但不能替你决定。

## 九步流水线

每步都要过出口条件才能进下一步。跳步就等于把风险往后推。

### Step 0　盘点与追问
列出：已有数据、已有图表、已有文献、缺失项。产出 `00_gap_list.md`。
按各技能的 clarification-first 规则，**先问再写**；一次问完，不要边写边问。

出口：缺口清单里的每一项都有明确归属（作者补 / 检索补 / 接受为局限）。

### Step 1　定骨架
按研究类型选报告规范（CONSORT / STROBE / PRISMA / TRIPOD），按目标期刊选章节顺序。
中文投《中国药房》→ 模板③ 的结构：资料与方法 → 结果 → 讨论 → 局限性 → 结论。
出口：章节清单 + 目标字数 + 图表数量上限。

### Step 2　引言
`introduction-logic-builder` → 先出逻辑报告，确认"背景—缺口—目的"成立 → `introduction-section-writer` 成文。
出口：每一段只承担一个功能；缺口陈述不与本文目的重复；不出现本文结果。

### Step 3　方法
`methods-section-writer`。按规范逐项对照，写清可复现参数（版本号、阈值、随机种子）。
出口：第三方按此节能复现；与结果节的每一个数字都对得上。

### Step 4　结果
`results-section-structurer` 先排层级 → `results-section-writer` 成文。
出口：只报观测不解释；每个图表都在正文被引用且只被解释一次；数字全部来自数据文件。

### Step 5　讨论与局限
`discussion-composer` 六段式 → `study-limitations-drafter` 单独写局限。
出口：不引入结果节没有的新数据；与既往研究的异同有出处；局限与"研究能主张什么"一致。

### Step 6　标题与摘要
`title-and-abstract-optimizer`。摘要必须与正文完全一致，不得出现正文没有的数字或结论。
出口：摘要中每个数字都能在正文找到；结论句不超出证据层级。

### Step 7　文献
按 `references/citation-protocol.md` 执行：检索 → 核对 → 插入 → 反向校验。
`reference-integrity-checker` 逐条查"这条引用是否真的支撑这句话"。
出口：每条事实性陈述有引用或明确标注为本文数据；无二手转引；无"据报道"式模糊引用。

### Step 8　合规
`reporting-guideline-compliance-checker`。逐条打勾，缺项要么补，要么写进局限。
出口：清单无"严重"级缺项。

### Step 9　组装与校验
交给写作引擎（模板②）：

```powershell
cd E:\learning-track\网络药理学\pipeline
python run_pipeline.py --summary <summary.json> --outdir <outdir> ^
  --disease <疾病> --figdir <figures> --inputs <inputs.json> --compile all
```

正文按节放 `sections_zh/*.tex`（或英文 `sections_en`），数字进 `inputs.json` 的 `numbers` 白名单。
出口：`validation_report.md` 显示 **0 error / 0 warning**，且无 `[TBD]` 残留。

## 三条铁律

1. **数字只能来自数据文件。** 正文出现的每个数值必须能在 `results.json`、表格 CSV 或统计输出里定位。对不上就改成 `[TBD]`，不要"大概差不多"。
2. **文献只能来自真实检索或用户提供。** 每条必须有可核验的标题、期刊、年份，最好有 DOI。宁可少引，不可编引。
3. **结论不得越过证据层级。** 计算预测 ≠ 体外实验 ≠ 动物实验 ≠ 人体因果。措辞按层级降级：提示 / 支持 / 与……一致 / 证实（仅限有因果设计时）。

## 七道质量门

详见 `references/quality-gates.md`。全部通过才叫"能投"；任何一门未过，产物只能叫"草稿"。

| 门 | 判据 |
|---|---|
| G1 数字 | 校验 0 error / 0 warning，无未溯源数值 |
| G2 文献 | 无虚构；每条引用支撑对应陈述；正文引用与文后列表一一对应 |
| G3 图表 | 每图每表都在正文被引用；编号连续；图注可独立读懂 |
| G4 结构 | 章节齐全；摘要与正文一致；字数符合期刊 |
| G5 合规 | 报告规范无严重缺项；伦理/注册/数据可得性已声明 |
| G6 语言 | 术语一致；时态符合章节惯例；无中式英语（英文稿） |
| G7 边界 | 无过度声称；局限覆盖主要威胁；结论与证据层级匹配 |

## 输出物

```
00_gap_list.md          缺口与待补清单
manuscript.md / .tex    正文
manuscript.docx / .pdf  交付件
references.bib          参考文献
validation_report.md    数字/占位/图片校验
submission_checklist.md 七道质量门逐项结论
```

## 降级规则

- **缺文献** → 停在 G2，交付"待补文献清单"（每条形如：陈述 → 需支撑的论点 → 建议检索式），明确告知不可投。
- **缺图** → 停在 G3，结果节只保留表格，并在局限说明。
- **期刊未定** → 先选刊再定格式，避免按 A 刊写完改投 B 刊重排。
- **数据本身有问题**（如组间基线不平衡） → 回到 Step 0，不靠写作修补。

## 反模式（出现即判不合格）

- 用"有研究表明""据报道"代替具体引用
- 把校正后 q 值写成 P 值，或反之
- 摘要里出现正文没有的数字或结论
- 讨论里出现结果节没有的机制结论
- 图表编号与正文引用不一致（图 3 实际是第二张图）
- 把"计算预测"写成"证实"
- 参考文献列表里有条目但正文从未引用

## 本机资产

| 资产 | 路径 |
|---|---|
| 写作引擎（模板②） | `E:\learning-track\写作AI模版\writing_engine\` |
| 网药出稿流水线 | `E:\learning-track\网络药理学\pipeline\` |
| 期刊定向结构（模板③） | `E:\learning-track\写作AI模版\中国药房论文模板.md` |
| 14 个单节技能 | `C:\Users\yang\.config\opencode\skills\`（归档见 `写作AI模版\英文写技巧-AIPOCH-writing-skills\`） |

无 LaTeX 引擎时，PDF 由 Word COM 从 docx 导出。
