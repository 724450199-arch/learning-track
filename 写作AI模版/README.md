# 写作AI模版

> 用途：用户说“写英文/中文文章、论文、出稿”时调用本目录。
> 更新：2026-12-06

本目录有三个模板，另有三套配套技能库。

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

## 配套　`faers-signal-mining/`

**本地自建的 FAERS 挖掘技能**，解决「换一个药就要改三处硬编码、再凭记忆重跑一遍」的问题。

| 阶段 | 脚本 | 关键判断 |
|---|---|---|
| 0 名称探测 | `probe_drug.py` | **硬门**：别名是否齐全、是否混入他药、报告数 ≥ 100 |
| 1 队列构建 | `make_cohort.py` | `--role` 无默认值，必须显式写 `PS` 或 `all` |
| 2 信号检测 | `signal.py` | ROR + PRR + BCPNN 三法，BH-FDR 校正 |
| 3 SOC 归类 | `soc.py` | MedDRA 主要 SOC，未匹配 PT 单列 |
| 4 临床特征 | `clinical.py` | 人口学、严重结局、TTO、病例上下文 |
| 5 敏感性分析 | 重跑 1–2 | 角色 / 活性对照 / 限定适应症 |
| 6 产物校验 | `figures.py` + `export_results.py` + `run_pipeline.py` | 自检 11 项，全 PASS 才交接 |

- **主库只读**：4 GB 的 `faers_all.duckdb` 从不写入，队列写在 `<workdir>/cohort.duckdb`，换药无需重建库
- **原流程不动**：`E:\learning-track\FAERS\*.py` 保持原样，本目录是独立实现
- **出口契约**：`results_faers.json`（meta / numbers / tables / figures），字段见 `references/output-contract.md`
- **回归**：英克司兰 `--role all` 与原 `output\` 逐 PT 对比，1215 行四格表差 0，信号集完全相同
- 说「挖一下 XX 的 FAERS 信号 / ROR 信号 / 做个 FAERS 的稿」即触发；挖掘完接 `submission-ready-paper` 出稿
- 实际加载路径 `C:\Users\yang\.config\opencode\skills\faers-signal-mining\`，本目录为归档副本

---

## 使用规则（给 AI）

1. 用户说“写文章/论文/出稿”：
   - 有结构化数据/结果 → **模板②**（`writing_engine`），数字进 `numbers` 白名单
   - 只有主题/要点/要润色 → **模板①**（`英文论文模板.md`）起草
   - 投《中国药房》或做 FAERS+网药 → **模板③**（`中国药房论文模板.md`）定结构，必要时接模板②出稿
   - 需要判断论证结构、改写某节、查报告合规或选刊 → 加载 `英文写技巧-AIPOCH-writing-skills` 中对应技能（清单见其 `INDEX.md`）
   - 要挖 FAERS 信号 → 加载 `faers-signal-mining`，产出 `results_faers.json` 后再走模板②或 `submission-ready-paper`
2. 不得虚构数值、文献、统计量；缺失写 `[TBD]`（中文写 `【待补】`）并列出待补清单。
3. 默认语言跟随用户要求；用户没说就按中文提问习惯出中文，投稿英文刊再出英文。
4. 术语保持领域规范（如 hub targets、enrichment analysis、molecular docking；中文用“报告比例失衡/首选语/系统器官分类”等规范译名）。

---

## 不在本目录

- `网络药理学/paper_generator/`：另一套独立工具，输入网药专用 `summary.json`，直接出中英文 md/docx，不走本目录的引擎与校验。
- 外部参考 [Technion-Kishony-lab/data-to-paper](https://github.com/Technion-Kishony-lab/data-to-paper)（MIT，NEJM AI）：从原始表格数据出发做“探索→假设→统计→写作”的完整流水线，仅作方法论参考，未引入本仓库。
