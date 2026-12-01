# coding: utf-8
"""FAERS time-to-onset (TTO) and therapy-duration analysis using the THER file.

FAERS ASCII quarterly zip DOES contain THERyyQq.TXT with START_DT / END_DT / DUR / DUR_COD
(linked to DRUG via primaryid + dsg_drug_seq). TTO is computed as:
    TTO = event_dt - earliest exact start_dt + 1   (first dose = day 1)
Only dates exact to the day and plausible are used; events before the first dose are dropped.
Partial dates (YYYYMM / YYYY) are counted as missing with a reason.

Usage:
    python tto_analysis.py [--ther FAERSdata/THER26Q3.csv] [--pt arthralgia]
"""
import argparse
import datetime as dt
import os
import re

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
MERGED = os.path.join(BASE, "FAERS-data-toolkit", "FAERSdataMerge", "faersDataLightGBM.csv")
THER = os.path.join(BASE, "FAERS-data-toolkit", "FAERSdata", "THER26Q3.csv")
OUTDIR = os.path.join(BASE, "output")
DRUG_RE = r"inclisiran|leqvio"
DUR_FACTOR = {"YR": 365.25, "MON": 30.44, "WK": 7.0, "DAY": 1.0,
              "HR": 1 / 24, "MIN": 1 / 1440, "SEC": 1 / 86400}


def strip_float_suffix(value):
    """FAERS CSVs written by pandas store YYYYMMDD as '20130315.0'."""
    s = "" if pd.isna(value) else str(value).strip()
    m = re.fullmatch(r"(\d+)\.0+", s)
    return m.group(1) if m else s


def parse_exact(value):
    """Return date object only for a complete, plausible YYYYMMDD date."""
    s = strip_float_suffix(value)
    if not re.fullmatch(r"\d{8}", s):
        return None
    try:
        d = dt.datetime.strptime(s, "%Y%m%d").date()
    except ValueError:
        return None
    if not dt.date(1900, 1, 1) <= d <= dt.date(2100, 12, 31):
        return None
    return d


def dur_days(value, code):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return np.nan
    return v * DUR_FACTOR.get(str(code).strip().upper(), np.nan)


def pick_col(cols, candidates):
    low = {c.lower(): c for c in cols}
    for name in candidates:
        if name in low:
            return low[name]
    return None


def prepare_ther(path):
    # dtype=str is essential: dates like 20130315 become 20130315.0 if pandas infers float
    raw = pd.read_csv(path, dtype=str, low_memory=False, on_bad_lines="skip", keep_default_na=False)
    raw.columns = [c.strip() for c in raw.columns]
    seq_col = pick_col(raw.columns, ["dsg_drug_seq", "drug_seq"])
    start_col = pick_col(raw.columns, ["start_dt", "start_dt_t"])
    end_col = pick_col(raw.columns, ["end_dt"])
    dur_col = pick_col(raw.columns, ["dur", "duration"])
    cod_col = pick_col(raw.columns, ["dur_cod", "dur_code"])
    print("THER columns: %s" % list(raw.columns), flush=True)
    if not seq_col or not start_col:
        raise SystemExit("THER file missing drug sequence or start_dt")

    out = raw.copy()
    out["_pid"] = raw[pick_col(raw.columns, ["primaryid"])].astype(str)
    out["_seq"] = raw[seq_col].astype(str).str.strip()
    out["_start_exact"] = out[start_col].map(parse_exact)
    out["_start_is_partial"] = out[start_col].map(
        lambda v: bool(strip_float_suffix(v)) and re.fullmatch(r"\d{4}(\d{2})?", strip_float_suffix(v)) is not None)
    out["_dur_days"] = [dur_days(v, c) for v, c in zip(
        out[dur_col] if dur_col else [""] * len(out),
        out[cod_col] if cod_col else [""] * len(out))]
    earliest = (out.dropna(subset=["_start_exact"])
                .groupby(["_pid", "_seq"])["_start_exact"].min())
    return out, earliest, end_col


