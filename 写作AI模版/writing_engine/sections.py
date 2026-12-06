#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic section drafts.

These are fallbacks used when no LLM is configured, and "anchor text" that the
LLM is asked to improve without changing facts. All values come from results.json.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

TBD = "[TBD]"


def tex_escape(s: Any) -> str:
    s = "" if s is None else str(s)
    repl = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(repl.get(c, c) for c in s)


def val(nums: dict, key: str, default: str = TBD) -> str:
    v = nums.get(key, default)
    return str(v)


def draft(name: str, data: dict) -> str:
    custom = data.get("sections", {})
    if isinstance(custom, dict) and custom.get(name):
        return str(custom[name])
    sdir = data.get("sections_dir")
    if sdir:
        p = Path(sdir) / f"{name}.tex"
        if p.exists():
            return p.read_text(encoding="utf-8").strip()

    m = data.get("meta", {})
    n = data.get("numbers", {}) if isinstance(data.get("numbers"), dict) else {}
    findings = data.get("findings", []) if isinstance(data.get("findings"), list) else []
    txt = data.get("text", {}) if isinstance(data.get("text"), dict) else {}
    drug = tex_escape(m.get("drug", TBD))
    disease = tex_escape(m.get("disease", TBD))
    zh = str(m.get("language", "")).lower() in ("zh", "cn", "chinese")

    if name == "abstract":
        # Structured, journal-style abstract: Background / Objective / Methods /
        # Results / Conclusions, in that order. Labels can be localised through
        # meta.abstract_labels (e.g. {"objective": "目的"}).
        labels = m.get("abstract_labels")
        labels = labels if isinstance(labels, dict) else {}

        def label(key: str, english: str) -> str:
            custom = labels.get(key)
            if custom:
                return f"\\textbf{{{tex_escape(custom)}}} "
            suffix = "." if english.isascii() else ""
            return f"\\textbf{{{english}{suffix}}} "

        txt = data.get("text", {}) if isinstance(data.get("text"), dict) else {}
        context = tex_escape(txt.get("context", TBD))
        result = tex_escape(findings[0]) if findings else TBD

        if str(m.get("language", "")).lower() in ("zh", "cn", "chinese"):
            body = (
                label("background", "背景")
                + f"{drug}已用于{disease}的临床治疗，但其真实世界安全性特征与作用机制"
                f"尚未完全阐明{context}。"
                + label("objective", "目的")
                + f"描述{drug}在{disease}中的报告特征与靶点-通路谱，并生成可供验证的"
                f"机制假设。"
                + label("methods", "方法")
                + f"纳入活性成分 {val(n, 'compounds_total')} 个、药物靶点 "
                f"{val(n, 'drug_targets')} 个、疾病靶点 {val(n, 'disease_targets')} 个，"
                f"取交集靶点 {val(n, 'intersection')} 个；构建蛋白质-蛋白质相互作用网络"
                f"（{val(n, 'ppi_nodes')} 个节点、{val(n, 'ppi_edges')} 条边），并开展"
                f"功能富集分析。"
                + label("results", "结果")
                + f"{result} 富集分析获得 {val(n, 'kegg_significant')} 条通路（$q<0.05$），"
                f"网络包含 {val(n, 'ppi_nodes')} 个节点、{val(n, 'ppi_edges')} 条边。"
                + label("conclusions", "结论")
                + f"整合分析为{drug}用于{disease}提供了可检验的靶点与通路集合。由于全部"
                f"证据来自计算分析，上述结果属假设生成性质，尚需实验验证。"
            )
            keywords = m.get("keywords")
            if isinstance(keywords, (list, tuple)) and keywords:
                body += " " + label("keywords", "关键词") + tex_escape(
                    "；".join(str(k) for k in keywords)
                )
            elif isinstance(keywords, str) and keywords.strip():
                body += " " + label("keywords", "关键词") + tex_escape(keywords)
            return body

        body = (
            label("background", "Background")
            + f"{drug} is established in the management of {disease}, but its real-world "
            f"safety profile and mechanistic basis remain incompletely characterised "
            f"{context}. "
            + label("objective", "Objective")
            + f"To characterise the reporting and target--pathway profile of {drug} in "
            f"{disease} and to generate testable mechanistic hypotheses. "
            + label("methods", "Methods")
            + f"Active compounds ({val(n, 'compounds_total')}), drug targets "
            f"({val(n, 'drug_targets')}), disease targets ({val(n, 'disease_targets')}) and "
            f"their intersection ({val(n, 'intersection')}) were analysed. A protein--protein "
            f"interaction network ({val(n, 'ppi_nodes')} nodes, {val(n, 'ppi_edges')} edges) "
            f"was constructed and subjected to functional enrichment analysis. "
            + label("results", "Results")
            + f"{result} Enrichment identified {val(n, 'kegg_significant')} pathways at "
            f"$q<0.05$, and the network comprised {val(n, 'ppi_nodes')} nodes and "
            f"{val(n, 'ppi_edges')} edges. "
            + label("conclusions", "Conclusions")
            + f"The integrated analysis yields a testable set of targets and pathways for "
            f"{drug} in {disease}. Because all evidence is computational, these findings are "
            f"hypothesis-generating and require experimental validation."
        )

        keywords = m.get("keywords")
        if isinstance(keywords, (list, tuple)) and keywords:
            body += " " + label("keywords", "Keywords") + tex_escape(
                "; ".join(str(k) for k in keywords)
            )
        elif isinstance(keywords, str) and keywords.strip():
            body += " " + label("keywords", "Keywords") + tex_escape(keywords)
        return body

    if zh and name in (
        "introduction",
        "related_work",
        "methods",
        "results",
        "discussion",
        "conclusion",
    ):
        return _draft_zh(name, drug, disease, n, findings, txt)

    def note(key: str) -> str:
        return tex_escape(txt.get(key, TBD))

    if name == "introduction":
        return (
            f"{disease} remains a major clinical burden with substantial unmet need {note('context')}. "
            f"{drug} has been used clinically, but its multi-target mechanism is incompletely "
            f"characterised {note('gap')}. In this study, we integrated compound--target prediction, "
            f"disease target collection, network analysis, and pathway enrichment to generate "
            f"testable hypotheses. The work is exploratory and all predictions require "
            f"experimental validation."
        )
    if name == "related_work":
        return (
            f"Previous network pharmacology studies of {drug} or related preparations have "
            f"reported anti-inflammatory and anti-fibrotic effects {note('prior_work')}. However, "
            f"database coverage, compound identification, and target prediction thresholds differ "
            f"across studies, limiting direct comparison. We therefore report all thresholds and "
            f"query dates explicitly."
        )
    if name == "methods":
        return (
            f"\\subsection{{Compound collection and screening}} "
            f"Compounds were collected from public databases and the literature; only compounds "
            f"with a PubChem CID and canonical SMILES were retained. Oral exposure was assessed "
            f"with SwissADME, and glycosides were analysed in parallel with their aglycones. "
            f"\\subsection{{Target prediction and disease targets}} "
            f"Drug targets were predicted with SwissTargetPrediction using SMILES input; disease "
            f"targets were collected from GeneCards, OMIM, DisGeNET, and Open Targets. "
            f"\\subsection{{Network and enrichment}} "
            f"Intersection targets were mapped to STRING (Homo sapiens, confidence $>0.4$) and "
            f"analysed in Cytoscape. GO and KEGG enrichment used clusterProfiler with "
            f"Benjamini--Hochberg correction ($q<0.05$). "
            f"\\subsection{{Docking and dynamics}} "
            f"Molecular docking used AutoDock Vina with a grid box defined by the co-crystallised "
            f"ligand; molecular dynamics used GROMACS with the AMBER99SB-ILDN force field and "
            f"TIP3P water. "
            f"\\subsection{{Statistics}} "
            f"Enrichment $q$ values were computed with Benjamini--Hochberg correction; "
            f"a two-sided threshold of $0.05$ was used."
        )
    if name == "results":
        return (
            f"A total of {val(n, 'compounds_total')} compounds, {val(n, 'drug_targets')} drug "
            f"targets, and {val(n, 'disease_targets')} disease targets were obtained, yielding "
            f"{val(n, 'intersection')} intersection targets. The PPI network contained "
            f"{val(n, 'ppi_nodes')} nodes and {val(n, 'ppi_edges')} edges. "
            f"Enrichment identified {val(n, 'kegg_significant')} significant KEGG pathways "
            f"($q<0.05$). {tex_escape(findings[0]) if findings else TBD}"
        )
    if name == "discussion":
        return (
            f"The predicted hub targets and pathways are consistent with the reported "
            f"anti-inflammatory and anti-fibrotic activity of {drug} {note('mechanism_note')}. "
            f"However, target prediction is based on ligand similarity and does not prove binding "
            f"or efficacy. Oral exposure, first-pass metabolism, and glycoside hydrolysis may "
            f"further limit the translational relevance of in silico predictions."
        )
    if name == "conclusion":
        return (
            f"This study provides a reproducible, data-traceable map of the predicted targets "
            f"and pathways of {drug} in {disease}. The findings are hypothesis-generating and "
            f"require experimental validation."
        )
    return TBD


