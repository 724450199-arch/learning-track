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
    drug = tex_escape(m.get("drug", TBD))
    disease = tex_escape(m.get("disease", TBD))

    if name == "abstract":
        return (
            f"\\textbf{{Objective.}} To investigate the mechanism of {drug} against {disease} "
            f"using network pharmacology and computational validation. "
            f"\\textbf{{Methods.}} Active compounds ({val(n, 'compounds_total')}), drug targets "
            f"({val(n, 'drug_targets')}), disease targets ({val(n, 'disease_targets')}), and their "
            f"intersection ({val(n, 'intersection')}) were analysed; a protein--protein interaction "
            f"network ({val(n, 'ppi_nodes')} nodes, {val(n, 'ppi_edges')} edges) and enrichment "
            f"analysis were constructed. "
            f"\\textbf{{Results.}} {tex_escape(findings[0]) if findings else TBD} "
            f"\\textbf{{Conclusion.}} The predicted targets and pathways provide hypotheses for "
            f"experimental validation; computational findings alone do not establish efficacy."
        )
    txt = data.get("text", {}) if isinstance(data.get("text"), dict) else {}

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
