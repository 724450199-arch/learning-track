#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_paper.py — 网络药理学中英文论文/报告生成骨架

把结构化 summary.json 渲染成中文/英文 Markdown 初稿。
设计目标：不编造数据；缺失值统一输出【待补】/[TBD]。

用法:
  python generate_paper.py --data example/summary.json --lang both --outdir example/out
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

TBD_ZH = "【待补】"
TBD_EN = "[TBD]"


def g(value: Any, lang: str, default: str | None = None) -> str:
    """Safe getter: never fabricate. Empty/None/TBD-like -> marker."""
    if value is None:
        return default if default is not None else (TBD_ZH if lang == "zh" else TBD_EN)
    if isinstance(value, (list, tuple)):
        if not value:
            return default if default is not None else (TBD_ZH if lang == "zh" else TBD_EN)
        return ", ".join(str(x) for x in value)
    s = str(value).strip()
    if s == "" or s.upper() == "TBD":
        return default if default is not None else (TBD_ZH if lang == "zh" else TBD_EN)
    return s


def g_list(value: Any) -> list:
    if isinstance(value, list):
        return value
    return []


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        rows = [[TBD_EN for _ in headers]]
    head = "| " + " | ".join(headers) + " |"
    sep = "|" + "|".join(["---"] * len(headers)) + "|"
    body = ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join([head, sep] + body)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def render_zh(d: dict) -> str:
    m = d.get("meta", {})
    src = d.get("sources", {})
    s01 = d.get("stage0_1_compounds", {})
    s2 = d.get("stage2_drug_targets", {})
    s3 = d.get("stage3_disease_targets", {})
    s4 = d.get("stage4_intersection", {})
    s5 = d.get("stage5_ppi", {})
    s6 = d.get("stage6_enrichment", {})
    s7 = d.get("stage7_docking", {})
    s8 = d.get("stage8_md", {})
    s9 = d.get("stage9_multiomics", {})
    concl = d.get("conclusions", {})
    lim = g_list(d.get("limitations"))

    # sources table
    src_rows = []
    for k, v in src.items():
        if isinstance(v, dict):
            src_rows.append([k, g(v.get("url"), "zh"), g(v.get("version"), "zh"), g(v.get("query_date"), "zh")])
    src_table = md_table(["数据库/工具", "URL", "版本/说明", "查询日期"], src_rows)

    hub_rows = []
    for h in g_list(s5.get("hub_top10")):
        if isinstance(h, dict):
            hub_rows.append([g(h.get("gene"), "zh"), g(h.get("degree"), "zh"), g(h.get("betweenness"), "zh"), g(h.get("closeness"), "zh")])
    hub_table = md_table(["基因", "Degree", "Betweenness", "Closeness"], hub_rows)

    dock_rows = []
    for r in g_list(s7.get("top_results")):
        if isinstance(r, dict):
            dock_rows.append([g(r.get("target"), "zh"), g(r.get("pdb"), "zh"), g(r.get("ligand"), "zh"), g(r.get("affinity_kcal_mol"), "zh"), g(r.get("key_residues"), "zh")])
    dock_table = md_table(["靶点", "PDB", "配体", "结合能(kcal/mol)", "关键残基"], dock_rows)

    kegg_rows = []
    for r in g_list(s6.get("kegg_top")):
        if isinstance(r, dict):
            kegg_rows.append([g(r.get("pathway"), "zh"), g(r.get("p_adjust"), "zh"), g(r.get("genes"), "zh")])
    kegg_table = md_table(["通路", "P.adjust", "基因"], kegg_rows)

    findings = g_list(concl.get("key_findings_zh")) or [TBD_ZH]
    lim_lines = "\n".join([f"- {x}" for x in lim]) if lim else f"- {TBD_ZH}"

    md = f"""# {g(m.get('title_zh'), 'zh', '网络药理学研究报告（中文稿）')}

> 日期：{g(m.get('date'), 'zh')}｜药物：{g(m.get('drug'), 'zh')}｜疾病：{g(m.get('disease'), 'zh')}  
> 模式：{g(m.get('drug_mode'), 'zh')}｜范围：{g(m.get('disease_scope'), 'zh')}  
> 说明：{g(m.get('author_note'), 'zh')}

---

## 摘要
**目的**：基于网络药理学（{'含分子动力学与多组学整合' if s8.get('enabled') or s9.get('enabled') else '标准流程'}）探讨 {g(m.get('drug'), 'zh')} 治疗 {g(m.get('disease'), 'zh')} 的潜在作用机制。  
**方法**：按阶段 0–{'9' if s9.get('enabled') else ('8' if s8.get('enabled') else '7')} 执行成分筛选、靶点预测、疾病靶点收集、交集与 PPI、富集分析、分子对接{'、分子动力学模拟' if s8.get('enabled') else ''}{'、多组学整合' if s9.get('enabled') else ''}。  
**结果**：活性成分 {g(s01.get('total'), 'zh')} 个；药物靶点 {g(s2.get('total'), 'zh')} 个；疾病靶点 {g(s3.get('total'), 'zh')} 个；交集靶点 {g(s4.get('count'), 'zh')} 个；PPI 节点 {g(s5.get('nodes'), 'zh')} / 边 {g(s5.get('edges'), 'zh')}。核心靶点与关键通路见正文。  
**结论**：{findings[0]}

**关键词**：{g(m.get('drug'), 'zh')}；{g(m.get('disease'), 'zh')}；网络药理学；分子对接{'；分子动力学；多组学' if s8.get('enabled') or s9.get('enabled') else ''}

---

## 1. 引言
{g(m.get('disease'), 'zh')} 的临床负担与未满足需求：{TBD_ZH}。  
{g(m.get('drug'), 'zh')} 的临床应用与已报道药理作用：{TBD_ZH}。  
本研究目的：通过网络药理学系统预测其潜在活性成分、核心靶点与通路，并用{'对接/MD/多组学' if s8.get('enabled') else '对接'}提供计算层面的支持，为后续实验验证提供线索。

## 2. 材料与方法

### 2.1 数据来源与版本
{src_table}

### 2.2 活性成分筛选（阶段 0–1）
- 成分来源：TCMSP / 文献 UPLC-MS / 对照品（以实际记录为准）。
- 筛选：OB≥30%、DL≥0.18（必要时放宽并注明）；SwissADME Lipinski；口服制剂补充 GI absorption 评估。
- 口服苷/苷元平行：A 全成分 = {g(s01.get('set_A_all'), 'zh')}；B 暴露成分 = {g(s01.get('set_B_exposed'), 'zh')}。
- 备注：{g(s01.get('note'), 'zh')}

### 2.3 药物靶点预测（阶段 2）
- 方法：{g(s2.get('method'), 'zh')}
- 结果：药物靶点 {g(s2.get('total'), 'zh')} 个。

### 2.4 疾病靶点收集（阶段 3）
- 检索词：{g(s3.get('keywords'), 'zh')}
- 合并去重后疾病靶点：{g(s3.get('total'), 'zh')} 个。

### 2.5 交集与 PPI（阶段 4–5）
- 交集靶点：{g(s4.get('count'), 'zh')} 个；基因：{g(s4.get('genes'), 'zh')}
- STRING 置信度：{g(s5.get('confidence'), 'zh')}；节点 {g(s5.get('nodes'), 'zh')}，边 {g(s5.get('edges'), 'zh')}。

**表 1. PPI 核心靶点（Top）**
{hub_table}

### 2.6 GO/KEGG 富集（阶段 6）
- GO-BP：{g(s6.get('go_bp_top'), 'zh')}
- GO-CC：{g(s6.get('go_cc_top'), 'zh')}
- GO-MF：{g(s6.get('go_mf_top'), 'zh')}

**表 2. KEGG 通路（Top）**
{kegg_table}

### 2.7 分子对接（阶段 7）
- 软件：{g(s7.get('software'), 'zh')}；参数：{g(s7.get('params'), 'zh')}
- 备注：{g(s7.get('note'), 'zh')}

**表 3. 分子对接结果（Top）**
{dock_table}
"""
    if s8.get("enabled"):
        md += f"""
### 2.8 分子动力学模拟（阶段 8）
- 体系：{g(s8.get('systems'), 'zh')}
- 力场/水模型：{g(s8.get('forcefield'), 'zh')}
- 时长/重复：{g(s8.get('duration_ns'), 'zh')} ns × {g(s8.get('replicates'), 'zh')}
- 指标：{g(s8.get('metrics'), 'zh')}
"""
    if s9.get("enabled"):
        tr = s9.get("transcriptome", {}) if isinstance(s9.get("transcriptome"), dict) else {}
        sc = s9.get("single_cell", {}) if isinstance(s9.get("single_cell"), dict) else {}
        ml = s9.get("ml", {}) if isinstance(s9.get("ml"), dict) else {}
        im = s9.get("immune", {}) if isinstance(s9.get("immune"), dict) else {}
        md += f"""
### 2.9 多组学整合（阶段 9）
- 转录组：{g(tr.get('dataset'), 'zh')}；阈值 {g(tr.get('deg_threshold'), 'zh')}；DEG 数 {g(tr.get('deg_count'), 'zh')}
- WGCNA：{g(s9.get('wgcna', {}).get('result') if isinstance(s9.get('wgcna'), dict) else s9.get('wgcna'), 'zh')}
- 机器学习：{g(ml.get('methods'), 'zh')}；核心基因 {g(ml.get('core_genes'), 'zh')}
- 免疫浸润：{g(im.get('method'), 'zh')}；结果 {g(im.get('finding'), 'zh')}
- 单细胞定位：{g(sc.get('dataset'), 'zh')}；结果 {g(sc.get('finding'), 'zh')}
"""

    md += f"""
## 3. 结果
### 3.1 活性成分与靶点
（此处插入成分表/靶点表；数据文件：{g(s01.get('table_csv'), 'zh')}）

### 3.2 交集靶点与 PPI 网络
（此处插入韦恩图、PPI 网络图；交集表：{g(s4.get('table_csv'), 'zh', 'data/targets_intersection.csv')}）

### 3.3 富集分析
（此处插入 GO/KEGG 气泡图与条形图；富集表：{g(s6.get('table_csv'), 'zh')}）

### 3.4 分子对接
（此处插入结合能热图/2D-3D 相互作用图；对接表：{g(s7.get('table_csv'), 'zh')}）
"""
    if s8.get("enabled"):
        md += f"""
### 3.5 分子动力学
（此处插入 RMSD/RMSF/Rg/氢键/MM-PBSA 图）  
结果摘要：{g(s8.get('result_summary'), 'zh')}
"""
    if s9.get("enabled"):
        md += """
### 3.6 多组学整合
（此处插入火山图、WGCNA 模块-性状热图、ROC、免疫浸润图、单细胞 UMAP/小提琴图）
"""

    md += f"""
## 4. 讨论
- 核心发现：{'; '.join(findings)}
- 机制解释（与文献对照）：{TBD_ZH}
- 与已报道药理作用的一致性/差异：{TBD_ZH}
- 临床转化意义：{TBD_ZH}

## 5. 局限性
{lim_lines}

## 6. 结论
{findings[0]}

## 数据与代码可得性
- 原始数据：`raw/`（{TBD_ZH}）
- 处理后数据：`data/`（{TBD_ZH}）
- 脚本：`scripts/`（{TBD_ZH}）

## 参考文献
1. {TBD_ZH}
"""
    return md
