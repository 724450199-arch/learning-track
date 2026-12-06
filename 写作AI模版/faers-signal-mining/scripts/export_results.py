# coding: utf-8
"""Phase 6b - assemble the exit contract: results_faers.json.

The JSON is the only bridge between mining and writing.  Every number in it is
read from a file produced by phases 1-4; nothing is typed in by hand and
nothing is inferred.  If a number is missing, it stays missing rather than
being guessed.

The schema is a superset of what ``写作AI模版/writing_engine`` expects
(meta / numbers / tables / figures), and is documented in
references/output-contract.md.

Usage:
    python export_results.py --outdir work/inclisiran --tag 2021Q1_2026Q3 ^
        --drug Inclisiran --condition "hypercholesterolaemia"
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re

import pandas as pd

from common import ensure_dir, quarter_count, read_json, write_json


def snake(text):
    return re.sub(r"[^0-9A-Za-z]+", "_", str(text)).strip("_").lower()


def rnd(x, nd=2):
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if v != v:  # NaN
        return None
    return round(v, nd)


def ri(x):
    v = rnd(x, 0)
    return None if v is None else int(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    ap.add_argument("--drug", required=True)
    ap.add_argument("--condition", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--author", default="Author list to be completed")
    args = ap.parse_args()

    out = args.outdir
    pt = pd.read_csv(os.path.join(out, "pt_signals.csv"))
    soc = pd.read_csv(os.path.join(out, "soc_signals.csv"))
    sig = read_json(os.path.join(out, "pt_signals.json"))
    socs = read_json(os.path.join(out, "soc_signals.json"))
    demo = read_json(os.path.join(out, "demographics.json"))
    tto = read_json(os.path.join(out, "tto.json"))
    ctx = read_json(os.path.join(out, "case_context.json"))

    tables_dir = ensure_dir(os.path.join(out, "tables"))
    t1 = pt.sort_values("a", ascending=False).head(15)[
        ["PT", "a", "ROR", "ROR_CI_low", "ROR_CI_high", "PRR", "IC025", "q_value_BH"]]
    t1 = t1.rename(columns={"a": "reports", "q_value_BH": "q_FDR"})
    t1_path = os.path.join(tables_dir, "table1_pt_signals.csv")
    t1.to_csv(t1_path, index=False, encoding="utf-8-sig")

    t2 = soc.sort_values("a", ascending=False)[
        ["SOC_name", "a", "ROR", "ROR_CI_low", "ROR_CI_high", "PRR", "IC025", "q_value_BH"]]
    t2 = t2.rename(columns={"SOC_name": "SOC", "a": "reports", "q_value_BH": "q_FDR"})
    t2_path = os.path.join(tables_dir, "table2_soc_signals.csv")
    t2.to_csv(t2_path, index=False, encoding="utf-8-sig")

    numbers = {
        "period_quarters": quarter_count(args.tag),
        "reports_drug": sig["n_drug"],
        "reports_comparator": sig["n_other"],
        "reports_total": sig["n_total"],
        "pt_reported": sig["n_pt"],
        "ror_signals_pt": sig["n_ror"],
        "prr_signals_pt": sig["n_prr"],
        "bcpnn_signals_pt": sig["n_bcpnn"],
        "composite_signals_pt": sig["n_composite"],
        "strong_signals_pt": sig["n_strong"],
        "soc_total": socs["n_soc"],
        "soc_ror_signals": socs["n_ror"],
        "soc_bcpnn_signals": socs["n_bcpnn"],
        "serious_reports": demo["serious_reports"],
        "serious_pct": demo["serious_percent"],
        "age_known": demo["age_known"],
        "age_median": demo["age_median"] if demo["age_median"] is None else round(demo["age_median"]),
        "age_q1": demo["age_q1"] if demo["age_q1"] is None else round(demo["age_q1"]),
        "age_q3": demo["age_q3"] if demo["age_q3"] is None else round(demo["age_q3"]),
        "drug_records": tto["drug_records"],
        "tto_calculable": tto["with_exact_TTO"],
        "tto_median_days": ri(tto["median_days"]),
        "tto_q1_days": ri(tto["q1_days"]),
        "tto_q3_days": ri(tto["q3_days"]),
        "tto_max_days": ri(tto["max_days"]),
        "duration_records": tto["with_duration"],
        "rpsr_reports": ctx["rpsr_coverage"],
        "indication_recorded": ctx.get("reports_with_indication"),
        "indication_missing": (sig["n_drug"] - ctx["reports_with_indication"]
                               if ctx.get("reports_with_indication") is not None else None),
        "indication_unknown": ctx.get("reports_with_unknown_indication"),
        "indication_unknown_pct": (rnd(100.0 * ctx["reports_with_unknown_indication"]
                                       / sig["n_drug"], 1)
                                   if ctx.get("reports_with_unknown_indication") is not None
                                   else None),
    }

    for r in demo["sex"]:
        key = {"女": "female", "男": "male", "未知": "sex_unknown",
               "缺失": "sex_missing"}.get(r["sex"])
        if key:
            numbers[key] = r["reports"]
            numbers[key + "_pct"] = r["percent"]

    for i, r in enumerate(demo["country"][:6]):
        numbers["country_%s" % snake(r["country"])] = r["reports"]
        numbers["country_%s_pct" % snake(r["country"])] = r["percent"]

    for r in demo["by_year"]:
        numbers["reports_%s" % r["year"]] = r["reports"]
        numbers["serious_pct_%s" % r["year"]] = r["serious_percent"]

    for r in demo["serious_by_type"]:
        key = {"DE": "death", "LT": "life_threatening", "HO": "hospitalisation",
               "DS": "disability", "CA": "congenital", "RI": "intervention",
               "OT": "other_serious"}.get(r["outcome_code"])
        if key:
            numbers[key] = r["reports"]
            numbers[key + "_pct"] = r["percent"]

    for r in socs["coverage"]:
        key = {"unique_PT_in_FAERS": "unique_pt_faers",
               "matched_by_PT_name": "pt_matched_by_name",
               "matched_by_LLT_name": "pt_matched_by_llt",
               "unmatched": "pt_unmatched"}.get(r["item"])
        if key:
            numbers[key] = r["value"]

    numbers["pt"] = {}
    for r in pt.sort_values("a", ascending=False).head(15).itertuples(index=False):
        numbers["pt"][snake(r.PT)] = {
            "a": int(r.a),
            "ror": rnd(r.ROR), "ci_low": rnd(r.ROR_CI_low), "ci_high": rnd(r.ROR_CI_high),
            "prr": rnd(r.PRR), "ic025": rnd(r.IC025),
        }
    tto_by_pt = {snake(r["PT"]): r for r in tto.get("by_PT", [])}
    for key, entry in numbers["pt"].items():
        if key in tto_by_pt and tto_by_pt[key]["median_days"] == tto_by_pt[key]["median_days"]:
            entry["tto_median"] = round(tto_by_pt[key]["median_days"])

    numbers["soc"] = {}
    for r in soc.sort_values("a", ascending=False).head(10).itertuples(index=False):
        numbers["soc"][snake(r.SOC_name)] = {
            "a": int(r.a), "ror": rnd(r.ROR), "ci_low": rnd(r.ROR_CI_low),
            "ci_high": rnd(r.ROR_CI_high), "prr": rnd(r.PRR),
        }

    numbers["deaths_by_pt"] = {
        snake(r["PT"]): int(r["death_DE"]) for r in ctx["context"] if int(r["death_DE"]) > 0}

    figdir = os.path.join(out, "figures")
    figures = []
    for name, caption in [
        ("fig1_pt_ror.png", "Reporting odds ratios with 95% confidence intervals for the most frequently reported preferred terms"),
        ("fig2_soc_ror.png", "Reporting odds ratios with 95% confidence intervals for system organ classes"),
        ("fig3_tto.png", "Distribution of time to onset from the first recorded dose"),
        ("fig4_reports_by_year.png", "Number of reports by calendar year"),
    ]:
        p = os.path.join(figdir, name)
        if os.path.isfile(p):
            figures.append({"path": p.replace("\\", "/"), "caption": caption})

    today = dt.date.today().isoformat()
    title = args.title or (
        "Real-world pharmacovigilance of %s: a disproportionality analysis of the "
        "FDA Adverse Event Reporting System, %s" % (args.drug, args.tag))
    result = {
        "_instructions": [
            "全部数字由 export_results.py 从 phase 1-4 的产物读出，未做推测。",
            "numbers 是数字白名单：正文出现的每个数字都必须在这里，validate.py 会核对。",
            "pt / soc 为嵌套结构，键名是 PT/SOC 名称的 snake_case 形式。",
            "作者、单位、伦理与数据可得性声明需人工补齐，不在此文件内生成。",
        ],
        "meta": {
            "title": title,
            "author": args.author,
            "date": today,
            "drug": args.drug,
            "condition": args.condition,
            "data_source": "FDA Adverse Event Reporting System (FAERS), %s" % args.tag,
            "period": args.tag,
        },
        "numbers": numbers,
        "tables": [
            {"path": t1_path.replace("\\", "/"),
             "caption": "Fifteen most frequently reported preferred terms, %s" % args.tag},
            {"path": t2_path.replace("\\", "/"),
             "caption": "System organ class disproportionality analysis, %s" % args.tag,
             "max_rows": 40},
        ],
        "figures": figures,
    }
    path = write_json(os.path.join(out, "results_faers.json"), result)
    print("[export] %s" % path)
    print("[export] numbers=%d PT=%d SOC=%d figures=%d" % (
        len(numbers), len(numbers["pt"]), len(numbers["soc"]), len(figures)))


if __name__ == "__main__":
    main()
