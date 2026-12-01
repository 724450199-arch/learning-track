# coding: utf-8
"""Use all 7 FAERS ASCII tables to add outcomes, reporter source and indication context.

Tables: DEMO/DRUG/REAC (signal), THER (TTO), OUTC (seriousness), RPSR (reporter), INDI (indication).
Adds ToolUniverse-style Signal Score = PRR x severity weight x log10(case_count+1).

Usage: python case_context.py [--quarter 2026Q3]
"""
import argparse
import math
import os

import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "FAERS-data-toolkit", "FAERSdata")
MERGED = os.path.join(BASE, "FAERS-data-toolkit", "FAERSdataMerge", "faersDataLightGBM.csv")
OUTDIR = os.path.join(BASE, "output")
DRUG_RE = r"inclisiran|leqvio"
SEVERITY = {"DE": 10, "LT": 8, "HO": 5, "DS": 5, "CA": 3, "RI": 3, "OT": 3}
HCP_CODES = {"HP", "PH", "MD"}   # FAERS 2026Q3 RPSR codes actually seen: CSM/HP/FGN/OTH/SDY
CONSUMER_CODES = {"CSM", "CN"}


def read_csv(path, **kw):
    return pd.read_csv(path, dtype=str, keep_default_na=False, low_memory=False,
                       on_bad_lines="skip", **kw)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quarter", default="2026Q3")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--outdir", default=OUTDIR)
    args = ap.parse_args()
    q = args.quarter

    merged = read_csv(MERGED, usecols=["primaryid", "caseid", "drug_seq", "drugname", "pt"])
    inc = merged[merged["drugname"].str.lower().str.contains(DRUG_RE, regex=True, na=False)]
    pt_to_ids = inc.groupby("pt")["primaryid"].apply(set).to_dict()
    inc_drugs = inc[["primaryid", "drug_seq"]].drop_duplicates()
    print("Inclisiran rows=%d, reports=%d" % (len(inc), inc["primaryid"].nunique()), flush=True)

    tag = q[2:]  # 2026Q3 -> 26Q3, matching FDA file naming
    outc = read_csv(os.path.join(DATA, "OUTC%s.csv" % tag))
    rpsr = read_csv(os.path.join(DATA, "RPSR%s.csv" % tag))
    indi = read_csv(os.path.join(DATA, "INDI%s.csv" % tag))

    outc_by_id = outc.groupby("primaryid")["outc_cod"].apply(set).to_dict()
    rpsr_by_id = rpsr.groupby("primaryid")["rpsr_cod"].apply(set).to_dict()
    indi_join = indi.merge(inc_drugs, left_on=["primaryid", "indi_drug_seq"],
                           right_on=["primaryid", "drug_seq"], how="inner")
    indi_by_id = indi_join.groupby("primaryid")["indi_pt"].apply(list).to_dict()

    ror = read_csv(os.path.join(args.outdir, "inclisiran_ror_%s.csv" % q))
    ror["a"] = pd.to_numeric(ror["a"], errors="coerce")
    ror["PRR"] = pd.to_numeric(ror["PRR"], errors="coerce")
    top = ror.sort_values("a", ascending=False).head(args.top)

    rows = []
    for _, r in top.iterrows():
        pt, n, prr = r["PT"], int(r["a"]), float(r["PRR"])
        ids = pt_to_ids.get(pt, set())
        codes = [c for i in ids for c in outc_by_id.get(i, set())]
        src = [c for i in ids for c in rpsr_by_id.get(i, set())]
        inds = [x for i in ids for x in indi_by_id.get(i, [])]
        worst = max([SEVERITY[c] for c in codes], default=1)
        score = prr * worst * math.log10(n + 1) if prr and n else 0
        rows.append({
            "PT": pt, "cases": n, "PRR": round(prr, 3),
            "death_DE": codes.count("DE"), "life_threat_LT": codes.count("LT"),
            "hospital_HO": codes.count("HO"), "serious_any": len(set(codes) & set(SEVERITY)),
            "HCP_reports": sum(1 for i in ids if set(rpsr_by_id.get(i, set())) & HCP_CODES),
            "consumer_reports": sum(1 for i in ids if set(rpsr_by_id.get(i, set())) & CONSUMER_CODES),
            "top_indication": pd.Series(inds).value_counts().index[0] if inds else "",
            "severity_weight": worst, "signal_score": round(score, 1),
        })
    df = pd.DataFrame(rows)

    os.makedirs(args.outdir, exist_ok=True)
    xlsx = os.path.join(args.outdir, "case_context_%s.xlsx" % q)
    md = os.path.join(args.outdir, "case_context_%s.md" % q)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        df.to_excel(w, sheet_name="pt_context", index=False)
    lines = ["# 英克司兰 FAERS 多表上下文分析（%s）" % q, "",
             "## 数据源", "- DEMO/DRUG/REAC：信号；THER：TTO/疗程；OUTC：严重结局；RPSR：报告人；INDI：适应症", "",
             "## 结果（按报告数 Top %d）" % len(df), "",
             "| PT | n | PRR | 死亡 | 致死/危及生命 | 住院 | 严重任一 | 医务报告 | 消费者报告 | 主要适应症 | Signal Score |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
    for _, r in df.iterrows():
        lines.append("| %s | %d | %.2f | %d | %d | %d | %d | %d | %d | %s | %.1f |" % (
            r["PT"], r["cases"], r["PRR"], r["death_DE"], r["life_threat_LT"], r["hospital_HO"],
            r["serious_any"], r["HCP_reports"], r["consumer_reports"], r["top_indication"], r["signal_score"]))
    lines += ["", "Signal Score = PRR × 严重度权重(死亡10/危及生命8/住院或残疾5/其他严重3/无1) × log10(n+1)。",
              "INDI 用于适应症混杂控制与活性对照选择；RPSR 用于 HCP-only 敏感性分析。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote %s" % xlsx, flush=True)
    print("Wrote %s" % md, flush=True)
    print(df.head(10).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
