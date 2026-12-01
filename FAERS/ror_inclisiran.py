# coding: utf-8
"""Minimal disproportionality (ROR/PRR) analysis for inclisiran in a merged FAERS quarter.

Input : ../FAERS-data-toolkit/FAERSdataMerge/faersDataLightGBM.csv
Output: ../output/inclisiran_ror_<quarter>.csv / .xlsx / _report.md

Four-cell table per MedDRA PT (report-level dedup by caseid):
    a = drug+event, b = drug+other event, c = no-drug+event, d = no-drug+other event
A 0.5 continuity correction is applied when any cell is zero.
"""
import argparse
import math
import os
import re

import numpy as np
import pandas as pd

DEFAULT_INPUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "FAERS-data-toolkit", "FAERSdataMerge", "faersDataLightGBM.csv")
DEFAULT_OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
DRUG_PATTERN = re.compile(r"inclisiran|leqvio")


def ror_prr(a, b, c, d):
    """Return dict of ROR, 95% CI, PRR and Yates-corrected chi-square."""
    cells = [a, b, c, d]
    corrected = any(x == 0 for x in cells)
    if corrected:
        a, b, c, d = [x + 0.5 for x in cells]
    ror = (a * d) / (b * c)
    se = math.sqrt(1.0 / a + 1.0 / b + 1.0 / c + 1.0 / d)
    ror_lo = math.exp(math.log(ror) - 1.96 * se)
    ror_hi = math.exp(math.log(ror) + 1.96 * se)
    prr = (a / (a + b)) / (c / (c + d))
    n = a + b + c + d
    chi2 = n * (abs(a * d - b * c) - n / 2.0) ** 2 / ((a + b) * (c + d) * (a + c) * (b + d))
    return {
        "ROR": ror, "ROR_CI_low": ror_lo, "ROR_CI_high": ror_hi,
        "PRR": prr, "chi2_yates": chi2, "corrected_0.5": corrected,
    }


def analyze(df, min_a=2):
    df = df.copy()
    df["report_id"] = df["caseid"].fillna(df["primaryid"])
    df["drugname"] = df["drugname"].astype(str).str.lower()
    df["pt"] = df["pt"].astype(str).str.strip().str.lower()
    df = df[(df["pt"] != "") & (df["pt"] != "nan")]

    is_drug = df["drugname"].str.contains(DRUG_PATTERN, regex=True, na=False)
    drug_reports = set(df.loc[is_drug, "report_id"])
    all_reports = set(df["report_id"])
    other_reports = all_reports - drug_reports
    n_drug, n_other = len(drug_reports), len(other_reports)

    drug_events = df[is_drug].groupby("pt")["report_id"].nunique()
    other_events = df[~is_drug].groupby("pt")["report_id"].nunique()

    rows = []
    for pt, a in drug_events.items():
        c = int(other_events.get(pt, 0))
        b, d = n_drug - int(a), n_other - c
        stats = ror_prr(int(a), b, c, d)
        rows.append({
            "PT": pt, "a": int(a), "b": b, "c": c, "d": d,
            **stats,
            "signal_ROR": bool(stats["ROR_CI_low"] > 1 and int(a) >= 3),
            "signal_PRR": bool(stats["PRR"] >= 2 and stats["chi2_yates"] >= 4 and int(a) >= 3),
        })

    result = pd.DataFrame(rows)
    if result.empty:
        return result, n_drug, n_other
    result = result[result["a"] >= min_a].sort_values(["a", "ROR"], ascending=False)
    return result.reset_index(drop=True), n_drug, n_other


