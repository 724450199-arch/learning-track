#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_paper.py — 网络药理学中英文论文/报告生成骨架（增强版）

功能：
- 从 summary.json 渲染中文/英文 Markdown 初稿（不编造数据，缺失值 -> 【待补】/[TBD]）
- 可选绑定 CSV 表格目录（--datadir）自动嵌入表格
- 可选绑定图片目录（--figdir）自动插入图注与图片引用
- 可选调用 pandoc 导出 docx/pdf（--export）

用法:
  python generate_paper.py --data example/summary.json --lang both --outdir out \
    --datadir data --figdir figures --export docx
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

TBD_ZH = "【待补】"
TBD_EN = "[TBD]"


def g(value: Any, lang: str, default: str | None = None) -> str:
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
    return value if isinstance(value, list) else []


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        rows = [["" for _ in headers]]
    head = "| " + " | ".join(headers) + " |"
    sep = "|" + "|".join(["---"] * len(headers)) + "|"
    body = ["| " + " | ".join(str(c).replace("\n", " ").replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join([head, sep] + body)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_csv_table(path: Path, max_rows: int = 30) -> tuple[list[str], list[list[str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        rows = []
        for i, row in enumerate(reader):
            if i >= max_rows:
                rows.append([f"...(共>{max_rows}行，已截断)" ] + ["" for _ in headers[1:]])
                break
            rows.append([str(row.get(h, "")) for h in headers])
    return headers, rows


def csv_block(path_str: str | None, datadir: Path | None, lang: str, max_rows: int = 30) -> str:
    """Render a CSV as markdown table if found; else return placeholder."""
    candidates = []
    if path_str:
        p = Path(path_str)
        candidates.append(p)
        if datadir:
            candidates.append(datadir / p.name)
            # also try resolving relative to datadir
            candidates.append(datadir / p)
    for c in candidates:
        if c.exists() and c.is_file():
            headers, rows = load_csv_table(c, max_rows=max_rows)
            if headers:
                note = f"\n\n> Source: `{c.as_posix()}`"
                return md_table(headers, rows) + note
    marker = TBD_ZH if lang == "zh" else TBD_EN
    return f"> {marker}（未找到 CSV：{path_str or 'N/A'}）"


def collect_figures(figdir: Path | None) -> list[dict]:
    if not figdir or not figdir.exists():
        return []
    exts = {".png", ".jpg", ".jpeg", ".svg", ".webp"}
    figs = [p for p in figdir.iterdir() if p.is_file() and p.suffix.lower() in exts]
    # sort by name (fig1_..., fig2_...)
    def key(p: Path):
        name = p.stem.lower()
        # extract leading number if any
        import re
        m = re.search(r'(\d+)', name)
        return (int(m.group(1)) if m else 9999, name)
    figs.sort(key=key)
    out = []
    for p in figs:
        stem = p.stem
        # human-ish caption from filename
        caption = stem.replace("_", " ").replace("-", " ").strip()
        out.append({"path": p, "name": p.name, "stem": stem, "caption": caption})
    return out


def figure_block(figs: list[dict], lang: str, rel_to: Path) -> str:
    if not figs:
        return f"> {(TBD_ZH if lang=='zh' else TBD_EN)}（未提供图片目录或目录为空）"
    lines = []
    for i, f in enumerate(figs, 1):
        # relative path from output dir (works even when figdir is outside outdir)
        try:
            rel_str = Path(os.path.relpath(f["path"].resolve(), rel_to.resolve())).as_posix()
        except Exception:
            rel_str = f["path"].as_posix()
        label = "图" if lang == "zh" else "Figure"
        lines.append(f"**{label} {i}. {f['caption']}**\n\n![{label} {i}]({rel_str})")
    return "\n\n".join(lines)


def render_zh(d: dict, datadir: Path | None = None, figdir: Path | None = None, outdir: Path | None = None) -> str:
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
    figs = collect_figures(figdir)
    rel_base = outdir or Path(".")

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
{csv_block(s01.get('table_csv'), datadir, 'zh')}

### 3.2 交集靶点与 PPI 网络
{csv_block(s4.get('table_csv'), datadir, 'zh')}

### 3.3 富集分析
{csv_block(s6.get('table_csv'), datadir, 'zh')}

### 3.4 分子对接
{csv_block(s7.get('table_csv'), datadir, 'zh')}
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
## 4. 图件
{figure_block(figs, 'zh', rel_base)}

## 5. 讨论
- 核心发现：{'; '.join(findings)}
- 机制解释（与文献对照）：{TBD_ZH}
- 与已报道药理作用的一致性/差异：{TBD_ZH}
- 临床转化意义：{TBD_ZH}

## 6. 局限性
{lim_lines}

## 7. 结论
{findings[0]}

## 数据与代码可得性
- 原始数据：`raw/`（{TBD_ZH}）
- 处理后数据：`data/`（{TBD_ZH}）
- 脚本：`scripts/`（{TBD_ZH}）

## 参考文献
1. {TBD_ZH}
"""
    return md

def render_en(d: dict, datadir: Path | None = None, figdir: Path | None = None, outdir: Path | None = None) -> str:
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
    figs = collect_figures(figdir)
    rel_base = outdir or Path(".")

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
{csv_block(s01.get('table_csv'), datadir, 'en')}

### 3.2 Intersection and PPI
{csv_block(s4.get('table_csv'), datadir, 'en')}

### 3.3 Enrichment
{csv_block(s6.get('table_csv'), datadir, 'en')}

### 3.4 Molecular docking
{csv_block(s7.get('table_csv'), datadir, 'en')}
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
## 4. Figures
{figure_block(figs, 'en', rel_base)}

## 5. Discussion
- Key findings: {'; '.join(findings)}
- Mechanistic interpretation (with literature): {TBD_EN}
- Consistency/difference with reported pharmacology: {TBD_EN}
- Translational implication: {TBD_EN}

## 6. Limitations
{lim_lines}

## 7. Conclusion
{findings[0]}

## Data and code availability
- Raw data: `raw/` ({TBD_EN})
- Processed data: `data/` ({TBD_EN})
- Scripts: `scripts/` ({TBD_EN})

## References
1. {TBD_EN}
"""
    return md


def export_with_pandoc(md_path: Path, fmt: str) -> Path | None:
    pandoc = shutil.which("pandoc")
    if not pandoc:
        print(f"[WARN] pandoc not found, skip .{fmt} export for {md_path.name}")
        return None
    out = md_path.with_suffix(f".{fmt}")
    cmd = [pandoc, str(md_path), "-o", str(out)]
    # for pdf, pandoc needs a pdf engine; let pandoc decide and report clearly
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"[OK] {out}")
        return out
    except subprocess.CalledProcessError as e:
        msg = (e.stderr or e.stdout or "").strip()
        print(f"[WARN] pandoc export failed for {out.name}: {msg[:300]}")
        return None


def main():
    ap = argparse.ArgumentParser(description="Generate network-pharmacology manuscript drafts (zh/en) from summary.json")
    ap.add_argument("--data", required=True, help="Path to summary.json")
    ap.add_argument("--lang", choices=["zh", "en", "both"], default="both")
    ap.add_argument("--outdir", required=True, help="Output directory")
    ap.add_argument("--datadir", default=None, help="Directory containing CSV tables referenced by summary.json")
    ap.add_argument("--figdir", default=None, help="Directory containing figures (png/jpg/svg/webp). Auto-numbered by filename.")
    ap.add_argument("--export", choices=["none", "docx", "pdf", "both"], default="none", help="Export via pandoc if installed")
    ap.add_argument("--max-rows", type=int, default=30, help="Max CSV rows to embed per table")
    args = ap.parse_args()

    data_path = Path(args.data)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    datadir = Path(args.datadir) if args.datadir else data_path.parent
    figdir = Path(args.figdir) if args.figdir else None
    d = load_json(data_path)

    # pass max_rows via a tiny monkey-patch style is overkill; simplest: set global
    global _MAX_ROWS
    _MAX_ROWS = args.max_rows

    written = []
    if args.lang in ("zh", "both"):
        p = outdir / "manuscript_zh.md"
        p.write_text(render_zh(d, datadir=datadir, figdir=figdir, outdir=outdir), encoding="utf-8")
        written.append(p)
        print(f"[OK] {p}")
    if args.lang in ("en", "both"):
        p = outdir / "manuscript_en.md"
        p.write_text(render_en(d, datadir=datadir, figdir=figdir, outdir=outdir), encoding="utf-8")
        written.append(p)
        print(f"[OK] {p}")

    if args.export != "none":
        fmts = ["docx", "pdf"] if args.export == "both" else [args.export]
        for md in written:
            for fmt in fmts:
                export_with_pandoc(md, fmt)


# global used by csv_block
_MAX_ROWS = 30

# patch csv_block to use global default when max_rows not passed explicitly
_orig_csv_block = csv_block

def csv_block(path_str: str | None, datadir: Path | None, lang: str, max_rows: int | None = None) -> str:
    return _orig_csv_block(path_str, datadir, lang, max_rows=_MAX_ROWS if max_rows is None else max_rows)


if __name__ == "__main__":
    main()