def render_en(d: dict) -> str:
    m = d.get("meta", {})
    src = d.get("sources", {})
    s01 = d.get("stage0_1_compounds", {})
    s2 = d.get("stage2_drug_targets", {})
    s3 = d.get("stage3_disease_targets", {})
    s4 = d.get("stage4_intersection", {})
    s5 = d.get("stage5_ppi", {})
    s6 = d.get("stage6_enrichment", {})
    s7 = d.get("stage7_docking", {})
    s8 = d.get("stage8_md", {})
    s9 = d.get("stage9_multiomics", {})
    concl = d.get("conclusions", {})
    lim = g_list(d.get("limitations"))

    src_rows = []
    for k, v in src.items():
        if isinstance(v, dict):
            src_rows.append([k, g(v.get("url"), "en"), g(v.get("version"), "en"), g(v.get("query_date"), "en")])
    src_table = md_table(["Database/Tool", "URL", "Version/Note", "Query date"], src_rows)

    hub_rows = []
    for h in g_list(s5.get("hub_top10")):
        if isinstance(h, dict):
            hub_rows.append([g(h.get("gene"), "en"), g(h.get("degree"), "en"), g(h.get("betweenness"), "en"), g(h.get("closeness"), "en")])
    hub_table = md_table(["Gene", "Degree", "Betweenness", "Closeness"], hub_rows)

    dock_rows = []
    for r in g_list(s7.get("top_results")):
        if isinstance(r, dict):
            dock_rows.append([g(r.get("target"), "en"), g(r.get("pdb"), "en"), g(r.get("ligand"), "en"), g(r.get("affinity_kcal_mol"), "en"), g(r.get("key_residues"), "en")])
    dock_table = md_table(["Target", "PDB", "Ligand", "Affinity (kcal/mol)", "Key residues"], dock_rows)

    kegg_rows = []
    for r in g_list(s6.get("kegg_top")):
        if isinstance(r, dict):
            kegg_rows.append([g(r.get("pathway"), "en"), g(r.get("p_adjust"), "en"), g(r.get("genes"), "en")])
    kegg_table = md_table(["Pathway", "P.adjust", "Genes"], kegg_rows)

    findings = g_list(concl.get("key_findings_en")) or [TBD_EN]
    lim_lines = "\n".join([f"- {x}" for x in lim]) if lim else f"- {TBD_EN}"

    md = f"""# {g(m.get('title_en'), 'en', 'Network Pharmacology Study (English Draft)')}

> Date: {g(m.get('date'), 'en')} | Drug: {g(m.get('drug'), 'en')} | Disease: {g(m.get('disease'), 'en')}  
> Mode: {g(m.get('drug_mode'), 'en')} | Scope: {g(m.get('disease_scope'), 'en')}  
> Note: {g(m.get('author_note'), 'en')}

---

## Abstract
**Objective:** To investigate the potential mechanism of {g(m.get('drug'), 'en')} against {g(m.get('disease'), 'en')} using network pharmacology{' with molecular dynamics and multi-omics integration' if s8.get('enabled') or s9.get('enabled') else ''}.  
**Methods:** We performed compound screening, target prediction, disease target collection, intersection/PPI, enrichment, molecular docking{' , molecular dynamics simulation' if s8.get('enabled') else ''}{', and multi-omics integration' if s9.get('enabled') else ''}.  
**Results:** Active compounds: {g(s01.get('total'), 'en')}; drug targets: {g(s2.get('total'), 'en')}; disease targets: {g(s3.get('total'), 'en')}; intersection targets: {g(s4.get('count'), 'en')}; PPI nodes/edges: {g(s5.get('nodes'), 'en')}/{g(s5.get('edges'), 'en')}.  
**Conclusion:** {findings[0]}

**Keywords:** {g(m.get('drug'), 'en')}; {g(m.get('disease'), 'en')}; network pharmacology; molecular docking{' ; molecular dynamics; multi-omics' if s8.get('enabled') or s9.get('enabled') else ''}

---

## 1. Introduction
Clinical burden of {g(m.get('disease'), 'en')}: {TBD_EN}.  
Pharmacological background of {g(m.get('drug'), 'en')}: {TBD_EN}.  
Objective: to predict active compounds, core targets and pathways, and provide computational evidence for subsequent experimental validation.

## 2. Materials and Methods

### 2.1 Data sources and versions
{src_table}

### 2.2 Compound screening (Stage 0-1)
- Sources: TCMSP / literature UPLC-MS / reference standards (as recorded).
- Filters: OB >= 30%, DL >= 0.18 (relaxed only with justification); SwissADME Lipinski; GI absorption for oral preparations.
- Glycoside/aglycone parallel sets: A (all) = {g(s01.get('set_A_all'), 'en')}; B (exposed) = {g(s01.get('set_B_exposed'), 'en')}.
- Note: {g(s01.get('note'), 'en')}

### 2.3 Drug target prediction (Stage 2)
- Method: {g(s2.get('method'), 'en')}
- Drug targets: {g(s2.get('total'), 'en')}.

### 2.4 Disease targets (Stage 3)
- Keywords: {g(s3.get('keywords'), 'en')}
- Disease targets after de-duplication: {g(s3.get('total'), 'en')}.

### 2.5 Intersection and PPI (Stage 4-5)
- Intersection targets: {g(s4.get('count'), 'en')}; genes: {g(s4.get('genes'), 'en')}
- STRING confidence: {g(s5.get('confidence'), 'en')}; nodes {g(s5.get('nodes'), 'en')}, edges {g(s5.get('edges'), 'en')}.

**Table 1. Hub targets (Top)**
{hub_table}

### 2.6 GO/KEGG enrichment (Stage 6)
- GO-BP: {g(s6.get('go_bp_top'), 'en')}
- GO-CC: {g(s6.get('go_cc_top'), 'en')}
- GO-MF: {g(s6.get('go_mf_top'), 'en')}

**Table 2. KEGG pathways (Top)**
{kegg_table}

### 2.7 Molecular docking (Stage 7)
- Software: {g(s7.get('software'), 'en')}; params: {g(s7.get('params'), 'en')}
- Note: {g(s7.get('note'), 'en')}

**Table 3. Docking results (Top)**
{dock_table}
"""
    if s8.get("enabled"):
        md += f"""
### 2.8 Molecular dynamics (Stage 8)
- Systems: {g(s8.get('systems'), 'en')}
- Force field/water: {g(s8.get('forcefield'), 'en')}
- Duration/replicates: {g(s8.get('duration_ns'), 'en')} ns x {g(s8.get('replicates'), 'en')}
- Metrics: {g(s8.get('metrics'), 'en')}
"""
    if s9.get("enabled"):
        tr = s9.get("transcriptome", {}) if isinstance(s9.get("transcriptome"), dict) else {}
        sc = s9.get("single_cell", {}) if isinstance(s9.get("single_cell"), dict) else {}
        ml = s9.get("ml", {}) if isinstance(s9.get("ml"), dict) else {}
        im = s9.get("immune", {}) if isinstance(s9.get("immune"), dict) else {}
        md += f"""
### 2.9 Multi-omics integration (Stage 9)
- Transcriptome: {g(tr.get('dataset'), 'en')}; threshold {g(tr.get('deg_threshold'), 'en')}; DEGs {g(tr.get('deg_count'), 'en')}
- WGCNA: {g(s9.get('wgcna', {}).get('result') if isinstance(s9.get('wgcna'), dict) else s9.get('wgcna'), 'en')}
- Machine learning: {g(ml.get('methods'), 'en')}; core genes {g(ml.get('core_genes'), 'en')}
- Immune infiltration: {g(im.get('method'), 'en')}; finding {g(im.get('finding'), 'en')}
- Single-cell localization: {g(sc.get('dataset'), 'en')}; finding {g(sc.get('finding'), 'en')}
"""

    md += f"""
## 3. Results
### 3.1 Compounds and targets
(Insert compound/target tables; data file: {g(s01.get('table_csv'), 'en')})

### 3.2 Intersection and PPI
(Insert Venn and PPI figures; intersection table: {g(s4.get('table_csv'), 'en', 'data/targets_intersection.csv')})

### 3.3 Enrichment
(Insert GO/KEGG plots; enrichment table: {g(s6.get('table_csv'), 'en')})

### 3.4 Molecular docking
(Insert affinity heatmap and 2D/3D interaction diagrams; docking table: {g(s7.get('table_csv'), 'en')})
"""
    if s8.get("enabled"):
        md += f"""
### 3.5 Molecular dynamics
(Insert RMSD/RMSF/Rg/H-bond/MM-PBSA plots)  
Summary: {g(s8.get('result_summary'), 'en')}
"""
    if s9.get("enabled"):
        md += """
### 3.6 Multi-omics integration
(Insert volcano, WGCNA module-trait heatmap, ROC, immune infiltration, single-cell UMAP/violin plots)
"""

    md += f"""
## 4. Discussion
- Key findings: {'; '.join(findings)}
- Mechanistic interpretation (with literature): {TBD_EN}
- Consistency/difference with reported pharmacology: {TBD_EN}
- Translational implication: {TBD_EN}

## 5. Limitations
{lim_lines}

## 6. Conclusion
{findings[0]}

## Data and code availability
- Raw data: `raw/` ({TBD_EN})
- Processed data: `data/` ({TBD_EN})
- Scripts: `scripts/` ({TBD_EN})

## References
1. {TBD_EN}
"""
    return md


def main():
    ap = argparse.ArgumentParser(description="Generate network-pharmacology manuscript drafts (zh/en) from summary.json")
    ap.add_argument("--data", required=True, help="Path to summary.json")
    ap.add_argument("--lang", choices=["zh", "en", "both"], default="both")
    ap.add_argument("--outdir", required=True, help="Output directory")
    args = ap.parse_args()

    data_path = Path(args.data)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    d = load_json(data_path)

    written = []
    if args.lang in ("zh", "both"):
        p = outdir / "manuscript_zh.md"
        p.write_text(render_zh(d), encoding="utf-8")
        written.append(p)
    if args.lang in ("en", "both"):
        p = outdir / "manuscript_en.md"
        p.write_text(render_en(d), encoding="utf-8")
        written.append(p)

    for p in written:
        print(f"[OK] {p}")


if __name__ == "__main__":
    main()
