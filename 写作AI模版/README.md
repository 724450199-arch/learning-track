# 写作AI模版

> 用途：用户说“写英文/中文文章、论文、出稿”时调用本目录。
> 更新：2026-12-06

本目录有三个模板，另有一份写作技能库。

---

## 模板①　`英文论文模板.md`

**给人用的填空提纲**，不是代码。

- IMRaD 骨架：Title → Authors → Abstract → Introduction → Materials and Methods → Results → Discussion → Conclusion → Data/Code Availability → Conflicts of Interest
- 每节都是 `[TBD]`，照着填；缺失事实一律留 `[TBD]`，不编数据、不编文献
- 适合：手上只有主题、要点、零散结果的场合；或作为写作前的自查清单

---

## 模板②　`writing_engine/`

**给机器用的写作引擎**，主要基于以下三个仓库的写作脚本重实现：

| 来源 | 借鉴的部分 |
|---|---|
| [SakanaAI/AI-Scientist](https://github.com/SakanaAI/AI-Scientist) | 分节写作循环、引用键校验、`pdflatex→bibtex→pdflatex` 编译修错流程 |
| [SakanaAI/AI-Scientist-v2](https://github.com/SakanaAI/AI-Scientist-v2) | 同上 + LLM 评审回改、图表接入、页面控制 |
| [HKUDS/AI-Researcher](https://github.com/HKUDS/AI-Researcher) | 分节 composer 思路、结构迭代、写作 checklist |

**没有逐行复制**：AI-Scientist 为自定义许可（要求披露 AI 生成并附许可证），HKUDS 仓库无 LICENSE，故按 clean-room 方式重写，来源与许可写在 `writing_engine/PROVENANCE.md`。

### 流程

```
results.json  →  分节草稿 / 外部 .tex  →  可选 LLM 改写
              →  六类校验  →  LaTeX + Markdown 组装  →  docx / pdf
```

六类校验：数字可追溯、引用键存在、图片存在、占位符、过度断言、AI 披露。

### 用法

```powershell
cd writing_engine
python engine.py --results <results.json> --outdir <outdir> ^
  --bib <refs.bib> --compile all --allow-tbd ^
  [--author "..."] [--disclosure "..."]
```

`--compile` 取值：`md | docx | pdf | both | all`。本机无 LaTeX 引擎时 PDF 由 Word 导出。

### 内部组成（不是另外的模板）

| 文件 | 作用 |
|---|---|
| `templates/article.tex` | LaTeX 外壳：版式 + 章节顺序，可整体替换成目标期刊模板 |
| `templates/results_template.json` | 空白数据契约：meta / numbers / text / findings / tables / figures |
| `templates/refs.bib` | 空 BibTeX 壳 |
| `bib.py` | BibTeX 解析 + 按首次出现编号（md/docx/tex 三端统一带参考文献） |
| `validate.py` | 六类校验 |

中文稿同样走这个引擎：`meta` 里配 `abstract_title` / `figure_label` / `table_label` / `section_titles` / `disclosure_title` / `references_title`，正文放 `sections_zh/`。

### 现状

- 空白模板已跑通（`templates/out/`）
- 示例已跑通（`example/`）
- 实战：英克司兰 FAERS 中英文稿各一篇（`E:\learning-track\FAERS\paper\out`、`out_zh`），均 0 error / 0 warning

---

## 模板③　`中国药房论文模板.md`

**期刊定向模板**，面向《中国药房》药物警戒 / 智慧药学方向。

- 中文摘要（目的/方法/结果/结论/关键词）+ 对应英文摘要
- 章节：资料与方法（FAERS 挖掘 → 网络药理学与对接 → 多组学验证 → 统计）→ 结果 → 讨论 → 局限性 → 结论
- 内置审稿预埋句：偏倚说明、无湿实验边界、数据库局限、"缺少湿实验"回复模板
- 图表清单 + 参考文献格式 + 投稿栏目建议

**关键设计**：疾病靶点不以药物适应证检索，而用 **目标不良反应（PT）对应的病理状态** 检索——这是让 FAERS 信号与网络药理学真正咬合的一步。

与模板②配合：先用 `writing_engine` 出骨架（数字走 `numbers` 白名单），再用本模板的结构与措辞校对。`writing_engine` 里设 `meta.language: "zh"` 即输出中文分节。

---

## 配套　`英文写技巧-AIPOCH-writing-skills/`

**14 个生物医学写作 / 投稿技能**，来源 [aipoch/medical-research-skills](https://github.com/aipoch/medical-research-skills)，2026-12-06 安装。

| 分组 | 技能 |
|---|---|
| 正文写作（7） | `introduction-logic-builder`、`introduction-section-writer`、`methods-section-writer`、`results-section-structurer`、`results-section-writer`、`discussion-composer`、`title-and-abstract-optimizer` |
| 质量核查（3） | `reporting-guideline-compliance-checker`、`reference-integrity-checker`、`medical-english-precision-editor` |
| 投稿审稿（3） | `target-journal-matcher`、`peer-review`、`peer-review-response-drafter` |
| 边界写作（1） | `study-limitations-drafter` |

- 每技能 = `SKILL.md`（主指令）+ `references/`（细则）+ 可选 `scripts/`；共 104 个文件
- 详细说明、使用顺序、脚本运行方式见该目录 `INDEX.md`
- **注意**：本目录是归档副本，OpenCode 实际从 `C:\Users\yang\.config\opencode\skills\` 加载；改这里不生效，需同步回原目录

**与模板②的分工**：技能管论证、措辞、证据边界（判断层），模板② 管数字溯源、图表、格式、导出（确定性层）。

---

## 配套　`投稿级写作-submission-ready-paper/`

**本地自建的调度技能**，把上面 14 个单节技能串成一条能交付的流水线，并补上三者都不负责的部分：参考文献、数字溯源、组装导出。

- 九步：盘点 → 定骨架 → 引言 → 方法 → 结果 → 讨论/局限 → 标题摘要 → 文献 → 合规 → 组装校验
- 七道质量门：数字 / 文献 / 图表 / 结构 / 合规 / 语言 / 边界；**全过才叫「能投」**
- 三条铁律：数字只来自数据文件、文献只来自真实检索、结论不越证据层级
- 实际加载路径 `C:\Users\yang\.config\opencode\skills\submission-ready-paper\`，本目录为归档副本

说「出稿 / 写一篇能投的稿 / 生成投稿版」即触发。

---

## 使用规则（给 AI）

1. 用户说“写文章/论文/出稿”：
   - 有结构化数据/结果 → **模板②**（`writing_engine`），数字进 `numbers` 白名单
   - 只有主题/要点/要润色 → **模板①**（`英文论文模板.md`）起草
   - 投《中国药房》或做 FAERS+网药 → **模板③**（`中国药房论文模板.md`）定结构，必要时接模板②出稿
   - 需要判断论证结构、改写某节、查报告合规或选刊 → 加载 `英文写技巧-AIPOCH-writing-skills` 中对应技能（清单见其 `INDEX.md`）
2. 不得虚构数值、文献、统计量；缺失写 `[TBD]`（中文写 `【待补】`）并列出待补清单。
3. 默认语言跟随用户要求；用户没说就按中文提问习惯出中文，投稿英文刊再出英文。
4. 术语保持领域规范（如 hub targets、enrichment analysis、molecular docking；中文用“报告比例失衡/首选语/系统器官分类”等规范译名）。

---

## 不在本目录

- `网络药理学/paper_generator/`：另一套独立工具，输入网药专用 `summary.json`，直接出中英文 md/docx，不走本目录的引擎与校验。
- 外部参考 [Technion-Kishony-lab/data-to-paper](https://github.com/Technion-Kishony-lab/data-to-paper)（MIT，NEJM AI）：从原始表格数据出发做“探索→假设→统计→写作”的完整流水线，仅作方法论参考，未引入本仓库。
