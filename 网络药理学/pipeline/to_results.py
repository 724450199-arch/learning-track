#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把网络药理学的 summary.json 转成写作引擎的 results.json 契约。

Why this exists: run_analysis.py 只输出 summary.json，字段名与
writing_engine 的 results.json 契约不一致，直接喂进去会全是 [TBD]。
本文件是两者之间唯一的一层映射，不做任何补值。

可选 --inputs 提供人工/agent 撰写的部分（text、findings、正文目录、
图表），使“分析结果”与“写作内容”分开维护：前者由脚本重算，后者由人改。
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

TBD = "[TBD]"

ZH_META = {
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
        "conclusion": "结论",
    },
}


def _csv_numbers(path: Path) -> list:
    """Collect every numeric cell so table values pass the number whitelist."""
    vals: list = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.reader(f):
                for cell in row:
                    try:
                        vals.append(float(cell))
                    except ValueError:
                        pass
    except OSError:
        pass
    return vals


def convert(
    summary: dict,
    *,
    disease: str = TBD,
    title: str | None = None,
    language: str = "zh",
    figures: list[str] | None = None,
    inputs: dict | None = None,
) -> dict:
    inputs = inputs or {}
    drug = summary.get("drug", TBD)
    inter = summary.get("intersection_genes") or []
    hubs = summary.get("top_hubs") or []

    numbers = {
        "compounds_total": summary.get("compounds_total", TBD),
        "drug_targets": summary.get("drug_side_genes", TBD),
        "disease_targets": summary.get("disease_genes", TBD),
        "intersection": len(inter) if inter else TBD,
        "ppi_nodes": summary.get("ppi_nodes", TBD),
        "ppi_edges": summary.get("ppi_edges", TBD),
        "kegg_significant": summary.get("enrichment_count", TBD),
    }

    findings = []
    if inter:
        hub_names = "、".join(h.get("gene", "") for h in hubs[:3] if h.get("gene"))
        tail = f"，枢纽靶点为 {hub_names}" if hub_names else ""
        findings.append(f"{drug}与{disease}的交集靶点共 {len(inter)} 个{tail}。")
    if hubs:
        top = hubs[0]
        findings.append(
            f"连接度最高的靶点为 {top.get('gene')}（degree {top.get('degree')}），"
            f"处于蛋白质相互作用网络的中心位置。"
        )

    figs = []
    for p in figures or []:
        path = Path(p)
        if path.exists():
            figs.append({"path": str(path).replace("\\", "/"), "caption": path.stem})

    data = {
        "_instructions": [
            "本文件由 网络药理学/pipeline/to_results.py 自动生成，请勿手改结构。",
            "numbers 来自 summary.json 与表格；text/findings 缺失处保留 [TBD]，不做推测。",
        ],
        "meta": {
            "title": title or f"{drug}的网络药理学与计算验证：{disease}",
            "drug": drug,
            "disease": disease,
            "date": summary.get("date", TBD),
            "author": TBD,
            "language": language,
            **(ZH_META if language == "zh" else {}),
        },
        "numbers": numbers,
        "text": {
            "context": TBD,
            "gap": TBD,
            "prior_work": TBD,
            "mechanism_note": TBD,
        },
        "findings": findings or [TBD],
        "tables": [],
        "figures": figs,
    }

    # --- merge agent-authored inputs -------------------------------------
    if inputs:
        meta_in = inputs.get("meta") or {}
        for k, v in meta_in.items():
            if v not in (None, ""):
                data["meta"][k] = v
        if inputs.get("text"):
            data["text"].update({k: v for k, v in inputs["text"].items() if v})
        if inputs.get("numbers"):
            data["numbers"].update(inputs["numbers"])
        if inputs.get("findings"):
            data["findings"] = list(inputs["findings"])
        if inputs.get("tables"):
            data["tables"] = list(inputs["tables"])
        if inputs.get("figures"):
            data["figures"] = [
                f if isinstance(f, dict) else {"path": f, "caption": Path(f).stem}
                for f in inputs["figures"]
            ]
        if inputs.get("sections_dir"):
            data["sections_dir"] = inputs["sections_dir"]

    # every number printed inside a table must be traceable
    table_values: list = []
    for t in data["tables"]:
        table_values.extend(_csv_numbers(Path(t["path"])))
    if table_values:
        data["numbers"]["table_values"] = table_values

    return data


def main() -> None:
    ap = argparse.ArgumentParser(description="summary.json -> results.json")
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--disease", default=TBD)
    ap.add_argument("--title", default=None)
    ap.add_argument("--language", default="zh", choices=["zh", "en"])
    ap.add_argument("--figdir", default=None)
    ap.add_argument("--inputs", default=None, help="可选 JSON：text/findings/numbers/tables/sections_dir")
    args = ap.parse_args()

    summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    inputs = json.loads(Path(args.inputs).read_text(encoding="utf-8")) if args.inputs else None

    figures: list[str] = []
    if args.figdir:
        base = Path(args.figdir)
        for name in ("fig1_venn.png", "fig2_ppi.png", "fig3_enrichment.png", "fig4_dtp.png"):
            figures.append(str(base / name))

    data = convert(
        summary,
        disease=args.disease,
        title=args.title,
        language=args.language,
        figures=figures,
        inputs=inputs,
    )
    Path(args.out).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[OK] {args.out}")


if __name__ == "__main__":
    main()
