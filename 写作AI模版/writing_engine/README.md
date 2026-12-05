# writing_engine — 论文写作引擎（从三个开源项目提炼）

把"实验做完之后"的写作环节独立出来：**results.json → 章节草稿 → 校验 → LaTeX/Word/PDF**。

来源与提取位置见 [`PROVENANCE.md`](PROVENANCE.md)。本目录是**独立重实现**（clean-room），未逐行复制上游代码；上游的许可与披露要求已在下文说明。

## 为什么是这三个项目

| 项目 | 写作环节文件 | 可复用的设计 |
|---|---|---|
| SakanaAI/AI-Scientist | `ai_scientist/perform_writeup.py`（24.7 KB） | 按章节填 LaTeX、引用轮次、chktex 修复循环、pdflatex×2+bibtex 编译 |
| SakanaAI/AI-Scientist-v2 | `ai_scientist/perform_writeup.py`（32.8 KB）、`perform_icbinb_writeup.py`（53.8 KB）、`perform_vlm_review.py` | 同上 + 图表/视觉复核、评审回路 |
| HKUDS/AI-Researcher | `paper_agent/`（abstract/introduction/methodology/experiments/related_work/conclusion_composing.py、`section_composer.py`、`tex_writer.py`、`writing.py`、`writing_fix.py`） | 分节 composer、结构迭代、写作检查清单、LaTeX 编译 |

共同骨架：**分节生成 → 引用/图表校验 → 编译修错 → 评审回改**。

## 目录

```
writing_engine/
  engine.py        # 编排：evidence → drafts → LLM(可选) → validate → assemble → compile
  evidence.py      # 读取 results.json，建立"可追溯数字"集合
  sections.py      # 确定性章节草稿（无 LLM 也能跑）
  llm.py           # OpenAI 兼容接口（stdlib，无依赖）
  latex.py         # LaTeX 组装、表格、图、转义
  md.py            # Markdown 组装（docx 由它生成，保留 Table 1./Figure 1. 编号）
  bib.py           # BibTeX 解析 + 按首次出现编号（md/docx/tex 三端统一）
  validate.py      # 数字/引用/图/占位符/过度断言/披露 校验
  templates/       # article.tex + results_template.json + refs.bib
  example/         # 演示数据与产物（DEMO，非真实结果）
```

## 用法

```powershell
cd E:\learning-track\写作AI模版\writing_engine

# 1) 纯模板模式（不需要 API key）
python engine.py --results example/results_demo.json --outdir example/out --compile docx --allow-tbd

# 2) LLM 模式（需要 OpenAI 兼容 key）
$env:OPENAI_API_KEY="..."
$env:OPENAI_BASE_URL="https://api.openai.com/v1"   # 可选
$env:OPENAI_MODEL="gpt-4o-mini"                     # 可选
python engine.py --results <results.json> --outdir out --backend openai --review --compile both

# 3) 绑定图片/参考文献
python engine.py --results <results.json> --figdir figures --bib refs.bib --outdir out
```

产物：
- `manuscript.tex`
- `manuscript.md`（`--compile md` 或 `all`，可直接编辑）
- `manuscript.docx`（有 pandoc 时）
- `manuscript.pdf`（有 xelatex/pdflatex 时）
- `validation_report.md`

## 空白模版（从这里开始）

```powershell
# templates/results_template.json 是空白可填的数据模版
python engine.py --results templates/results_template.json --outdir templates/out --compile all --allow-tbd
```

`--allow-tbd` 表示"这是草稿"，把 `[TBD]` 从 error 降为 warning，方便先看结构。

## results.json 约定
```json
{
  "meta": {"title": "...", "drug": "...", "disease": "...", "date": "..."},
  "numbers": {"compounds_total": 9, "drug_targets": 312, "intersection": 87},
  "text": {"context": "...", "gap": "...", "prior_work": "...", "mechanism_note": "..."},
  "findings": ["..."],
  "tables": [{"path": "data/table1.csv", "caption": "..."}]
}
```

规则：
- 正文出现的每个数字必须能在 `numbers`（或 results 任意数值字段）中找到；
- 引用键必须在 `refs.bib`；
- 图片必须存在；
- 缺事实写 `[TBD]`，**不允许编造**。

## 中文稿与实战配置

中文稿走同一引擎，不改代码，只改 `results.json`：

```json
{
  "meta": {
    "title": "中文标题",
    "author": "作者署名",
    "abstract_title": "摘要",
    "figure_label": "图",
    "table_label": "表",
    "disclosure_title": "利益冲突与致谢",
    "references_title": "参考文献",
    "section_titles": {
      "introduction": "引言",
      "related_work": "研究背景",
      "methods": "资料与方法",
      "results": "结果",
      "discussion": "讨论",
      "conclusion": "结论"
    }
  },
  "sections_dir": "path/to/sections_zh"
}
```

- `sections_dir`：正文放外部 `.tex`，按 `abstract/introduction/related_work/methods/results/discussion/conclusion` 命名，直接编辑，不经过确定性草稿
- `--author`：命令行覆盖 `meta.author`
- `--disclosure`：覆盖默认披露文本（中文稿用中文）

实战：`E:\learning-track\FAERS\paper\results_faers.json`（英）与 `results_faers_zh.json`（中），两版数字完全一致，均 0 error / 0 warning。

## 校验规则（validate.py）

| 检查 | 级别 | 说明 |
|---|---|---|
| 数字可追溯 | warning | 正文数字不在结果中（>10 才报，避免章节号噪声） |
| 引用存在 | error | `\cite{key}` 必须出现在 refs.bib |
| 图片存在 | error | `\includegraphics{...}` 文件必须存在 |
| 占位符残留 | error（`--allow-tbd` 时 warning） | `[TBD]`/TODO 等 |
| 过度断言 | warning | proves / cures / significantly 等 |
| 披露声明 | error | LLM 模式必须有 Disclosure |

## 许可与合规（重要）

- **AI-Scientist v1/v2**：使用自定义 *The AI Scientist Source Code License v1.0*。若分发其代码或其衍生作品，必须附带许可证，并在生成稿件中**显著披露内容由机器生成**。本引擎不复制其代码，但保留了"必须披露"的产品行为（LLM 模式自动加 Disclosure）。
- **HKUDS/AI-Researcher**：仓库**未提供 LICENSE 文件**，因此本引擎**未复制其任何代码**，仅借鉴"分节 composer + 结构迭代"的工作流思想。
- **data-to-paper**（参考，未在本次三家之内）：MIT，其 `request_latex.py` 与 `latex/` 的"数字可追溯"思想被借鉴。

> 结论：可以商用/自用的部分是 MIT 项目；AI-Scientist 系代码如需再分发，必须保留许可证与披露条款；HKUDS 代码不要直接拷贝。
