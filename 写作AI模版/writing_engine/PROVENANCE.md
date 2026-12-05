# 来源与提取说明（PROVENANCE）

本目录的代码是**独立重实现**：阅读上游写作阶段后，按"证据→分节→校验→编译"重写，未逐行复制。下面记录每个上游项目的写作阶段位置、可复用点与许可约束，便于审计与合规。

## 1. SakanaAI/AI-Scientist

- 仓库：https://github.com/SakanaAI/AI-Scientist
- 写作阶段：`ai_scientist/perform_writeup.py`（24,688 bytes）
- 相关：`ai_scientist/perform_review.py`（18,975 bytes）、`templates/`（ICLR LaTeX 模板）、`fewshot_examples/`
- 提取的设计：
  - `perform_writeup()` 按 Abstract → Introduction → Background → Method → Experimental Setup → Results → Conclusion → Related Work 逐节填 `template.tex`
  - 引用轮次（`get_citation_aider_prompt`，Semantic Scholar 检索 + 只允许已有 bib 键）
  - `generate_latex()`：校验 cite 键、图是否存在、重复图/重复 section、`chktex` 修复循环
  - `compile_latex()`：`pdflatex` → `bibtex` → `pdflatex` ×2
- 许可：**The AI Scientist Source Code License v1.0 (Dec 2025)**，基于 Responsible AI Source Code License。
  - 分发需附完整许可证；
  - §3.2(e) 要求：生成/传播科学稿件必须**显著披露**其为机器生成或使用了 The AI Scientist；
  - 禁止用于监控、未标注的合成音视频、无人工监督的医学诊断等。
- 本引擎对应：`engine.py` 的分节循环 + `latex.py` 组装 + `validate.py` 校验；LLM 模式自动插入 Disclosure（对应 §3.2(e)）。

## 2. SakanaAI/AI-Scientist-v2

- 仓库：https://github.com/SakanaAI/AI-Scientist-v2
- 写作阶段：`ai_scientist/perform_writeup.py`（32,797 bytes）
- 相关：`perform_icbinb_writeup.py`（53,836 bytes）、`perform_llm_review.py`（18,108 bytes）、`perform_vlm_review.py`（20,403 bytes）、`perform_plotting.py`（12,856 bytes）
- 提取的设计：
  - 与 v1 相同的逐节写作 + 编译；
  - 增加 **LLM/VLM 评审回路**（评审意见→回改）与图表生成；
  - 页面影响检测（`detect_pages_before_impact`）用于控制篇幅。
- 许可：与 v1 相同的 *The AI Scientist Source Code License v1.0*。
- 本引擎对应：`--review` 单轮评审回改；`--figdir` 图表接入；未实现 VLM 评审（需多模态模型）。

## 3. HKUDS/AI-Researcher

- 仓库：https://github.com/HKUDS/AI-Researcher
- 写作阶段：`paper_agent/`
  - `abstract_composing.py`、`introduction_composing.py`、`methodology_composing_using_template.py`、`experiments_composing.py`、`related_work_composing_using_template.py`、`conclusion_composing.py`
  - `section_composer.py`（`SectionComposer` 抽象类：结构生成 `generate_or_revise_structure`、子节细化 `detailize_subsection`、写作检查 `final_writing_checklist`、合并 `fuse_subsections`）
  - `tex_writer.py`（`compile_latex_project`）、`writing.py`、`writing_fix.py`
- 提取的设计：
  - **分节 composer** 的对象化组织；
  - **结构迭代**（先结构后子节，再合并）；
  - **写作检查清单**（final checklist）；
  - 模板化写作（`writing_templates/` 按论文类型提供 abstract/introduction/... 模板）。
- 许可：仓库根目录**没有 LICENSE / COPYING 文件**（截至 2026-12-05 检索）。
  - 因此本引擎**未复制其代码、注释或模板文本**，只借鉴了"分节 composer + 结构迭代 + checklist"的公开工作流思想。
  - 若你计划再分发，建议先向作者确认许可。

## 4. 参考（不在本次三家内）

- `Technion-Kishony-lab/data-to-paper`（MIT）：`base_steps/request_latex.py`、`latex/`（`latex_doc.py`、`clean_latex.py`、`latex_to_pdf.py`、`tables.py`、`citataion_utils.py`）。
- 借鉴点：**data-chained** 思想——正文数字可追溯到生成它的数据/代码。本引擎用 `evidence.number_set()` + `validate.check_numbers()` 实现轻量版。

## 5. 本引擎的边界

- 不跑实验、不做统计分析、不检索文献；只消费 `results.json`。
- 不做"自动发现新结论"；只把已有结果写成可校验的稿件。
- 不做同行评审级别的质量保证；`validation_report.md` 是**规则检查**，不是学术评审。
- LLM 模式下模型仍可能改写事实；因此数字白名单 + 人工终审是必需环节。
