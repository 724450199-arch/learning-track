# coding: utf-8
"""PT-focused FAERS analysis: single-PT ROR/PRR + dose-stratified signal + TTO status.

Methods added from the GitHub MD skills found in the search:
  - aipoch/medical-research-skills: single-SOC / PT-level deepening, TTO summary
  - Altio-AI/open-altio rules/time-to-onset.md: event_dt - earliest start_dt + 1 (first dose = day 1)
  - mims-harvard/ToolUniverse pharmacovigilance: dose-dependent vs idiosyncratic framing

Usage:
    python pt_dose_analysis.py --pt "injection site pain" [--drug "inclisiran|leqvio"]
"""
import argparse
import datetime as dt
import math
import os
import re

import numpy as np
import pandas as pd

DEFAULT_INPUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "FAERS-data-toolkit", "FAERSdataMerge", "faersDataLightGBM.csv")
DEFAULT_OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


def stats(a, b, c, d):
    cells = [a, b, c, d]
    corrected = any(x == 0 for x in cells)
    if corrected:
        a, b, c, d = [x + 0.5 for x in cells]
    ror = (a * d) / (b * c)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    prr = (a / (a + b)) / (c / (c + d))
    n = a + b + c + d
    chi2 = n * (abs(a * d - b * c) - n / 2) ** 2 / ((a + b) * (c + d) * (a + c) * (b + d))
    return {"a": int(a), "b": int(b), "c": int(c), "d": int(d),
            "ROR": ror, "ROR_low": math.exp(math.log(ror) - 1.96 * se),
            "ROR_high": math.exp(math.log(ror) + 1.96 * se), "PRR": prr,
            "chi2_yates": chi2, "corrected_0.5": corrected}


def norm_p(s):
    return str(s).strip().lower()


def dose_to_mg(amount, unit):
    try:
        amt = float(amount)
    except (TypeError, ValueError):
        return np.nan
    u = norm_p(unit)
    factor = {"mg": 1.0, "mcg": 0.001, "ug": 0.001, "g": 1000.0, "gm": 1000.0}
    return amt * factor.get(u, np.nan)


def ca_trend(doses, events, totals):
    """Cochran-Armitage trend test (normal approx, two-sided p)."""
    x = np.asarray(doses, dtype=float)
    a = np.asarray(events, dtype=float)
    n = np.asarray(totals, dtype=float)
    N, A = n.sum(), a.sum()
    if N == 0 or A == 0 or A == N or len(x) < 2:
        return None, None
    t = np.sum(x * (a - n * A / N))
    var = (A / N) * (1 - A / N) * (np.sum(n * x ** 2) - (np.sum(n * x) ** 2) / N)
    if var <= 0:
        return None, None
    z = t / math.sqrt(var)
    p = math.erfc(abs(z) / math.sqrt(2))
    return z, p


def tto_status(df, pt):
    """Compute median time-to-onset when start_dt exists; else explain why not."""
    cols = set(df.columns)
    if "start_dt" not in cols:
        return {
            "status": "SEE tto_analysis.py (THER table)",
            "reason": "The merged DRUG table has no start_dt; therapy dates live in THERyyQq.TXT "
                      "(START_DT, linked by primaryid + dsg_drug_seq). This script does not join THER.",
            "method_from_open_altio": "TTO = event_dt - earliest start_dt (per drug_seq) + 1; "
                                      "only exact dates known to the day; discard event before first dose; "
                                      "report median days + counts of missing reasons.",
            "action": "Run tto_analysis.py --quarter <Q> to compute TTO/duration from THER; "
                      "2026Q3 inclisiran result: median 93 days (27/143 records usable).",
        }, pd.DataFrame()
    work = df[["report_id", "drug_seq", "event_dt", "start_dt", "pt"]].copy()
    work["event"] = pd.to_datetime(work["event_dt"], format="%Y%m%d", errors="coerce")
    work["start"] = pd.to_datetime(work["start_dt"], format="%Y%m%d", errors="coerce")
    work = work.dropna(subset=["event", "start"])
    work = work[work["event"] >= work["start"]]
    work["tto"] = (work["event"] - work["start"]).dt.days + 1
    hit = work[norm_p(work["pt"]) == pt]
    vals = sorted(hit["tto"].tolist())
    if not vals:
        return {"status": "NO EXACT TTO for this PT", "n": 0}, pd.DataFrame()
    median = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2
    return {"status": "OK", "n": len(vals), "median_days": median,
            "min_days": min(vals), "max_days": max(vals)}, hit[["report_id", "drug_seq", "tto"]]


