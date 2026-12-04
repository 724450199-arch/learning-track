# -*- coding: utf-8 -*-
"""生成「英克司兰网络药理学全流程报告（生物药适配版）」Markdown，供 pandoc 转 PDF。"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE = Path(r"E:\learning-track\网络药理学\英克司兰_核心分析")
DATA = BASE / "data"
DOCK = BASE / "docking"
OUT = BASE / "英克司兰_网络药理学全流程报告.md"

summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
hyb = json.loads((DATA / "sirna_hybridization.json").read_text(encoding="utf-8"))
dock = json.loads((DOCK / "dock_summary.json").read_text(encoding="utf-8"))

enr = pd.read_csv(DATA / "enrichment_results.csv")
nodes = pd.read_csv(DATA / "ppi_nodes.csv")
ot = pd.read_csv(DATA / "opentargets_disease_targets.csv")
dg = pd.read_csv(DATA / "disgenet_disease_targets.csv")


def md_table(df: pd.DataFrame, cols: dict) -> str:
    header = "| " + " | ".join(cols.values()) + " |"
    sep = "|" + "|".join(["------"] * len(cols)) + "|"
    rows = []
    for _, r in df.iterrows():
        vals = []
        for c in cols:
            v = r[c]
            if isinstance(v, float):
                if c in ("p_value",):
                    vals.append(f"{v:.2e}")
                elif c in ("gene_ratio",):
                    vals.append(f"{v:.2f}")
                elif c in ("min_dist", "distance"):
                    vals.append(f"{v:.2f}")
                else:
                    vals.append(f"{v:g}")
            else:
                vals.append(str(v))
        rows.append("| " + " | ".join(vals) + " |")
    return "\n".join([header, sep] + rows)


# 疾病靶点统计
ot_counts = ot.groupby("disease_cn").size().reset_index(name="n")
dg_counts = dg.groupby("disease").size().reset_index(name="n")

top_hubs = nodes.sort_values("degree", ascending=False).head(10).copy()
top_hubs["in_drug_side"] = top_hubs["in_drug_side"].map({True: "是", False: "否"})
top_hubs["in_disease"] = top_hubs["in_disease"].map({True: "是", False: "否"})

top_enr = enr.sort_values("p_value").head(10).copy()
top_enr["gene_ratio"] = top_enr["intersection_size"] / top_enr["query_size"]

poses = pd.DataFrame(dock["poses"])
contacts = pd.DataFrame(dock["contact_residues"])
hbonds = pd.DataFrame(dock["hbonds"])

intersection = summary["intersection_genes"]
best_aff = dock["best_affinity_kcal_mol"]

md = f"""# 英克司兰（Inclisiran）网络药理学全流程报告
## —— GalNAc 偶联 siRNA 的生物药适配版

> 分析日期：{summary['date']}　|　药物：英克司兰（Inclisiran, LEQVIO）
> 数据来源：FDA/EMA 审评资料、NCBI RefSeq、Open Targets、DisGeNET（Enrichr）、STRING、g:Profiler、RCSB PDB
> 可复现脚本：`scripts/run_analysis.py`、`scripts/analyze_sirna_hybridization.py`、`scripts/analyze_dock.py`

---

## 摘要

英克司兰是 **GalNAc 偶联的小干扰 RNA（siRNA）**，不是中药或小分子化合物。若直接套用经典网络药理学流程（TCMSP 成分筛选、SwissADME、SwissTargetPrediction、AutoDock Vina 小分子对接）会在方法学上产生错配。本报告按生物药特性对流程做了系统适配，并完成全部七个阶段：

| 阶段 | 经典流程 | 英克司兰适配做法 | 本报告状态 |
|---|---|---|---|
| 1 药物实体 | TCMSP 成分 + OB/DL + SwissADME | 确认 siRNA 双链序列、GalNAc、linker 与化学修饰 | ✅ 已完成 |
| 2 药物靶点 | SwissTargetPrediction | 直接确认已知靶点 **PCSK9** | ✅ 已完成 |
| 3 疾病靶点 | 疾病数据库 | Open Targets + DisGeNET | ✅ 已完成 |
| 4 交集 | 药物∩疾病 | PCSK9 及一阶互作 ∩ 疾病靶点 | ✅ 已完成 |
| 5 PPI | STRING | STRING（23 节点 / 145 边） | ✅ 已完成 |
| 6 富集 | GO/KEGG | g:Profiler（270 条显著） | ✅ 已完成 |
| 7 相互作用验证 | AutoDock Vina 小分子对接 | **siRNA–PCSK9 mRNA 杂交** + **GalNAc–ASGPR 对接** | ✅ 已完成 |

核心结论：疾病靶点 **{summary['disease_genes']}** 个，药物侧 **{summary['drug_side_genes']}** 个，交集 **{len(intersection)}** 个；富集高度集中在**胆固醇代谢**（KEGG Cholesterol metabolism，P = {enr.iloc[0]['p_value']:.2e}，12/20）；反义链与 PCSK9 mRNA **完全互补**（ΔG = {hyb['dg_antisense_mrna_kcal_mol']} kcal/mol）；GalNAc 与 ASGPR CRD 结合能 **{best_aff} kcal/mol**，位点与晶体 GAL 一致（2.93 Å）。

