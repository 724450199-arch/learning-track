# coding: utf-8
"""Phase 2 - PT-level disproportionality: ROR, PRR, BCPNN and BH-FDR.

Four-cell table per MedDRA preferred term, counted once per report:

    a = drug + event      b = drug + other event
    c = no drug + event   d = no drug + other event

All three metrics must agree before a term is called a signal in the paper;
the composite flag is what the manuscript uses.

Usage:
    python signal.py --db faers_all.duckdb --cohort work/inclisiran/cohort.duckdb ^
        --outdir work/inclisiran --tag 2021Q1_2026Q3 --label 英克司兰
"""
from __future__ import annotations

import argparse
import os

import pandas as pd

from common import (attach_cohort, bcpnn, bh_fdr, cohort_meta, connect_main,
                    ensure_dir, ror_prr, write_json)


def compute(con, min_a=2, min_a_signal=3, min_strong_a=10, min_strong_ror=2.0):
    n_drug = con.execute("SELECT count(*) FROM ch.drug_reports").fetchone()[0]
    n_total = con.execute("SELECT count(*) FROM report").fetchone()[0]
    n_other = n_total - n_drug
    all_pt = con.execute("SELECT pt, n FROM pt_counts").df()
    drug_pt = con.execute("SELECT pt, a FROM ch.drug_pt_counts").df()

    df = all_pt.merge(drug_pt, on="pt", how="left")
    df["a"] = df["a"].fillna(0).astype(int)
    df = df[df["a"] >= min_a].copy()
    df["c"] = df["n"] - df["a"]
    df["b"] = n_drug - df["a"]
    df["d"] = n_other - df["c"]

    rows = []
    for r in df.itertuples(index=False):
        a, b, c, d = int(r.a), int(r.b), int(r.c), int(r.d)
        if min(a, b, c, d) < 0:
            continue
        rows.append({"PT": r.pt, "a": a, "b": b, "c": c, "d": d,
                     **ror_prr(a, b, c, d), **bcpnn(a, b, c, d)})

    res = pd.DataFrame(rows)
    res["q_value_BH"] = bh_fdr(res["p_value"].tolist())
    res["signal_ROR"] = (res["ROR_CI_low"] > 1) & (res["a"] >= min_a_signal)
    res["signal_PRR"] = ((res["PRR"] >= 2) & (res["chi2_yates"] >= 4)
                         & (res["a"] >= min_a_signal))
    res["signal_BCPNN"] = (res["IC025"] > 0) & (res["a"] >= min_a_signal)
    res["signal_composite"] = res["signal_ROR"] & res["signal_BCPNN"]
    res = res.sort_values(["a", "ROR"], ascending=[False, False]).reset_index(drop=True)

    strong = res[(res["a"] >= min_strong_a) & (res["ROR"] >= min_strong_ror)
                 & (res["q_value_BH"] < 0.05)]
    return res, strong, {
        "n_drug": int(n_drug), "n_other": int(n_other), "n_total": int(n_total),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True)
    ap.add_argument("--cohort", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    ap.add_argument("--label", default="该药")
    ap.add_argument("--min-a", type=int, default=2,
                    help="minimum reports for a PT to enter the output table")
    ap.add_argument("--min-a-signal", type=int, default=3,
                    help="minimum reports for a PT to be called a signal")
    args = ap.parse_args()

    ensure_dir(args.outdir)
    con = connect_main(args.db)
    attach_cohort(con, args.cohort)
    res, strong, base = compute(con, min_a=args.min_a,
                               min_a_signal=args.min_a_signal)
    con.close()
    meta = cohort_meta(args.cohort)

    csv = os.path.join(args.outdir, "pt_signals.csv")
    xlsx = os.path.join(args.outdir, "pt_signals.xlsx")
    md = os.path.join(args.outdir, "pt_signals.md")
    res.to_csv(csv, index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame([{**base, "period": args.tag, "n_pt": len(res),
                       "n_ror_sig": int(res["signal_ROR"].sum()),
                       "n_prr_sig": int(res["signal_PRR"].sum()),
                       "n_bcpnn_sig": int(res["signal_BCPNN"].sum()),
                       "n_composite_sig": int(res["signal_composite"].sum()),
                       "n_strong_sig": len(strong)}]).to_excel(
            w, sheet_name="summary", index=False)
        res.to_excel(w, sheet_name="all_PTs", index=False)
        res[res["signal_ROR"]].to_excel(w, sheet_name="signals_ROR", index=False)
        res[res["signal_composite"]].to_excel(
            w, sheet_name="signals_composite", index=False)
        strong.to_excel(w, sheet_name="strong_signals", index=False)

    lines = ["# %s FAERS PT 级信号（%s）" % (args.label, args.tag), "",
             "## 方法",
             "- 数据源：FAERS ASCII 全季度合并，按 caseid 保留最新 caseversion",
             "- 药物识别：drugname 命中检索式 **`%s`**（role=%s）" % (
                 meta.get("drug_regex", ""), meta.get("role", "all")),
             "- a=用药且发生该 PT 的报告数；b=用药未发生；c=未用药且发生；d=未用药未发生",
             "- ROR 95%CI 用 Altman 公式；PRR χ² 用 Yates 校正；零格加 0.5",
             "- BCPNN：IC025 = E(IC) − 2√V(IC)，收缩项 γ=0.5",
             "- 信号判据：ROR 为 a≥%d 且 CI 下限>1；PRR 为 a≥%d、PRR≥2、χ²≥4；"
             "BCPNN 为 a≥%d 且 IC025>0；q 为 BH-FDR" % (
                 args.min_a_signal, args.min_a_signal, args.min_a_signal),
             "", "## 概况", "",
             "- 目标药报告：**%d**；其他药物报告：**%d**" % (base["n_drug"], base["n_other"]),
             "- a≥%d 的 PT：%d；ROR 信号：%d；PRR 信号：%d；BCPNN 信号：%d；"
             "ROR∧BCPNN：%d" % (args.min_a, len(res), int(res["signal_ROR"].sum()),
                                int(res["signal_PRR"].sum()),
                                int(res["signal_BCPNN"].sum()),
                                int(res["signal_composite"].sum())),
             "- 强信号（a≥10、ROR≥2、q<0.05）：%d" % len(strong),
             "", "## Top 30（按 a）", "",
             "| PT | a | b | c | d | ROR (95%CI) | PRR | IC025 | q(FDR) | ROR | PRR | BCPNN |",
             "|---|---:|---:|---:|---:|---|---:|---:|---:|:---:|:---:|:---:|"]
    for r in res.head(30).itertuples(index=False):
        lines.append("| %s | %d | %d | %d | %d | %.2f (%.2f–%.2f) | %.2f | %.2f | %.3g | %s | %s | %s |" % (
            r.PT, r.a, r.b, r.c, r.d, r.ROR, r.ROR_CI_low, r.ROR_CI_high, r.PRR,
            r.IC025, r.q_value_BH,
            "✔" if r.signal_ROR else "", "✔" if r.signal_PRR else "",
            "✔" if r.signal_BCPNN else ""))
    lines += ["", "> 报告比例失衡不等于发生率或因果关系。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    summary = {
        "phase": 2, "tag": args.tag, "label": args.label, **base,
        "n_pt": int(len(res)),
        "n_ror": int(res["signal_ROR"].sum()),
        "n_prr": int(res["signal_PRR"].sum()),
        "n_bcpnn": int(res["signal_BCPNN"].sum()),
        "n_composite": int(res["signal_composite"].sum()),
        "n_strong": int(len(strong)),
        "signals": res[res["signal_composite"]].head(100)[
            ["PT", "a", "ROR", "ROR_CI_low", "ROR_CI_high", "PRR", "IC025",
             "q_value_BH"]].to_dict("records"),
        "top_by_a": res.head(15)[
            ["PT", "a", "ROR", "ROR_CI_low", "ROR_CI_high", "PRR", "IC025",
             "q_value_BH"]].to_dict("records"),
    }
    write_json(os.path.join(args.outdir, "pt_signals.json"), summary)

    print("[PT] n_drug=%d n_other=%d PT(a>=%d)=%d ROR=%d PRR=%d BCPNN=%d composite=%d" % (
        base["n_drug"], base["n_other"], args.min_a, len(res),
        summary["n_ror"], summary["n_prr"], summary["n_bcpnn"],
        summary["n_composite"]))
    print(res.head(8)[["PT", "a", "ROR", "ROR_CI_low", "IC025", "q_value_BH"]]
          .to_string(index=False))
    print("[PT] wrote %s" % xlsx)


if __name__ == "__main__":
    main()