def analyze(df, pt, drug_regex):
    pt = norm_p(pt)
    df = df.copy()
    df["report_id"] = df["caseid"].fillna(df["primaryid"])
    df["drugname"] = df["drugname"].astype(str).str.lower()
    df["pt_norm"] = df["pt"].map(norm_p)
    is_drug = df["drugname"].str.contains(drug_regex, regex=True, na=False)

    other = df[~is_drug].groupby("report_id")["pt_norm"].apply(set)
    drug = df[is_drug].groupby("report_id")["pt_norm"].apply(set)
    n_other, n_drug = len(other), len(drug)
    c = sum(pt in pts for pts in other)
    d = n_other - c
    a = sum(pt in pts for pts in drug)
    b = n_drug - a
    overall = stats(a, b, c, d)

    # dose-stratified ROR (each stratum vs all non-drug background)
    dose_rows = []
    if "dose_amt" in df.columns:
        ddf = df[is_drug].copy()
        ddf["dose_mg"] = [dose_to_mg(v, u) for v, u in zip(ddf["dose_amt"], ddf.get("dose_unit", ""))]
        per_report = ddf.dropna(subset=["dose_mg"]).groupby("report_id")["dose_mg"].max()
        has_pt = drug.apply(lambda pts: pt in pts)
        uniq = sorted(per_report.unique())
        if len(uniq) > 10:
            bins = pd.qcut(per_report, 4, duplicates="drop")
            groups = {str(k): v.index for k, v in per_report.groupby(bins, observed=True)}
            scores = [float(str(k).split(",")[0].strip("(")) for k in groups]
        else:
            groups = {str(v): per_report[per_report == v].index for v in uniq}
            scores = [float(k) for k in groups]
        for (label, reports), score in zip(groups.items(), scores):
            a_s = int(sum(has_pt.get(r, False) for r in reports))
            b_s = len(reports) - a_s
            s = stats(a_s, b_s, c, d)
            dose_rows.append({"dose_group": label, "score_mg": score, **s})
    dose_df = pd.DataFrame(dose_rows)
    if len(dose_df) > 1:
        z, p = ca_trend(dose_df["score_mg"], dose_df["a"], dose_df["a"] + dose_df["b"])
    else:
        z, p = None, None

    # free-text dose verbatim and frequency profile
    ddf = df[is_drug]
    vbm_pt = ddf[ddf["pt_norm"] == pt].get("dose_vbm", pd.Series(dtype=str)).value_counts().head(10)
    vbm_all = ddf.get("dose_vbm", pd.Series(dtype=str)).value_counts().head(10)
    freq_pt = ddf[ddf["pt_norm"] == pt].get("dose_freq", pd.Series(dtype=str)).value_counts().head(10)

    tto, tto_detail = tto_status(df, pt)
    return {
        "pt": pt, "drug_reports": n_drug, "other_reports": n_other,
        "overall": overall, "dose_df": dose_df, "trend_z": z, "trend_p": p,
        "vbm_pt": vbm_pt, "vbm_all": vbm_all, "freq_pt": freq_pt,
        "tto": tto, "tto_detail": tto_detail,
    }


