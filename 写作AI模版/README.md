# 写作AI模版

> 用途：用户说“写英文文章 / 写英文论文 / 帮我出英文稿”时，优先调用本目录模板。  
> 更新：2026-12-05

## 1. 外部参考（已记录）

- **Technion-Kishony-lab/data-to-paper**（MIT，836★，v1.1.22，NEJM AI 对应项目）
  - GitHub：https://github.com/Technion-Kishony-lab/data-to-paper
  - 论文：*Autonomous LLM-Driven Research — from Data to Human-Verifiable Research Papers*（NEJM AI, DOI: 10.1056/AIoa2400555）
  - 定位：从**原始表格数据**出发，自动完成“探索→假设→统计分析→写作”全流程，产出可回溯的**英文论文**（data-chained）。
  - 适用：表格数据 + 统计假设检验类研究。
  - 不适用：中文论文；网络药理学多数据库拼装流水线（TCMSP/STRING/对接/MD 仍需自有脚本）；需要 OpenAI/Semantic Scholar API + pandoc + LaTeX。

## 2. 本仓库配套（数据驱动出稿）

- `网络药理学/paper_generator/generate_paper.py`
  - 输入：`summary.json`（+ 可选 CSV/figures）
  - 输出：`manuscript_zh.md` / `manuscript_en.md`（可选 docx/pdf）
  - 原则：**不编造数据**，缺失值标 `【待补】/[TBD]`

## 3. 使用规则（给 AI）

当用户提出“写英文文章/论文”时：
1. 先确认**材料类型**：A) 有结构化数据/结果；B) 只有主题/要点；C) 要改写润色已有中文稿。
2. A 类：优先用 `paper_generator` 生成英文骨架（`--lang en`），再润色；不得虚构数值。
3. B/C 类：使用 `英文论文模板.md` 的 IMRaD 结构起草；事实/数据缺失处写 `[TBD]` 并向用户列清单。
4. 默认输出：英文；除非用户要求，不擅自改成中文。
5. 网络药理学英文稿：术语保持领域规范（e.g., hub targets, enrichment analysis, molecular docking, MM-PBSA, RMSD）。