def _draft_zh(
    name: str,
    drug: str,
    disease: str,
    n: dict,
    findings: list,
    txt: dict,
) -> str:
    """Deterministic Chinese drafts, used when meta.language == 'zh'."""

    def note(key: str) -> str:
        return tex_escape(txt.get(key, TBD))

    if name == "introduction":
        return (
            f"{disease}是临床常见病，现有治疗手段仍存在未满足的需求{note('context')}。"
            f"{drug}已用于临床，但其多靶点作用机制尚未完全阐明{note('gap')}。"
            f"本研究整合化合物-靶点预测、疾病靶点收集、网络分析与通路富集，"
            f"生成可供实验验证的假设。本研究属探索性计算分析，全部预测均需实验验证。"
        )
    if name == "related_work":
        return (
            f"既往关于{drug}或同类制剂的网络药理学研究多报道抗炎、抗纤维化等作用"
            f"{note('prior_work')}。但各研究在数据库覆盖范围、化合物鉴定与靶点预测"
            f"阈值上存在差异，难以直接比较。因此本研究明确报告全部阈值与检索日期。"
        )
    if name == "methods":
        return (
            "\\subsection{数据来源} "
            "化合物取自公共数据库与文献，仅保留具备 PubChem CID 与标准 SMILES 者；"
            "口服暴露采用 SwissADME 评估，糖苷类成分与其苷元平行分析。"
            "\\subsection{靶点预测} "
            "药物靶点采用 SwissTargetPrediction 以 SMILES 预测；疾病靶点检索 GeneCards、"
            "OMIM、DisGeNET 与 Open Targets。"
            "\\subsection{网络与富集} "
            "交集靶点映射至 STRING（Homo sapiens，置信度 $>0.4$）并在 Cytoscape 中分析；"
            "GO 与 KEGG 富集采用 clusterProfiler，Benjamini--Hochberg 校正（$q<0.05$）。"
            "\\subsection{分子对接与动力学} "
            "分子对接采用 AutoDock Vina，对接盒由共结晶配体定义；分子动力学采用 GROMACS，"
            "力场 AMBER99SB-ILDN，水模型 TIP3P。"
            "\\subsection{统计} "
            "富集 $q$ 值采用 Benjamini--Hochberg 校正，双侧阈值取 $0.05$。"
        )
    if name == "results":
        lead = tex_escape(findings[0]) if findings else TBD
        return (
            f"共获得活性成分 {val(n, 'compounds_total')} 个、药物靶点 "
            f"{val(n, 'drug_targets')} 个、疾病靶点 {val(n, 'disease_targets')} 个，"
            f"交集靶点 {val(n, 'intersection')} 个。蛋白质-蛋白质相互作用网络包含 "
            f"{val(n, 'ppi_nodes')} 个节点、{val(n, 'ppi_edges')} 条边。富集分析获得 "
            f"{val(n, 'kegg_significant')} 条显著通路（$q<0.05$）。{lead}"
        )
    if name == "discussion":
        return (
            f"预测的枢纽靶点与通路与{drug}已报道的抗炎、抗纤维化作用相符"
            f"{note('mechanism_note')}。但靶点预测基于配体相似性，不能证明结合或疗效。"
            f"口服暴露、首过代谢及糖苷水解可能进一步限制计算机预测的转化价值。"
        )
    if name == "conclusion":
        return (
            f"本研究提供了{drug}在{disease}中预测靶点与通路的数据可追溯图谱。"
            f"结果属假设生成性质，尚需实验验证。"
        )
    return TBD
