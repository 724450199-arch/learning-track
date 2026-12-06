# coding: utf-8
"""Phase 4 - clinical characterisation: demographics, serious outcomes, TTO,
case context (indication, reporter type, outcome by PT).

Every table is descriptive of the *reports*, not of patients: FAERS has no
denominator, so nothing here is an incidence.

Usage:
    python clinical.py --db faers_all.duckdb --cohort work/inclisiran/cohort.duckdb ^
        --outdir work/inclisiran --tag 2021Q1_2026Q3 --label 英克司兰 ^
        --approval-date 2020-01-01
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import re

import numpy as np
import pandas as pd

from common import (COUNTRY_CN, SERIOUS_CODES, attach_cohort, cohort_meta,
                    connect_main, ensure_dir, pct, write_json)


# --------------------------------------------------------------------- utils
def age_to_years(age, cod):
    s = str(age).strip()
    if not re.fullmatch(r"\d+(\.\d+)?", s):
        return None
    v = float(s)
    cod = str(cod).strip().upper()
    return {"YR": v, "MON": v / 12.0, "WK": v / 52.1775, "DY": v / 365.25,
            "HR": v / 8766.0}.get(cod)


def age_group(y):
    if y is None or pd.isna(y):
        return "未知"
    if y < 18:
        return "<18"
    if y < 45:
        return "18–44"
    if y < 65:
        return "45–64"
    if y < 75:
        return "65–74"
    return "≥75"


def strip_float(value):
    s = "" if pd.isna(value) else str(value).strip()
    m = re.fullmatch(r"(\d+)\.0+", s)
    return m.group(1) if m else s


def parse_exact(value):
    s = strip_float(value)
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
    f = {"YR": 365.25, "MON": 30.44, "WK": 7.0, "DAY": 1.0,
         "HR": 1 / 24, "MIN": 1 / 1440, "SEC": 1 / 86400}.get(str(code).strip().upper())
    return v * f if f is not None else np.nan


# -------------------------------------------------------------- demographics
def demographics(con, label, tag):
    df = con.execute("""
        SELECT r.report_id, r.age, r.age_cod, r.sex, r.reporter_country,
               r.occr_country, r.rept_dt
        FROM report r JOIN ch.drug_reports d ON d.report_id = r.report_id
    """).df()
    n_total = len(df)

    sex_map = {"M": "男", "F": "女", "UNK": "未知", "1": "男", "2": "女",
               "0": "未知", "": "缺失"}
    df["sex_cn"] = df["sex"].map(lambda x: sex_map.get(str(x).strip().upper(), "缺失"))

    df["age_years"] = [age_to_years(a, c) for a, c in zip(df["age"], df["age_cod"])]
    ages = df["age_years"].dropna()
    df["age_group"] = df["age_years"].map(age_group)

    df["country_code"] = df["reporter_country"].str.strip().str.upper()
    df.loc[df["country_code"] == "", "country_code"] = \
        df["occr_country"].str.strip().str.upper()
    df["country_cn"] = df["country_code"].map(
        lambda c: COUNTRY_CN.get(c, c if c else "未知"))

    outc = con.execute("""
        SELECT DISTINCT r.report_id, upper(trim(o.outc_cod)) AS outc_cod
        FROM outc_l o JOIN report r ON o.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
    """).df()
    serious_ids = set(outc.loc[outc["outc_cod"].isin(SERIOUS_CODES), "report_id"])
    df["serious"] = df["report_id"].isin(serious_ids)
    n_serious = int(df["serious"].sum())

    sex_df = pd.DataFrame([
        {"sex": k, "reports": int((df["sex_cn"] == k).sum()),
         "percent": round(pct(int((df["sex_cn"] == k).sum()), n_total), 1)}
        for k in ["女", "男", "未知", "缺失"] if (df["sex_cn"] == k).any()])

    age_order = ["<18", "18–44", "45–64", "65–74", "≥75", "未知"]
    age_df = pd.DataFrame([
        {"age_group": k, "reports": int((df["age_group"] == k).sum()),
         "percent": round(pct(int((df["age_group"] == k).sum()), n_total), 1)}
        for k in age_order])

    country_df = (df["country_cn"].value_counts()
                  .rename_axis("country").reset_index(name="reports"))
    country_df["percent"] = (country_df["reports"] / n_total * 100).round(1)

    serious_df = pd.DataFrame([
        {"serious": "严重报告" if k else "非严重报告",
         "reports": int(v), "percent": round(pct(int(v), n_total), 1)}
        for k, v in df["serious"].value_counts().items()])

    type_rows = []
    for code, name in SERIOUS_CODES.items():
        n = int(outc.loc[outc["outc_cod"] == code, "report_id"].nunique())
        type_rows.append({"outcome_code": code, "outcome": name, "reports": n,
                          "percent": round(pct(n, n_total), 1)})
    type_df = pd.DataFrame(type_rows)

    df["_year"] = df["rept_dt"].astype(str).str.strip().str[:4]
    mask = df["_year"].str.fullmatch(r"\d{4}")
    by_year = (df[mask].groupby("_year")
               .agg(reports=("report_id", "size"), serious=("serious", "sum"))
               .reset_index().rename(columns={"_year": "year"}))
    by_year["serious_percent"] = (by_year["serious"] / by_year["reports"] * 100).round(1)

    summary = pd.DataFrame([
        {"item": "period", "value": tag},
        {"item": "reports", "value": n_total},
        {"item": "serious_reports", "value": n_serious},
        {"item": "serious_percent", "value": round(pct(n_serious, n_total), 1)},
        {"item": "age_known", "value": len(ages)},
        {"item": "age_median", "value": round(float(ages.median()), 1) if len(ages) else ""},
        {"item": "age_q1", "value": round(float(ages.quantile(.25)), 1) if len(ages) else ""},
        {"item": "age_q3", "value": round(float(ages.quantile(.75)), 1) if len(ages) else ""},
        {"item": "age_min", "value": round(float(ages.min()), 1) if len(ages) else ""},
        {"item": "age_max", "value": round(float(ages.max()), 1) if len(ages) else ""},
    ])

    xlsx = os.path.join(con_outdir, "demographics.xlsx")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        summary.to_excel(w, sheet_name="summary", index=False)
        sex_df.to_excel(w, sheet_name="sex", index=False)
        age_df.to_excel(w, sheet_name="age_groups", index=False)
        country_df.to_excel(w, sheet_name="country", index=False)
        serious_df.to_excel(w, sheet_name="serious", index=False)
        type_df.to_excel(w, sheet_name="serious_by_type", index=False)
        by_year.to_excel(w, sheet_name="by_year", index=False)

    lines = ["# %s FAERS 人口学与严重性（%s）" % (label, tag), "",
             "- 报告：**%d** 份（按 caseid 去重，保留最新 caseversion）" % n_total,
             "- 严重报告：**%d** 份，占 **%.1f%%**" % (n_serious, pct(n_serious, n_total)),
             "- 年龄可计算：%d 份（%.1f%%）；中位 **%.1f 岁**（IQR %.1f–%.1f，范围 %.0f–%.0f）" % (
                 len(ages), pct(len(ages), n_total), ages.median(), ages.quantile(.25),
                 ages.quantile(.75), ages.min(), ages.max()),
             "", "## 性别", "", "| 性别 | 报告数 | 占比 |", "|---|---:|---:|"]
    for r in sex_df.itertuples(index=False):
        lines.append("| %s | %d | %.1f%% |" % (r.sex, r.reports, r.percent))
    lines += ["", "## 年龄组", "", "| 年龄组 | 报告数 | 占比 |", "|---|---:|---:|"]
    for r in age_df.itertuples(index=False):
        lines.append("| %s | %d | %.1f%% |" % (r.age_group, r.reports, r.percent))
    lines += ["", "## 报告国家/地区（Top 15）", "", "| 国家/地区 | 报告数 | 占比 |",
              "|---|---:|---:|"]
    for r in country_df.head(15).itertuples(index=False):
        lines.append("| %s | %d | %.1f%% |" % (r.country, r.reports, r.percent))
    lines += ["", "## 严重结局", "", "| 类别 | 报告数 | 占比 |", "|---|---:|---:|"]
    for r in serious_df.itertuples(index=False):
        lines.append("| %s | %d | %.1f%% |" % (r.serious, r.reports, r.percent))
    lines += ["", "| 结局类型 | 报告数 | 占全部报告 |", "|---|---:|---:|"]
    for r in type_df.itertuples(index=False):
        lines.append("| %s (%s) | %d | %.1f%% |" % (
            r.outcome, r.outcome_code, r.reports, r.percent))
    lines += ["", "## 按报告年份", "", "| 年份 | 报告数 | 严重报告 | 严重占比 |",
              "|---|---:|---:|---:|"]
    for r in by_year.itertuples(index=False):
        lines.append("| %s | %d | %d | %.1f%% |" % (
            r.year, r.reports, r.serious, r.serious_percent))
    lines += ["", "> 严重报告 = OUTC 中出现 DE/LT/HO/DS/CA/RI/OT 任一结局；",
              "> 同一报告可有多种结局，各类型占比之和可超过严重报告占比。", ""]
    with open(os.path.join(con_outdir, "demographics.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    summary_dict = dict(zip(summary["item"], summary["value"]))
    result = {
        "phase": 4, "tag": tag, "label": label,
        "reports": n_total, "serious_reports": n_serious,
        "serious_percent": round(pct(n_serious, n_total), 1),
        "age_known": int(len(ages)),
        "age_median": float(ages.median()) if len(ages) else None,
        "age_q1": float(ages.quantile(.25)) if len(ages) else None,
        "age_q3": float(ages.quantile(.75)) if len(ages) else None,
        "sex": sex_df.to_dict("records"),
        "age_groups": age_df.to_dict("records"),
        "country": country_df.to_dict("records"),
        "serious_by_type": type_df.to_dict("records"),
        "by_year": by_year.to_dict("records"),
        "summary": {k: (v.item() if hasattr(v, "item") else v)
                    for k, v in summary_dict.items()},
    }
    print("[demographics] reports=%d serious=%d (%.1f%%) age_median=%s" % (
        n_total, n_serious, pct(n_serious, n_total),
        round(float(ages.median()), 1) if len(ages) else None))
    return result


# ---------------------------------------------------------------------- TTO
def tto_analysis(con, label, tag, drug_filter, approval):
    rec = con.execute("""
        SELECT r.report_id, r.event_dt, d.drug_seq, d.drugname,
               t.start_dt, t.dur, t.dur_cod
        FROM drug_l d
        JOIN report r ON d.primaryid = r.primaryid
        JOIN ch.drug_reports dr ON dr.report_id = r.report_id
        LEFT JOIN ther_l t ON t.primaryid = d.primaryid
                               AND t.dsg_drug_seq = d.drug_seq
        WHERE %s
    """ % drug_filter).df()
    rec["_event"] = rec["event_dt"].map(parse_exact)
    rec["_start"] = rec["start_dt"].map(parse_exact)
    rec["_dur_days"] = [dur_days(v, c) for v, c in zip(rec["dur"], rec["dur_cod"])]

    starts = (rec.dropna(subset=["_start"])
              .groupby(["report_id", "drug_seq"])["_start"].min().rename("_first"))
    rec = rec.merge(starts, left_on=["report_id", "drug_seq"], right_index=True, how="left")

    reason, tto = [], []
    for _, r in rec.iterrows():
        event, first = r["_event"], r["_first"]
        if pd.isna(event):
            reason.append("event_date_not_exact")
            tto.append(np.nan)
        elif pd.isna(first):
            reason.append("start_date_missing_or_partial")
            tto.append(np.nan)
        elif first < approval or event < approval:
            reason.append("date_before_approval")
            tto.append(np.nan)
        elif (event - first).days < 1:
            reason.append("event_before_first_dose")
            tto.append(np.nan)
        else:
            reason.append("ok")
            tto.append((event - first).days + 1)
    rec["_reason"] = reason
    rec["_tto"] = tto

    one = rec.drop_duplicates(["report_id", "drug_seq"]).copy()
    vals = sorted(one["_tto"].dropna().tolist())

    def q(p):
        if not vals:
            return np.nan
        idx = p * (len(vals) - 1)
        lo, hi = int(idx), min(int(idx) + 1, len(vals) - 1)
        return vals[lo] + (vals[hi] - vals[lo]) * (idx - lo)

    overall = {
        "period": tag,
        "drug_records": len(one),
        "with_exact_TTO": len(vals),
        "missing_reason_counts": one["_reason"].value_counts().to_dict(),
        "median_days": q(0.5), "q1_days": q(0.25), "q3_days": q(0.75),
        "min_days": min(vals) if vals else np.nan,
        "max_days": max(vals) if vals else np.nan,
        "with_duration": int(one["_dur_days"].notna().sum()),
        "median_duration_days": float(np.median(one["_dur_days"].dropna()))
        if one["_dur_days"].notna().any() else np.nan,
    }

    pt_pairs = con.execute("""
        SELECT r.report_id, d.drug_seq, lower(trim(x.pt)) AS pt
        FROM drug_l d
        JOIN report r ON d.primaryid = r.primaryid
        JOIN ch.drug_reports dr ON dr.report_id = r.report_id
        JOIN reac_l x ON x.primaryid = d.primaryid
        WHERE %s
    """ % drug_filter).df()
    joined = pt_pairs.merge(one[["report_id", "drug_seq", "_tto", "_dur_days", "_reason"]],
                            on=["report_id", "drug_seq"], how="left")
    top_pts = (joined.groupby("pt")["report_id"].nunique()
               .sort_values(ascending=False).head(15).index.tolist())
    rows = []
    for pt in top_pts:
        sub = joined[joined["pt"] == pt].drop_duplicates(["report_id", "drug_seq"])
        v = sorted(sub["_tto"].dropna().tolist())
        if v:
            rows.append({"PT": pt, "with_exact_TTO": len(v), "median_days": float(np.median(v)),
                         "q1_days": float(np.quantile(v, .25)),
                         "q3_days": float(np.quantile(v, .75))})
        else:
            rows.append({"PT": pt, "with_exact_TTO": 0, "median_days": np.nan,
                         "q1_days": np.nan, "q3_days": np.nan})
    pt_df = pd.DataFrame(rows)

    xlsx = os.path.join(con_outdir, "tto.xlsx")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame([overall]).to_excel(w, sheet_name="overall", index=False)
        pt_df.to_excel(w, sheet_name="by_PT", index=False)
        one[["report_id", "drug_seq", "_event", "_first", "_tto", "_reason", "_dur_days"]].to_excel(
            w, sheet_name="records", index=False)

    o = overall
    lines = ["# %s FAERS 疗程 / 发生时间（TTO）分析（%s）" % (label, tag), "",
             "## 数据来源与方法",
             "- 开始日期来自 THER 的 START_DT，通过 primaryid + dsg_drug_seq 关联 DRUG",
             "- 事件日期来自 DEMO 的 EVENT_DT；TTO = EVENT_DT − 最早 START_DT + 1（首剂=第 1 天）",
             "- 仅使用精确到日且合理的日期；事件早于首次给药的剔除；不完整日期记为缺失",
             "- 剔除早于 %s 的日期（该日之前视为录入错误）" % approval.strftime("%Y-%m-%d"),
             "- 疗程 = THER 的 DUR × DUR_COD 换算为天",
             "", "## 总体结果", "",
             "- 药物记录：%d 条；可计算 TTO：%d 条（%.1f%%）" % (
                 o["drug_records"], o["with_exact_TTO"],
                 pct(o["with_exact_TTO"], o["drug_records"])),
             "- TTO 中位数 **%.1f 天**（IQR %.1f–%.1f，范围 %s–%s）" % (
                 o["median_days"], o["q1_days"], o["q3_days"], o["min_days"], o["max_days"]),
             "- 有疗程记录 %d 条；疗程中位数 **%.1f 天**" % (
                 o["with_duration"], o["median_duration_days"]),
             "- 缺失原因：%s" % o["missing_reason_counts"],
             "", "## 按 PT（Top 15）", "",
             "| PT | 可算 TTO 条数 | 中位天数 | IQR |", "|---|---:|---:|---|"]
    for r in pt_df.itertuples(index=False):
        lines.append("| %s | %d | %.1f | %.1f–%.1f |" % (
            r.PT, r.with_exact_TTO, r.median_days, r.q1_days, r.q3_days))
    lines += ["", "> TTO 为日期差，不等于真实潜伏期；大量日期缺失或不精确是 FAERS 的已知局限。", ""]
    with open(os.path.join(con_outdir, "tto.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    result = {k: (v.item() if hasattr(v, "item") else v) for k, v in overall.items()}
    result["phase"] = 4
    result["values"] = [float(x) for x in vals]
    result["by_PT"] = [
        {k: (v.item() if hasattr(v, "item") else v) for k, v in rec_.items()}
        for rec_ in pt_df.to_dict("records")]
    print("[TTO] records=%d exact=%d median=%.1f days dur=%d" % (
        len(one), len(vals), o["median_days"], o["with_duration"]))
    return result


# --------------------------------------------------------------- case context
def case_context(con, label, tag, pt_csv):
    pt_res = pd.read_csv(pt_csv)
    top_pts = pt_res.sort_values("a", ascending=False).head(15)["PT"].tolist()

    outc = con.execute("""
        SELECT r.report_id, upper(trim(o.outc_cod)) AS code
        FROM outc_l o JOIN report r ON o.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        GROUP BY 1, 2
    """).df()
    reporter = con.execute("""
        SELECT r.report_id, upper(trim(p.rpsr_cod)) AS code
        FROM rpsr_l p JOIN report r ON p.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        GROUP BY 1, 2
    """).df()
    indi = con.execute("""
        SELECT lower(trim(i.indi_pt)) AS indi, count(DISTINCT r.report_id) AS n
        FROM indi_l i JOIN report r ON i.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        WHERE trim(i.indi_pt) <> ''
        GROUP BY 1 ORDER BY 2 DESC
    """).df()
    pt_indi = con.execute("""
        SELECT pt, indi FROM (
            SELECT lower(trim(x.pt)) AS pt, lower(trim(i.indi_pt)) AS indi,
                   count(DISTINCT r.report_id) AS n,
                   row_number() OVER (PARTITION BY lower(trim(x.pt))
                                      ORDER BY count(DISTINCT r.report_id) DESC) AS rn
            FROM reac_l x
            JOIN report r ON x.primaryid = r.primaryid
            JOIN ch.drug_reports d ON d.report_id = r.report_id
            JOIN indi_l i ON i.primaryid = x.primaryid
            WHERE trim(i.indi_pt) <> ''
            GROUP BY 1, 2
        ) WHERE rn = 1
    """).df()
    pt_outc = con.execute("""
        SELECT lower(trim(x.pt)) AS pt, upper(trim(o.outc_cod)) AS code,
               count(DISTINCT r.report_id) AS n
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        JOIN outc_l o ON o.primaryid = x.primaryid
        GROUP BY 1, 2
    """).df()
    pt_rep = con.execute("""
        SELECT lower(trim(x.pt)) AS pt, upper(trim(p.rpsr_cod)) AS code,
               count(DISTINCT r.report_id) AS n
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        JOIN rpsr_l p ON p.primaryid = x.primaryid
        GROUP BY 1, 2
    """).df()
    pt_serious = con.execute("""
        SELECT lower(trim(x.pt)) AS pt, count(DISTINCT r.report_id) AS n
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        JOIN outc_l o ON o.primaryid = x.primaryid
        WHERE upper(trim(o.outc_cod)) IN ('DE','LT','HO','DS','CA','RI','OT')
        GROUP BY 1
    """).df()

    def maxn(series):
        v = series.max()
        return 0 if pd.isna(v) else int(v)

    indi_map = pt_indi.set_index("pt")["indi"].to_dict()
    serious_map = pt_serious.set_index("pt")["n"].to_dict()
    rows = []
    for pt in top_pts:
        base = pt_res[pt_res["PT"] == pt].iloc[0]
        o = pt_outc[pt_outc["pt"] == pt]
        rp = pt_rep[pt_rep["pt"] == pt]
        death = int(o.loc[o["code"] == "DE", "n"].sum())
        lt = int(o.loc[o["code"] == "LT", "n"].sum())
        ho = int(o.loc[o["code"] == "HO", "n"].sum())
        serious_any = int(serious_map.get(pt, 0))
        hcp = maxn(rp.loc[rp["code"] == "HP", "n"])
        consumer = maxn(rp.loc[rp["code"] == "CSM", "n"])
        weight = 3 if (death or lt) else 2 if ho else 1
        score = float(base["PRR"]) * weight * math.log10(int(base["a"]) + 1)
        rows.append({
            "PT": pt, "cases": int(base["a"]), "PRR": float(base["PRR"]),
            "death_DE": death, "life_threat_LT": lt, "hospital_HO": ho,
            "serious_any": serious_any, "HCP_reports": hcp, "consumer_reports": consumer,
            "top_indication": indi_map.get(pt, ""), "signal_score": round(score, 1),
        })
    ctx = pd.DataFrame(rows).sort_values("signal_score", ascending=False)

    xlsx = os.path.join(con_outdir, "case_context.xlsx")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        ctx.to_excel(w, sheet_name="pt_context", index=False)
        indi.head(30).to_excel(w, sheet_name="top_indications", index=False)
        outc.to_excel(w, sheet_name="outcomes", index=False)

    n_drug = con.execute("SELECT count(*) FROM ch.drug_reports").fetchone()[0]
    n_indi = con.execute("""
        SELECT count(DISTINCT r.report_id)
        FROM indi_l i JOIN report r ON i.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        WHERE trim(i.indi_pt) <> ''
    """).fetchone()[0]
    n_indi_unknown = con.execute("""
        SELECT count(DISTINCT r.report_id)
        FROM indi_l i JOIN report r ON i.primaryid = r.primaryid
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        WHERE lower(trim(i.indi_pt)) IN (
            'product used for unknown indication', 'unknown indication',
            'indication unknown', 'unknown')
    """).fetchone()[0]
    lines = ["# %s FAERS 病例上下文（%s）" % (label, tag), "",
             "## 数据源", "- DEMO/DRUG/REAC：信号；OUTC：严重结局；RPSR：报告人；INDI：适应症",
             "- INDI 有记录：%d/%d 份报告（%.1f%%）" % (
                 n_indi, n_drug, pct(n_indi, n_drug)),
             "- RPSR 覆盖：%d/%d 份报告有报告人类型记录（HP=医务，CSM=消费者）" % (
                 int(reporter["report_id"].nunique()), n_drug),
             "", "## 主要适应症（Top 15）", "", "| 适应症 | 报告数 |", "|---|---:|"]
    for r in indi.head(15).itertuples(index=False):
        lines.append("| %s | %d |" % (r.indi, r.n))
    lines += ["", "## 按 PT 的上下文（Top 15，按 Signal Score）", "",
              "| PT | n | PRR | 死亡 | 危及生命 | 住院 | 严重任一 | 医务 | 消费者 | 主要适应症 | Score |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
    for r in ctx.itertuples(index=False):
        lines.append("| %s | %d | %.2f | %d | %d | %d | %d | %d | %d | %s | %.1f |" % (
            r.PT, r.cases, r.PRR, r.death_DE, r.life_threat_LT,
            r.hospital_HO, r.serious_any, r.HCP_reports, r.consumer_reports,
            r.top_indication, r.signal_score))
    lines += ["", "> 同一病例可含多个 PT，各列不可相加为唯一病例数。", ""]
    with open(os.path.join(con_outdir, "case_context.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("[context] top indications=%s" % indi.head(5).set_index("indi")["n"].to_dict())
    return {
        "phase": 4, "tag": tag, "label": label,
        "rpsr_coverage": int(reporter["report_id"].nunique()),
        "reports_with_indication": int(n_indi),
        "reports_with_unknown_indication": int(n_indi_unknown),
        "n_drug": int(n_drug),
        "top_indications": indi.head(15).to_dict("records"),
        "context": ctx.to_dict("records"),
    }


def main():
    global con_outdir
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True)
    ap.add_argument("--cohort", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    ap.add_argument("--label", default="该药")
    ap.add_argument("--approval-date", default="2020-01-01",
                    help="dates before first approval are treated as data-entry errors")
    args = ap.parse_args()

    ensure_dir(args.outdir)
    con_outdir = args.outdir
    meta = cohort_meta(args.cohort)
    approval = dt.date.fromisoformat(args.approval_date)
    drug_filter = "(regexp_matches(lower(d.drugname), '%s') AND %s)" % (
        meta["drug_regex"].replace("'", "''"),
        "TRUE" if str(meta.get("role", "all")).lower() in ("", "all", "*") else
        "upper(trim(d.role_cod)) IN (%s)" % ", ".join(
            "'%s'" % c.strip().upper()
            for c in re.split(r"[,+|/ ]+", meta["role"]) if c.strip()))

    con = connect_main(args.db)
    attach_cohort(con, args.cohort)
    demo = demographics(con, args.label, args.tag)
    tto = tto_analysis(con, args.label, args.tag, drug_filter, approval)
    ctx = case_context(con, args.label, args.tag,
                       os.path.join(args.outdir, "pt_signals.csv"))
    con.close()

    write_json(os.path.join(args.outdir, "demographics.json"), demo)
    write_json(os.path.join(args.outdir, "tto.json"), tto)
    write_json(os.path.join(args.outdir, "case_context.json"), ctx)

    print("[clinical] serious=%.1f%% tto=%d/%d median=%.1f" % (
        demo["serious_percent"], tto["with_exact_TTO"], tto["drug_records"],
        tto["median_days"]))


if __name__ == "__main__":
    main()