def compute(merged, ther, earliest, pt=None):
    df = merged.copy()
    df["_pid"] = df["primaryid"].astype(str)
    df["_seq"] = df["drug_seq"].astype(str).str.strip()
    df["_event"] = df["event_dt"].map(parse_exact)
    df["_start"] = list(zip(df["_pid"], df["_seq"]))
    df["_start"] = df["_start"].map(earliest)
    df["_drug"] = df["drugname"].astype(str).str.lower().str.contains(DRUG_RE, regex=True, na=False)
    df["_pt"] = df["pt"].astype(str).str.strip().str.lower()

    sub = df[df["_drug"]].copy()
    if pt:
        sub = sub[sub["_pt"] == pt.strip().lower()]

    reason = []
    for _, r in sub.iterrows():
        if pd.isna(r["_event"]):
            reason.append("event_date_not_exact")
        elif pd.isna(r["_start"]):
            reason.append("start_date_missing_or_partial")
        elif (r["_event"] - r["_start"]).days < 1:
            reason.append("event_before_first_dose")
        else:
            reason.append("ok")
    sub["_reason"] = reason
    sub["_tto"] = [(r["_event"] - r["_start"]).days + 1 if r["_reason"] == "ok" else np.nan
                   for _, r in sub.iterrows()]

    # one row per drug record (primaryid + drug_seq), not per PT row
    rec = sub.drop_duplicates(["_pid", "_seq"]).copy()
    dur_map = ther.drop_duplicates(["_pid", "_seq"]).set_index(["_pid", "_seq"])["_dur_days"]
    rec["_dur_days"] = list(zip(rec["_pid"], rec["_seq"]))
    rec["_dur_days"] = rec["_dur_days"].map(dur_map)
    vals = sorted(rec["_tto"].dropna().tolist())
    def q(p):
        if not vals:
            return np.nan
        idx = p * (len(vals) - 1)
        lo, hi = int(idx), min(int(idx) + 1, len(vals) - 1)
        return vals[lo] + (vals[hi] - vals[lo]) * (idx - lo)
    summary = {
        "PT": pt or "(all inclisiran reports)",
        "inclisiran_drug_records": len(rec),
        "with_exact_TTO": len(vals),
        "missing_reason_counts": rec["_reason"].value_counts().to_dict(),
        "median_days": q(0.5), "q1_days": q(0.25), "q3_days": q(0.75),
        "min_days": min(vals) if vals else np.nan, "max_days": max(vals) if vals else np.nan,
        "with_duration": int(rec["_dur_days"].notna().sum()),
        "median_duration_days": float(np.median(rec["_dur_days"].dropna())) if rec["_dur_days"].notna().any() else np.nan,
    }
    return summary, rec, sub


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--merged", default=MERGED)
    p.add_argument("--ther", default=THER)
    p.add_argument("--outdir", default=OUTDIR)
    p.add_argument("--pt", default=None, help="optional single PT, e.g. arthralgia")
    p.add_argument("--quarter", default="2026Q3")
    args = p.parse_args()

    merged = pd.read_csv(args.merged, dtype=str, keep_default_na=False, low_memory=False,
                         on_bad_lines="skip",
                         usecols=["primaryid", "caseid", "drug_seq", "drugname", "pt", "event_dt"])
    print("Merged rows: %d" % len(merged), flush=True)
    ther, earliest, end_col = prepare_ther(args.ther)
    print("Drug records with exact start date: %d" % len(earliest), flush=True)

    overall, rec, sub = compute(merged, ther, earliest, None)
    print("Overall: %s" % overall, flush=True)

    pt_rows = []
    pts = [args.pt] if args.pt else (merged[merged["drugname"].astype(str).str.lower()
                                             .str.contains(DRUG_RE, regex=True, na=False)]["pt"]
                                     .astype(str).str.lower().value_counts().head(15).index.tolist())
    for pt in pts:
        s, _, _ = compute(merged, ther, earliest, pt)
        pt_rows.append(s)
    pt_df = pd.DataFrame(pt_rows)

    os.makedirs(args.outdir, exist_ok=True)
    xlsx = os.path.join(args.outdir, "tto_inclisiran_%s.xlsx" % args.quarter)
    md = os.path.join(args.outdir, "tto_inclisiran_%s.md" % args.quarter)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame([overall]).to_excel(w, sheet_name="overall", index=False)
        pt_df.to_excel(w, sheet_name="by_PT", index=False)
        rec[["_pid", "_seq", "_event", "_start", "_tto", "_reason", "_dur_days"]].head(20000).to_excel(
            w, sheet_name="records", index=False)

    o = overall
    lines = ["# 英克司兰 FAERS 疗程 / 发生时间（TTO）分析（%s）" % args.quarter, "",
             "## 数据来源与方法",
             "- 开始日期来自 THER%s.TXT 的 START_DT，通过 primaryid + dsg_drug_seq 关联 DRUG 表" % args.quarter[2:],
             "- 事件日期来自 DEMO 的 EVENT_DT；TTO = EVENT_DT − 最早 START_DT + 1（首次给药日记为第 1 天）",
             "- 仅使用**精确到日且合理**的日期（1900–2100）；事件早于首次给药的剔除；不完整日期(YYYYMM/YYYY)记为缺失并给出原因",
             "- 疗程 = THER 的 DUR × DUR_COD 换算为天（YR/MON/WK/DAY/HR/MIN/SEC）",
             "", "## 总体结果", "",
             "- 英克司兰药物记录：%d 条；可计算 TTO：%d 条" % (o["inclisiran_drug_records"], o["with_exact_TTO"]),
             "- TTO 中位数 **%.1f 天**（IQR %.1f–%.1f，范围 %s–%s）" % (
                 o["median_days"], o["q1_days"], o["q3_days"], o["min_days"], o["max_days"]),
             "- 有疗程(DUR)记录 %d 条；疗程中位数 **%.1f 天**" % (
                 o["with_duration"], o["median_duration_days"]),
             "- 缺失原因：%s" % o["missing_reason_counts"],
             "", "## 按 PT（Top 15）", "",
             "| PT | 可算 TTO 条数 | 中位天数 | IQR |", "|---|---:|---:|---|"]
    for _, r in pt_df.iterrows():
        lines.append("| %s | %d | %.1f | %.1f–%.1f |" % (
            r["PT"], r["with_exact_TTO"], r["median_days"], r["q1_days"], r["q3_days"]))
    lines += ["", "> TTO 为报告日期差，不等于真实潜伏期；大量日期缺失或不精确是 FAERS 的已知局限。", ""]
    with open(md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("Wrote %s" % xlsx, flush=True)
    print("Wrote %s" % md, flush=True)


if __name__ == "__main__":
    main()