def write_outputs(result, n_drug, n_other, quarter, outdir):
    os.makedirs(outdir, exist_ok=True)
    csv_path = os.path.join(outdir, "inclisiran_ror_%s.csv" % quarter)
    xlsx_path = os.path.join(outdir, "inclisiran_ror_%s.xlsx" % quarter)
    md_path = os.path.join(outdir, "inclisiran_ror_%s_report.md" % quarter)

    display = result.copy()
    for col in ["ROR", "ROR_CI_low", "ROR_CI_high", "PRR", "chi2_yates"]:
        display[col] = display[col].map(lambda x: round(float(x), 3))
    display.to_csv(csv_path, index=False, encoding="utf-8-sig")

    summary = pd.DataFrame({
        "item": ["data quarter", "matched drug", "drug reports", "other reports",
                 "PTs with a>=2", "ROR signals (a>=3, lower CI>1)", "PRR signals (a>=3, PRR>=2, chi2>=4)"],
        "value": [quarter, "inclisiran / leqvio", n_drug, n_other,
                  len(result), int(result["signal_ROR"].sum()) if len(result) else 0,
                  int(result["signal_PRR"].sum()) if len(result) else 0],
    })
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="summary", index=False)
        display.to_excel(writer, sheet_name="all_PTs", index=False)
        top = display[display["signal_ROR"] | display["signal_PRR"]].copy()
        if top.empty:
            top = display.head(20)
        top.to_excel(writer, sheet_name="signals", index=False)

    lines = [
        "# 英克司兰 FAERS 信号检测（%s）" % quarter,
        "",
        "## 方法",
        "- 数据源：FAERS ASCII 季度数据，经 FAERS-data-toolkit 预处理合并。",
        "- 药物识别：`drugname` 包含 `inclisiran` 或 `leqvio`（已转小写）。",
        "- 报告去重：按 `caseid`（缺失时回退 `primaryid`）。",
        "- 四格表：a=用药且发生该PT的报告数；b=用药且发生其他PT；c=未用药且发生该PT；d=未用药且发生其他PT。",
        "- ROR=(a×d)/(b×c)，95%CI=exp(log(ROR)±1.96×√(1/a+1/b+1/c+1/d))；PRR=[a/(a+b)]/[c/(c+d)]，χ²用Yates校正。",
        "- 零格时四格均加0.5校正；ROR信号判据：a≥3且95%CI下限>1；PRR信号判据：a≥3、PRR≥2、χ²≥4。",
        "",
        "## 概况",
        "- 英克司兰报告数：%d；其他药物报告数：%d" % (n_drug, n_other),
        "- a≥2 的 PT 数：%d；ROR 信号数：%d；PRR 信号数：%d" % (
            len(result), int(result["signal_ROR"].sum()) if len(result) else 0,
            int(result["signal_PRR"].sum()) if len(result) else 0),
        "",
        "## Top 20（按报告数 a 排序）",
        "",
    ]
    if len(result):
        lines.append("| PT | a | b | c | d | ROR (95%CI) | PRR | χ² | ROR信号 | PRR信号 |")
        lines.append("|---|---:|---:|---:|---:|---|---:|---:|:---:|:---:|")
        for _, r in result.head(20).iterrows():
            lines.append("| %s | %d | %d | %d | %d | %.2f (%.2f–%.2f) | %.2f | %.1f | %s | %s |" % (
                r["PT"], r["a"], r["b"], r["c"], r["d"],
                r["ROR"], r["ROR_CI_low"], r["ROR_CI_high"], r["PRR"], r["chi2_yates"],
                "✔" if r["signal_ROR"] else "", "✔" if r["signal_PRR"] else ""))
    else:
        lines.append("（无 a≥2 的 PT）")
    lines += ["", "> 注意：单季度数据仅作方法演示；正式信号检测需跨季度合并、去重并做敏感性分析。", ""]
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    return csv_path, xlsx_path, md_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=DEFAULT_INPUT)
    parser.add_argument("--outdir", default=DEFAULT_OUTDIR)
    parser.add_argument("--quarter", default="2026Q3")
    parser.add_argument("--min-a", type=int, default=2)
    args = parser.parse_args()

    df = pd.read_csv(args.input, low_memory=False, on_bad_lines="skip")
    print("Loaded %d rows from %s" % (len(df), args.input), flush=True)
    result, n_drug, n_other = analyze(df, min_a=args.min_a)
    print("Drug reports=%d, other reports=%d, PTs(a>=%d)=%d" % (
        n_drug, n_other, args.min_a, len(result)), flush=True)
    paths = write_outputs(result, n_drug, n_other, args.quarter, args.outdir)
    for p in paths:
        print("Wrote %s" % p, flush=True)
    if len(result):
        print(result.head(10)[["PT", "a", "ROR", "ROR_CI_low", "PRR"]].to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