---

## 一、为什么需要适配

英克司兰（ALN-PCSSC / LEQVIO）由三部分组成：

1. **siRNA 双链**：21 nt 正义链 + 23 nt 反义链，反义链进入 RISC 后催化切割 PCSK9 mRNA；
2. **GalNAc 配体**：三价 N-乙酰半乳糖胺，经 **L96 linker** 偶联于正义链 3′ 端，与肝细胞 ASGPR 结合实现肝靶向；
3. **化学修饰**：大量 2′-F、2′-OMe、少量 2′-脱氧及硫代磷酸骨架，提高稳定性并促进 RISC 装载。

因此，药物侧不存在"小分子成分群"，也无法用 Lipinski/OB/DL 评价；其分子识别应拆成 **核酸杂交（siRNA–mRNA）** 与 **糖–凝集素识别（GalNAc–ASGPR）** 两个层面验证。

## 二、阶段 1：药物实体确认

| 项目 | 内容 |
|---|---|
| 药物 | Inclisiran（LEQVIO），GalNAc 偶联 siRNA |
| 正义链（passenger） | 21 nt：`{hyb['sense_strand_21nt']}`，3′ 端偶联三价 GalNAc（L96） |
| 反义链（guide） | 23 nt：`{hyb['antisense_strand_23nt']}`，3′ 端 2 nt 突出（AA） |
| 互补核心 | `{hyb['guide_complementary_region']}`（21 nt） |
| 种子区 | `{hyb['seed_region_nt2_8']}`（guide nt 2–8） |
| 化学修饰 | 2′-F、2′-OMe、2′-脱氧、硫代磷酸骨架 |
| 分子量 | 游离酸约 16,339.5 Da（钠盐约 17,284.8 Da） |

## 三、阶段 2：已知靶点确认

英克司兰的作用靶点是 **PCSK9**，无需 SwissTargetPrediction 预测。反义链与 PCSK9 mRNA 互补，RISC 切割后降低 PCSK9 蛋白，进而减少 LDLR 降解、增加肝细胞 LDL 摄取、降低血浆 LDL-C。

## 四、阶段 3：疾病靶点

以高胆固醇血症 / 家族性高胆固醇血症 / 动脉粥样硬化 / 冠状动脉疾病为疾病端，Open Targets 每病取 Top 200，并用 Enrichr DisGeNET 基因集补充，合并去重后共 **{summary['disease_genes']}** 个疾病相关靶点。

| 疾病（Open Targets） | 纳入靶点数 |
|---|---:|
{md_table(ot_counts, {"disease_cn": "疾病", "n": "纳入靶点数"})}

| DisGeNET 条目 | 基因数 |
|---|---:|
{md_table(dg_counts, {"disease": "疾病条目", "n": "基因数"})}

## 五、阶段 4：药物–疾病交集

药物侧靶点定义为 **PCSK9 + STRING 一阶互作蛋白**（confidence > 0.7），共 **{summary['drug_side_genes']}** 个；与疾病靶点取交集得到 **{len(intersection)}** 个核心靶点：

{", ".join("`" + g + "`" for g in intersection)}

![Venn](figures/fig1_venn.png)

## 六、阶段 5：PPI 网络

STRING PPI（confidence > 0.4）得到 **{summary['ppi_nodes']} 个节点、{summary['ppi_edges']} 条边**。按 Degree 排序的核心节点：

{md_table(top_hubs, {"gene": "基因", "degree": "Degree", "in_drug_side": "药物侧", "in_disease": "疾病侧"})}

![PPI](figures/fig2_ppi.png)

## 七、阶段 6：GO / KEGG 富集

g:Profiler 对交集靶点做 GO（BP/CC/MF）与 KEGG 富集，显著性阈值 P < 0.05，共 **{summary['enrichment_count']}** 条显著条目。Top 10：

{md_table(top_enr, {"source": "来源", "name": "条目", "p_value": "P 值", "intersection_size": "命中", "query_size": "输入", "gene_ratio": "Gene Ratio"})}

![Enrichment](figures/fig3_enrichment.png)

![DTP](figures/fig4_dtp.png)

## 八、阶段 7：相互作用验证

### 8.1 siRNA–PCSK9 mRNA 杂交

将英克司兰反义链与 PCSK9 mRNA（RefSeq **NM_174936.4**，{hyb['mrna_length_nt']} nt）做序列比对与双链热力学计算：

| 指标 | 结果 |
|---|---|
| 靶位点 | mRNA **{hyb['target_site_1based']}–{hyb['target_site_1based'] + len(hyb['target_sequence_mrna']) - 1} nt**（3′ UTR） |
| 匹配方式 | 反义链 21 nt 互补核心与靶序列**完全互补**（perfect match） |
| 靶序列（mRNA 5′→3′） | `{hyb['target_sequence_mrna']}` |
| GC 含量 | {hyb['gc_percent_guide']}% |
| 双链 ΔG | **{hyb['dg_antisense_mrna_kcal_mol']} kcal/mol**（ViennaRNA duplexfold） |
| Tm（最近邻） | {hyb['tm_nn_C']} °C |