def write_outputs(res, outdir, quarter):
    os.makedirs(outdir, exist_ok=True)
    safe = re.sub(r"[^a-z0-9]+", "_", res["pt"]).strip("_")[:40]
    xlsx = os.path.join(outdir, "pt_analysis_%s_%s.xlsx" % (safe, quarter))
    md = os.path.join(outdir, "pt_analysis_%s_%s.md" % (safe, quarter))
    o = res["overall"]
    summary = pd.DataFrame([
        ("PT", res["pt"]), ("drug reports", res["drug_reports"]),
        ("other reports", res["other_reports"]),
        ("a / b / c / d", "%d / %d / %d / %d" % (o["a"], o["b"], o["c"], o["d"])),
        ("ROR (95%CI)", "%.3f (%.3f-%.3f)" % (o["ROR"], o["ROR_low"], o["ROR_high"])),
        ("PRR", round(o["PRR"], 3)), ("chi2 (Yates)", round(o["chi2_yates"], 3)),
        ("Cochran-Armitage Z", res["trend_z"]), ("trend p", res["trend_p"]),
        ("TTO status", res["tto"].get("status")),
    ], columns=["item", "value"])

    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        summary.to_excel(w, sheet_name="summary", index=False)
        res["dose_df"].to_excel(w, sheet_name="dose_strata", index=False) if len(res["dose_df"]) else \
            pd.DataFrame({"note": ["no usable dose_amt/dose_unit"]}).to_excel(w, sheet_name="dose_strata", index=False)
        res["vbm_pt"].rename("count_pt").to_frame().to_excel(w, sheet_name="dose_vbm_pt")
        res["vbm_all"].rename("count_all_drug").to_frame().to_excel(w, sheet_name="dose_vbm_all")
        res["freq_pt"].rename("count_pt").to_frame().to_excel(w, sheet_name="dose_freq_pt")
        pd.DataFrame([res["tto"]]).to_excel(w, sheet_name="tto", index=False)
        if len(res["tto_detail"]):
            res["tto_detail"].to_excel(w, sheet_name="tto_detail", index=False)

    lines = ["# PT 专项分析：%s（%s）" % (res["pt"], quarter), "",
             "## 1. 单 PT 信号（四格表，报告级去重）",
             "- 英克司兰报告 %d 份；其他药物报告 %d 份" % (res["drug_reports"], res["other_reports"]),
             "- a/b/c/d = %d/%d/%d/%d；ROR=%.3f (95%%CI %.3f–%.3f)；PRR=%.3f；χ²(Yates)=%.2f" % (
                 o["a"], o["b"], o["c"], o["d"], o["ROR"], o["ROR_low"], o["ROR_high"], o["PRR"], o["chi2_yates"]),
             "", "## 2. 剂量分层", ""]
    if len(res["dose_df"]):
        lines.append("| 剂量组(mg) | a | b | ROR (95%CI) | PRR |")
        lines.append("|---|---:|---:|---|---:|")
        for _, r in res["dose_df"].iterrows():
            lines.append("| %s | %d | %d | %.2f (%.2f–%.2f) | %.2f |" % (
                r["dose_group"], r["a"], r["b"], r["ROR"], r["ROR_low"], r["ROR_high"], r["PRR"]))
        if res["trend_p"] is not None:
            lines.append("- Cochran-Armitage 趋势检验：Z=%.3f，p=%.4g" % (res["trend_z"], res["trend_p"]))
        else:
            lines.append("- 剂量组不足（<2 组或零事件），未做趋势检验")
    else:
        lines.append("（无可用剂量数值；请检查 dose_amt/dose_unit 字段）")
    lines += ["", "## 3. 疗程 / 发生时间（TTO）", "",
              "- 状态：%s" % res["tto"].get("status"),
              "- 说明：%s" % res["tto"].get("reason", "—"),
              "- 方法：%s" % res["tto"].get("method_from_open_altio", "—"),
              "- 解读：合并宽表不含 start_dt，本脚本不做 TTO；给药开始日期在 THERyyQq.TXT，"
              "请运行 tto_analysis.py 计算（2026Q3 英克司兰：27/143 条可算，中位 93 天）。",
              "", "> 信号为报告比例失衡，不是发生率或因果关系。", ""]
    with open(md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return xlsx, md


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pt", required=True, help="MedDRA PT to analyze, e.g. 'injection site pain'")
    p.add_argument("--drug", default=r"inclisiran|leqvio")
    p.add_argument("--input", default=DEFAULT_INPUT)
    p.add_argument("--outdir", default=DEFAULT_OUTDIR)
    p.add_argument("--quarter", default="2026Q3")
    args = p.parse_args()
    df = pd.read_csv(args.input, low_memory=False, on_bad_lines="skip")
    print("Loaded %d rows" % len(df), flush=True)
    res = analyze(df, args.pt, args.drug)
    print("Overall: a/b/c/d=%d/%d/%d/%d ROR=%.3f PRR=%.3f" % (
        res["overall"]["a"], res["overall"]["b"], res["overall"]["c"], res["overall"]["d"],
        res["overall"]["ROR"], res["overall"]["PRR"]), flush=True)
    for path in write_outputs(res, args.outdir, args.quarter):
        print("Wrote %s" % path, flush=True)


if __name__ == "__main__":
    main()
