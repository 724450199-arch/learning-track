# 投稿前检查清单

> 依据：`submission-ready-paper` 七道质量门
> 稿件：`manuscript.pdf`（14 页 / 7 图 / 2 表 / 17 条参考文献）
> 检查日期：2026-12-06

## 总判定：**条件性可投**（内容层已达标，缺作者端声明）

| 门 | 结论 | 依据 |
|---|---|---|
| G1 数字 | ✅ 通过 | `validation_report.md`：0 error / 0 warning；`−33.6` 已修 |
| G2 文献 | ✅ 通过 | 17 条参考文献，PMID/DOI 齐全；19 处正文引用；逐条核对方向一致 |
| G3 图表 | ✅ 通过 | 图 1–7、表 1–2 全部被正文引用，编号连续，7 图嵌入 |
| G4 结构 | ⚠️ 部分 | 中英文摘要齐全（目的/方法/结果/结论/关键词 + OBJECTIVE…KEYWORDS）；**缺伦理、数据可得性、作者贡献声明** |
| G5 合规 | ⚠️ 未跑 | 建议按 STROBE 计算性研究变体自查，尚未执行 |
| G6 语言 | ✅ 通过 | 中英文术语一致（PCSK9/LDLR/ASGPR/PPI）；ΔG、Tm 符号统一 |
| G7 边界 | ✅ 通过 | 无“首次/证实/证明”；结论明确“属假设生成性质，尚需实验验证” |

---

## G2 文献核对记录

全部经 PubMed E-utilities 检索，元数据（作者/期刊/年/卷期页/DOI/PMID）来自 esummary，未手工转录。

| 引用键 | PMID | 支撑的陈述 | 方向 |
|---|---|---|---|
| mach2020esc | 31504418 | LDL-C 为 ASCVD 主要可控危险因素 | 支持 |
| cheeley2022nla | 35718660 | 他汀不耐受与残余风险 | 支持 |
| maxwell2005pcsk9 | 15677715 | PCSK9 促进 LDLR 降解 | 支持（机制原始研究） |
| ray2020orion | 32187462 | 英克司兰 Ⅲ 期疗效与给药频次 | 支持 |
| raal2020orion9 | 32197277 | 英克司兰用于 HeFH | 支持 |
| nair2014galnac | 25434769 | 三价 GalNAc 靶向肝细胞 | 支持（原始研究） |
| hopkins2008network | 18936753 | 网络药理学范式 | 支持 |
| li2013tcmnp | 23787177 | 中药网络药理学流程 | 支持 |
| szklarczyk2023string | 36370105 | STRING 数据库 | 方法学 |
| raudvere2019gprofiler | 31066453 | g:Profiler | 方法学 |
| eberhardt2021vina | 34278794 | AutoDock Vina 1.2 | 方法学 |
| lorenz2011vienna | 22115189 | 最近邻热力学 | 方法学 |
| pinero2020disgenet | 31680165 | DisGeNET | 方法学 |
| ochoa2023opentargets | 36399499 | Open Targets | 方法学 |
| shannon2003cytoscape | 14597658 | Cytoscape | 方法学 |
| tang2015cytonca | 25451770 | CytoNCA 拓扑指标 | 方法学 |
| oleary2016refseq | 26553804 | RefSeq 序列来源 | 方法学 |

**未采用**：综述类（Springer 2018 GalNAc 综述）— 已用原始研究 Nair 2014 替代。

---

## 剩余工作（作者端）

1. **补声明**：伦理（计算研究可声明“不涉及人体/动物”）、数据可得性（脚本与中间数据路径）、作者贡献、利益冲突
2. **作者信息**：`作者署名待定` → 真实姓名、单位、通信作者
3. **目标期刊**：未定则先跑 `target-journal-matcher`；投《中国药房》需按其模板调整参考文献格式（顺序编码制已符合）
4. **G5 合规**：交 `reporting-guideline-compliance-checker` 过一遍
5. 定稿前再跑一次 `reference-integrity-checker`

> 当前稿件的所有数字均可回溯至 `data/summary.json` 与 `paper_inputs/*.csv`；所有文献均可通过 PMID 复核。