结论：反义链在 PCSK9 mRNA 3′ UTR 上存在**唯一完全互补位点**，双链自由能很低，序列层面支持其 RISC 介导的催化切割。

![siRNA 杂交](figures/fig8_sirna_hybridization.png)

### 8.2 GalNAc–ASGPR 分子对接

英克司兰中唯一适合小分子对接的部分是 **GalNAc**，受体为 **ASGPR 碳水化合物识别域（CRD）**。

| 项目 | 内容 |
|---|---|
| 受体 | ASGPR CRD，PDB **5JPV** 链 A（晶体 GAL 位点） |
| 配体 | GalNAc（N-乙酰-D-半乳糖胺，CCD: **NGA**） |
| 对接盒 | 中心 (15.6, 10.53, −4.14)，22×22×22 Å |
| 引擎 | AutoDock Vina 1.2.5（exhaustiveness 16, num_modes 9, seed 42） |
| 最佳结合能 | **{best_aff} kcal/mol** |
| 位点验证 | 与晶体 GAL 中心距离 **{dock['center_distance_to_crystal_GAL_A']:.2f} Å** |
| 氢键 | **{len(hbonds)} 个** |

9 个结合构象：

{md_table(poses, {"pose": "构象", "affinity_kcal_mol": "结合能 (kcal/mol)", "rmsd_lb": "RMSD l.b. (Å)", "rmsd_ub": "RMSD u.b. (Å)"})}

关键接触残基（4 Å 内）：

{md_table(contacts[['resname', 'resi', 'min_dist', 'ligand_atom']], {"resname": "残基", "resi": "编号", "min_dist": "最小距离 (Å)", "ligand_atom": "配体原子"})}

![对接亲和力](figures/fig5_dock_affinity.png)

![GalNAc 结构](figures/fig6_ligand_2d.png)

![结合口袋](figures/fig7_dock_pocket.png)

**解读**：最佳构象落入 ASGPR CRD 经典糖结合口袋，接触残基（GLU252、ASN264、ASP241、GLN239、HIS256、ASP266、TRP243 等）均为已知糖识别残基，与晶体 GAL 位点仅差 2.93 Å，复现了天然结合模式。−5.83 kcal/mol 属于**糖–凝集素弱/中等结合**，不宜套用小分子“<−7 才优秀”的标准；英克司兰通过**三价 GalNAc 的多价效应**获得高亲和力，单点对接无法体现。

## 九、结论

1. **机制链条完整闭合**：药物实体（GalNAc-siRNA）→ 靶点（PCSK9）→ 疾病靶点（{summary['disease_genes']}）→ 交集（{len(intersection)}）→ PPI/富集（胆固醇代谢）→ 相互作用验证（杂交 + 对接），形成从序列到网络再到结构的完整证据链。
2. **网络层面高度聚焦胆固醇代谢**：KEGG Cholesterol metabolism 富集最显著（P = {enr.iloc[0]['p_value']:.2e}，12/20）；PPI 核心为 PCSK9、LDLR、APOE、APOB、HMGCR、CETP，覆盖“PCSK9→LDLR→LDL-C”主轴。
3. **结构层面双重验证**：反义链与 PCSK9 mRNA 3′ UTR 完全互补（ΔG {hyb['dg_antisense_mrna_kcal_mol']} kcal/mol）；GalNAc 准确落入 ASGPR CRD 糖结合口袋。
4. **拓展方向**：交集提示 ANGPTL3、LPA、CETP、NPC1L1 等残余风险相关节点，可作为联合治疗研究候选。

## 十、局限性

- 疾病靶点与 PPI 依赖公共数据库，存在证据强度与文献偏倚；每种疾病仅取 Top 200。
- 杂交分析为序列/热力学层面，未模拟 RISC 装载、Ago2 切割动力学及细胞内二级结构。
- GalNAc–ASGPR 对接为**刚性单体**对接，未包含 Ca²⁺、配位水、侧链柔性与三价多价效应；Vina 对糖类参数化有限，绝对结合能仅供参考。
- 上述计算结论需细胞/动物实验验证（如 HepG2 PCSK9 mRNA、LDLR 蛋白、LDL 摄取；ASGPR 结合实验）。

## 十一、复现

```bash
python scripts/run_analysis.py              # 阶段 3–6
python scripts/analyze_sirna_hybridization.py  # 阶段 7-1 siRNA 杂交
python scripts/analyze_dock.py                # 阶段 7-2 对接结果分析
python scripts/make_full_report.py            # 生成本报告 Markdown
```

数据文件：`data/`（疾病靶点、交集、PPI、富集、杂交热力学）、`docking/`（构象、接触、氢键）、`raw/`（API 原始返回）、`figures/`（fig1–fig8）。
"""

OUT.write_text(md, encoding="utf-8")
print(f"written: {OUT} ({len(md)} chars)")
