# coding: utf-8
"""Full multi-quarter inclisiran analysis on the deduplicated FAERS database.

Reads faers_all.duckdb (built by build_db.py) and writes:
    demographics_<tag>.xlsx/.md
    inclisiran_ror_<tag>.xlsx/.md
    soc_signal_<tag>.xlsx/.md
    tto_inclisiran_<tag>.xlsx/.md
    case_context_<tag>.xlsx/.md

Usage:
    python analysis_all.py --tag 2021Q1_2026Q3
"""
import argparse
import datetime as dt
import math
import os
import re

import duckdb
import numpy as np
import pandas as pd

from soc_analysis import build_mapping_xlsx, map_reac_pts, ror_prr, bh_fdr

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "faers_all.duckdb")
OUTDIR = os.path.join(BASE, "output")
MEDDRA_XLSX = r"F:\yql桌面文件\2023列净文章\词典\MedDRA-25.1中英文版本.xlsx"
DRUG_WHERE = "(lower(d.drugname) LIKE '%inclisiran%' OR lower(d.drugname) LIKE '%leqvio%')"

SERIOUS_CODES = {"DE": "死亡", "LT": "危及生命", "HO": "住院/住院延长", "DS": "残疾",
                 "CA": "先天异常", "RI": "需干预以避免永久损害", "OT": "其他严重事件"}

COUNTRY_CN = {
    "US": "美国", "GB": "英国", "JP": "日本", "CN": "中国", "FR": "法国", "DE": "德国",
    "IT": "意大利", "ES": "西班牙", "CA": "加拿大", "AU": "澳大利亚", "BR": "巴西",
    "IN": "印度", "KR": "韩国", "NL": "荷兰", "BE": "比利时", "CH": "瑞士", "SE": "瑞典",
    "PL": "波兰", "TR": "土耳其", "IL": "以色列", "TW": "中国台湾", "HK": "中国香港",
    "SG": "新加坡", "MX": "墨西哥", "AR": "阿根廷", "ZA": "南非", "RU": "俄罗斯",
    "UA": "乌克兰", "AE": "阿联酋", "SA": "沙特阿拉伯", "EG": "埃及", "TH": "泰国",
    "MY": "马来西亚", "ID": "印度尼西亚", "PH": "菲律宾", "VN": "越南", "NZ": "新西兰",
    "IE": "爱尔兰", "PT": "葡萄牙", "AT": "奥地利", "DK": "丹麦", "NO": "挪威",
    "FI": "芬兰", "CZ": "捷克", "HU": "匈牙利", "RO": "罗马尼亚", "GR": "希腊",
    "CL": "智利", "CO": "哥伦比亚", "PE": "秘鲁", "VE": "委内瑞拉", "PK": "巴基斯坦",
    "BD": "孟加拉国", "LK": "斯里兰卡", "HR": "克罗地亚", "SI": "斯洛文尼亚",
    "SK": "斯洛伐克", "BG": "保加利亚", "LT": "立陶宛", "LV": "拉脱维亚",
    "EE": "爱沙尼亚", "RS": "塞尔维亚", "CY": "塞浦路斯", "IS": "冰岛",
    "LU": "卢森堡", "CR": "哥斯达黎加", "PA": "巴拿马", "UY": "乌拉圭",
    "EC": "厄瓜多尔", "DO": "多米尼加", "GT": "危地马拉", "EU": "欧洲（未细分）",
    "XX": "未知",
}


def scalar(con, sql):
    return con.sql(sql).fetchall()[0][0]


def pct(n, d):
    return 0.0 if d == 0 else 100.0 * n / d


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


# ---------------------------------------------------------------- demographics
def demographics(con, tag):
    df = con.sql("""
        SELECT r.report_id, r.age, r.age_cod, r.sex, r.reporter_country,
               r.occr_country, r.rept_dt
        FROM report r JOIN drug_reports d ON d.report_id = r.report_id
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

    outc = con.sql("""
        SELECT DISTINCT r.report_id, upper(trim(o.outc_cod)) AS outc_cod
        FROM outc_l o JOIN report r ON o.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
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

    by_year = con.sql("""
        SELECT substr(trim(r.rept_dt), 1, 4) AS year, count(*) AS reports
        FROM report r JOIN drug_reports d ON d.report_id = r.report_id
        WHERE regexp_full_match(trim(r.rept_dt), '[0-9]{8}')
        GROUP BY 1 ORDER BY 1
    """).df()
    df["_year"] = df["rept_dt"].astype(str).str.strip().str[:4]
    mask = df["_year"].str.fullmatch(r"\d{4}")
    by_year = (df[mask].groupby("_year")
               .agg(reports=("report_id", "size"), serious=("serious", "sum"))
               .reset_index().rename(columns={"_year": "year"}))
    by_year["serious_percent"] = (by_year["serious"] / by_year["reports"] * 100).round(1)

    summary = pd.DataFrame([
        {"item": "period", "value": tag},
        {"item": "inclisiran_reports", "value": n_total},
        {"item": "serious_reports", "value": n_serious},
        {"item": "serious_percent", "value": round(pct(n_serious, n_total), 1)},
        {"item": "age_known", "value": len(ages)},
        {"item": "age_median", "value": round(float(ages.median()), 1) if len(ages) else ""},
        {"item": "age_q1", "value": round(float(ages.quantile(.25)), 1) if len(ages) else ""},
        {"item": "age_q3", "value": round(float(ages.quantile(.75)), 1) if len(ages) else ""},
        {"item": "age_min", "value": round(float(ages.min()), 1) if len(ages) else ""},
        {"item": "age_max", "value": round(float(ages.max()), 1) if len(ages) else ""},
    ])

    xlsx = os.path.join(OUTDIR, "demographics_%s.xlsx" % tag)
    md = os.path.join(OUTDIR, "demographics_%s.md" % tag)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        summary.to_excel(w, sheet_name="summary", index=False)
        sex_df.to_excel(w, sheet_name="sex", index=False)
        age_df.to_excel(w, sheet_name="age_groups", index=False)
        country_df.to_excel(w, sheet_name="country", index=False)
        serious_df.to_excel(w, sheet_name="serious", index=False)
        type_df.to_excel(w, sheet_name="serious_by_type", index=False)
        by_year.to_excel(w, sheet_name="by_year", index=False)

    lines = ["# 英克司兰 FAERS 人口学与严重性（%s）" % tag, "",
             "- 英克司兰报告：**%d** 份（按 caseid 去重，保留最新 caseversion）" % n_total,
             "- 严重报告：**%d** 份，占 **%.1f%%**" % (n_serious, pct(n_serious, n_total)),
             "- 年龄可计算：%d 份（%.1f%%）；中位 **%.1f 岁**（IQR %.1f–%.1f，范围 %.0f–%.0f）" % (
                 len(ages), pct(len(ages), n_total), ages.median(), ages.quantile(.25),
                 ages.quantile(.75), ages.min(), ages.max()),
             "", "## 性别", "", "| 性别 | 报告数 | 占比 |", "|---|---:|---:|"]
    for _, r in sex_df.iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["sex"], r["reports"], r["percent"]))
    lines += ["", "## 年龄组", "", "| 年龄组 | 报告数 | 占比 |", "|---|---:|---:|"]
    for _, r in age_df.iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["age_group"], r["reports"], r["percent"]))
    lines += ["", "## 报告国家/地区（Top 15）", "", "| 国家/地区 | 报告数 | 占比 |",
              "|---|---:|---:|"]
    for _, r in country_df.head(15).iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["country"], r["reports"], r["percent"]))
    lines += ["", "## 严重结局", "", "| 类别 | 报告数 | 占比 |", "|---|---:|---:|"]
    for _, r in serious_df.iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["serious"], r["reports"], r["percent"]))
    lines += ["", "| 结局类型 | 报告数 | 占全部报告 |", "|---|---:|---:|"]
    for _, r in type_df.iterrows():
        lines.append("| %s (%s) | %d | %.1f%% |" % (
            r["outcome"], r["outcome_code"], r["reports"], r["percent"]))
    lines += ["", "## 按报告年份", "", "| 年份 | 报告数 | 严重报告 | 严重占比 |",
              "|---|---:|---:|---:|"]
    for _, r in by_year.iterrows():
        lines.append("| %s | %d | %d | %.1f%% |" % (
            r["year"], r["reports"], r["serious"], r["serious_percent"]))
    lines += ["", "> 严重报告 = OUTC 中出现 DE/LT/HO/DS/CA/RI/OT 任一结局；",
              "> 同一报告可有多种结局，各类型占比之和可超过严重报告占比。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("[demographics] reports=%d serious=%d (%.1f%%)" % (
        n_total, n_serious, pct(n_serious, n_total)), flush=True)
    print("[demographics] sex=%s age_median=%s country_top=%s" % (
        sex_df.set_index("sex")["reports"].to_dict(),
        round(float(ages.median()), 1) if len(ages) else None,
        country_df.head(5).set_index("country")["reports"].to_dict()), flush=True)
    return {"n": n_total, "serious": n_serious}


# ---------------------------------------------------------------- PT signals
def pt_signals(con, tag):
    n_drug = scalar(con, "SELECT count(*) FROM drug_reports")
    n_total = scalar(con, "SELECT count(*) FROM report")
    n_other = n_total - n_drug
    all_pt = con.sql("SELECT pt, n FROM pt_counts").df()
    drug_pt = con.sql("SELECT pt, a FROM drug_pt_counts").df()

    df = all_pt.merge(drug_pt, on="pt", how="left")
    df["a"] = df["a"].fillna(0).astype(int)
    df = df[df["a"] >= 2].copy()
    df["c"] = df["n"] - df["a"]
    df["b"] = n_drug - df["a"]
    df["d"] = n_other - df["c"]

    rows = []
    for _, r in df.iterrows():
        a, b, c, d = int(r["a"]), int(r["b"]), int(r["c"]), int(r["d"])
        if a < 0 or b < 0 or c < 0 or d < 0:
            continue
        rows.append({"PT": r["pt"], "a": a, "b": b, "c": c, "d": d,
                     **ror_prr(a, b, c, d)})
    res = pd.DataFrame(rows)
    res["q_value_BH"] = bh_fdr(res["p_value"].tolist())
    res["signal_ROR"] = (res["ROR_CI_low"] > 1) & (res["a"] >= 3)
    res["signal_PRR"] = ((res["PRR"] >= 2) & (res["chi2_yates"] >= 4)
                         & (res["a"] >= 3))
    res = res.sort_values(["a", "ROR"], ascending=[False, False]).reset_index(drop=True)
    sig = res[res["signal_ROR"]].copy()
    strong = res[(res["a"] >= 10) & (res["ROR"] >= 2) & (res["q_value_BH"] < 0.05)]

    xlsx = os.path.join(OUTDIR, "inclisiran_ror_%s.xlsx" % tag)
    md = os.path.join(OUTDIR, "inclisiran_ror_%s.md" % tag)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame([{"period": tag, "n_drug": n_drug, "n_other": n_other,
                       "n_total": n_total, "n_pt": len(res), "n_ror_sig": len(sig),
                       "n_prr_sig": int(res["signal_PRR"].sum()),
                       "n_strong_sig": len(strong)}]).to_excel(
            w, sheet_name="summary", index=False)
        res.to_excel(w, sheet_name="all_PTs", index=False)
        sig.to_excel(w, sheet_name="signals", index=False)
        strong.to_excel(w, sheet_name="strong_signals", index=False)
    lines = ["# 英克司兰 FAERS PT 级信号（%s）" % tag, "",
             "## 方法",
             "- 数据源：FAERS ASCII 全季度合并，按 caseid 保留最新 caseversion",
             "- 药物识别：drugname 含 inclisiran 或 leqvio",
             "- a=用药且发生该 PT 的报告数；b=用药未发生；c=未用药且发生；d=未用药未发生",
             "- ROR 95%%CI 用 Altman 公式；PRR χ² 用 Yates 校正；零格加 0.5",
             "- 信号判据：ROR 为 a≥3 且 CI 下限>1；PRR 为 a≥3、PRR≥2、χ²≥4；q 为 BH-FDR",
             "", "## 概况", "",
             "- 英克司兰报告：**%d**；其他药物报告：**%d**" % (n_drug, n_other),
             "- a≥2 的 PT：%d；ROR 信号：%d；PRR 信号：%d" % (
                 len(res), len(sig), int(res["signal_PRR"].sum())),
             "", "## Top 30（按 a）", "",
             "| PT | a | b | c | d | ROR (95%CI) | PRR | q(FDR) | ROR信号 | PRR信号 |",
             "|---|---:|---:|---:|---:|---|---:|---:|:---:|:---:|"]
    for _, r in res.head(30).iterrows():
        lines.append("| %s | %d | %d | %d | %d | %.2f (%.2f–%.2f) | %.2f | %.3g | %s | %s |" % (
            r["PT"], r["a"], r["b"], r["c"], r["d"], r["ROR"], r["ROR_CI_low"],
            r["ROR_CI_high"], r["PRR"], r["q_value_BH"],
            "✔" if r["signal_ROR"] else "", "✔" if r["signal_PRR"] else ""))
    lines += ["", "> 报告比例失衡不等于发生率或因果关系。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("[PT] n_drug=%d n_other=%d PT(a>=2)=%d ROR_sig=%d PRR_sig=%d" % (
        n_drug, n_other, len(res), len(sig), int(res["signal_PRR"].sum())), flush=True)
    print(res.head(10)[["PT", "a", "ROR", "ROR_CI_low", "q_value_BH"]].to_string(index=False),
          flush=True)
    return {"n_drug": n_drug, "n_other": n_other, "n_pt": len(res),
            "n_ror": len(sig), "n_prr": int(res["signal_PRR"].sum())}


# ---------------------------------------------------------------- SOC signals
def soc_signals(con, tag):
    print("[SOC] loading MedDRA mapping", flush=True)
    primary, pt_name_map, llt_name_map, multi_primary = build_mapping_xlsx(MEDDRA_XLSX)
    pts = con.sql("SELECT pt FROM pt_counts").df()["pt"].tolist()
    reac_map = map_reac_pts(pts, pt_name_map, llt_name_map, primary)
    counts = reac_map["match_source"].value_counts().to_dict()
    coverage = pd.DataFrame([
        {"item": "unique_PT_in_FAERS", "value": len(reac_map)},
        {"item": "matched_by_PT_name", "value": counts.get("PT_name", 0)},
        {"item": "matched_by_LLT_name", "value": counts.get("LLT_name", 0)},
        {"item": "unmatched", "value": counts.get("unmatched", 0)},
    ])

    mapped = reac_map[reac_map["match_source"] != "unmatched"][
        ["pt_raw", "soc_code", "soc_name"]].copy()
    con.register("pt_soc_map", mapped)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE soc_all AS
        SELECT s.soc_code, s.soc_name, count(DISTINCT r.report_id) AS n
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN pt_soc_map s ON lower(trim(x.pt)) = s.pt_raw
        GROUP BY 1, 2
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE soc_drug AS
        SELECT s.soc_code, count(DISTINCT r.report_id) AS a
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
        JOIN pt_soc_map s ON lower(trim(x.pt)) = s.pt_raw
        GROUP BY 1
    """)
    all_soc = con.sql("SELECT * FROM soc_all").df()
    drug_soc = con.sql("SELECT * FROM soc_drug").df()
    n_drug = scalar(con, "SELECT count(*) FROM drug_reports")
    n_total = scalar(con, "SELECT count(*) FROM report")
    n_other = n_total - n_drug

    df = all_soc.merge(drug_soc, on="soc_code", how="left")
    df["a"] = df["a"].fillna(0).astype(int)
    df["c"] = df["n"] - df["a"]
    df["b"] = n_drug - df["a"]
    df["d"] = n_other - df["c"]
    rows = []
    for _, r in df.iterrows():
        rows.append({"SOC_code": r["soc_code"], "SOC_name": r["soc_name"],
                     "a": int(r["a"]), "b": int(r["b"]), "c": int(r["c"]), "d": int(r["d"]),
                     **ror_prr(int(r["a"]), int(r["b"]), int(r["c"]), int(r["d"]))})
    res = pd.DataFrame(rows)
    res["q_value_BH"] = bh_fdr(res["p_value"].tolist())
    res["signal_ROR"] = (res["ROR_CI_low"] > 1) & (res["a"] >= 3)
    res["signal_PRR"] = (res["PRR"] >= 2) & (res["chi2_yates"] >= 4) & (res["a"] >= 3)
    res = res.sort_values("a", ascending=False).reset_index(drop=True)

    xlsx = os.path.join(OUTDIR, "soc_signal_%s.xlsx" % tag)
    md = os.path.join(OUTDIR, "soc_signal_%s.md" % tag)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame([{"period": tag, "n_drug": n_drug, "n_other": n_other,
                       "n_soc": len(res), "n_ror_sig": int(res["signal_ROR"].sum()),
                       "n_prr_sig": int(res["signal_PRR"].sum())}]).to_excel(
            w, sheet_name="summary", index=False)
        res.to_excel(w, sheet_name="soc_signal", index=False)
        reac_map.to_excel(w, sheet_name="pt_to_soc", index=False)
        coverage.to_excel(w, sheet_name="coverage", index=False)
        reac_map[reac_map["match_source"] == "unmatched"].to_excel(
            w, sheet_name="unmatched_pt", index=False)

    lines = ["# 英克司兰 FAERS SOC 级信号（MedDRA 主要 SOC，%s）" % tag, "",
             "## 数据来源与方法",
             "- PT → MedDRA 主要 SOC（`primary_soc_fg='Y'`，多主要 SOC 取第一条，共 %d 个 PT 受影响）" % multi_primary,
             "- 优先标准 PT 名称匹配，未命中用 LLT 名称兜底；未匹配 PT 单列",
             "- 四格表按报告去重，与 PT 级口径一致；q 值为 BH-FDR",
             "", "## 映射覆盖率", ""]
    for _, r in coverage.iterrows():
        lines.append("- %s：%d" % (r["item"], r["value"]))
    lines += ["", "## SOC 级信号（按 a 排序）", "",
              "| SOC | a | b | c | d | ROR (95%CI) | PRR | χ² | q(FDR) | ROR信号 | PRR信号 |",
              "|---|---:|---:|---:|---:|---|---:|---:|---:|:---:|:---:|"]
    for _, r in res.iterrows():
        lines.append("| %s | %d | %d | %d | %d | %.2f (%.2f–%.2f) | %.2f | %.1f | %.3g | %s | %s |" % (
            r["SOC_name"], r["a"], r["b"], r["c"], r["d"], r["ROR"], r["ROR_CI_low"],
            r["ROR_CI_high"], r["PRR"], r["chi2_yates"], r["q_value_BH"],
            "✔" if r["signal_ROR"] else "", "✔" if r["signal_PRR"] else ""))
    lines += ["", "- 英克司兰报告 %d 份；其他药物报告 %d 份" % (n_drug, n_other),
              "", "> 报告比例失衡不等于发生率或因果关系。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("[SOC] SOCs=%d ROR_sig=%d PRR_sig=%d mapping=%s" % (
        len(res), int(res["signal_ROR"].sum()), int(res["signal_PRR"].sum()), counts),
        flush=True)
    print(res.head(8)[["SOC_name", "a", "ROR", "q_value_BH"]].to_string(index=False),
          flush=True)
    return {"n_soc": len(res), "n_ror": int(res["signal_ROR"].sum()),
            "n_prr": int(res["signal_PRR"].sum())}


# ---------------------------------------------------------------- TTO
def tto_analysis(con, tag):
    rec = con.sql("""
        SELECT r.report_id, r.event_dt, d.drug_seq, d.drugname,
               t.start_dt, t.dur, t.dur_cod
        FROM drug_l d
        JOIN report r ON d.primaryid = r.primaryid
        JOIN drug_reports dr ON dr.report_id = r.report_id
        LEFT JOIN ther_l t ON t.primaryid = d.primaryid
                           AND t.dsg_drug_seq = d.drug_seq
        WHERE %s
    """ % DRUG_WHERE).df()
    rec["_event"] = rec["event_dt"].map(parse_exact)
    rec["_start"] = rec["start_dt"].map(parse_exact)
    rec["_dur_days"] = [dur_days(v, c) for v, c in zip(rec["dur"], rec["dur_cod"])]

    # earliest exact start per report+drug_seq
    starts = (rec.dropna(subset=["_start"])
              .groupby(["report_id", "drug_seq"])["_start"].min().rename("_first"))
    rec = rec.merge(starts, left_on=["report_id", "drug_seq"], right_index=True, how="left")

    reason, tto = [], []
    approval = dt.date(2020, 1, 1)  # inclisiran was first approved in 2020
    for _, r in rec.iterrows():
        if pd.isna(r["_event"]):
            reason.append("event_date_not_exact")
            tto.append(np.nan)
        elif pd.isna(r["_first"]):
            reason.append("start_date_missing_or_partial")
            tto.append(np.nan)
        elif r["_first"] < approval or r["_event"] < approval:
            reason.append("date_before_approval")
            tto.append(np.nan)
        elif (r["_event"] - r["_first"]).days < 1:
            reason.append("event_before_first_dose")
            tto.append(np.nan)
        else:
            reason.append("ok")
            tto.append((r["_event"] - r["_first"]).days + 1)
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
        "inclisiran_drug_records": len(one),
        "with_exact_TTO": len(vals),
        "missing_reason_counts": one["_reason"].value_counts().to_dict(),
        "median_days": q(0.5), "q1_days": q(0.25), "q3_days": q(0.75),
        "min_days": min(vals) if vals else np.nan,
        "max_days": max(vals) if vals else np.nan,
        "with_duration": int(one["_dur_days"].notna().sum()),
        "median_duration_days": float(np.median(one["_dur_days"].dropna()))
        if one["_dur_days"].notna().any() else np.nan,
    }

    # PT-level TTO
    pt_pairs = con.sql("""
        SELECT r.report_id, d.drug_seq, lower(trim(x.pt)) AS pt
        FROM drug_l d
        JOIN report r ON d.primaryid = r.primaryid
        JOIN drug_reports dr ON dr.report_id = r.report_id
        JOIN reac_l x ON x.primaryid = d.primaryid
        WHERE %s
    """ % DRUG_WHERE).df()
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

    xlsx = os.path.join(OUTDIR, "tto_inclisiran_%s.xlsx" % tag)
    md = os.path.join(OUTDIR, "tto_inclisiran_%s.md" % tag)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame([overall]).to_excel(w, sheet_name="overall", index=False)
        pt_df.to_excel(w, sheet_name="by_PT", index=False)
        one[["report_id", "drug_seq", "_event", "_first", "_tto", "_reason", "_dur_days"]].to_excel(
            w, sheet_name="records", index=False)

    o = overall
    lines = ["# 英克司兰 FAERS 疗程 / 发生时间（TTO）分析（%s）" % tag, "",
             "## 数据来源与方法",
             "- 开始日期来自 THER 的 START_DT，通过 primaryid + dsg_drug_seq 关联 DRUG",
             "- 事件日期来自 DEMO 的 EVENT_DT；TTO = EVENT_DT − 最早 START_DT + 1（首剂=第 1 天）",
             "- 仅使用精确到日且合理的日期；事件早于首次给药的剔除；不完整日期记为缺失",
             "- 剔除早于 2020-01-01 的日期（英克司兰 2020 年才获批，更早日期视为录入错误）",
             "- 疗程 = THER 的 DUR × DUR_COD 换算为天",
             "", "## 总体结果", "",
             "- 英克司兰药物记录：%d 条；可计算 TTO：%d 条" % (
                 o["inclisiran_drug_records"], o["with_exact_TTO"]),
             "- TTO 中位数 **%.1f 天**（IQR %.1f–%.1f，范围 %s–%s）" % (
                 o["median_days"], o["q1_days"], o["q3_days"], o["min_days"], o["max_days"]),
             "- 有疗程记录 %d 条；疗程中位数 **%.1f 天**" % (
                 o["with_duration"], o["median_duration_days"]),
             "- 缺失原因：%s" % o["missing_reason_counts"],
             "", "## 按 PT（Top 15）", "",
             "| PT | 可算 TTO 条数 | 中位天数 | IQR |", "|---|---:|---:|---|"]
    for _, r in pt_df.iterrows():
        lines.append("| %s | %d | %.1f | %.1f–%.1f |" % (
            r["PT"], r["with_exact_TTO"], r["median_days"], r["q1_days"], r["q3_days"]))
    lines += ["", "> TTO 为日期差，不等于真实潜伏期；大量日期缺失或不精确是 FAERS 的已知局限。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("[TTO] records=%d exact=%d median=%.1f days dur=%d" % (
        len(one), len(vals), o["median_days"], o["with_duration"]), flush=True)
    return overall


# ---------------------------------------------------------------- case context
def case_context(con, tag, pt_res):
    top_pts = pt_res.sort_values("a", ascending=False).head(15)["PT"].tolist()

    outc = con.sql("""
        SELECT r.report_id, upper(trim(o.outc_cod)) AS code
        FROM outc_l o JOIN report r ON o.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
        GROUP BY 1, 2
    """).df()
    reporter = con.sql("""
        SELECT r.report_id, upper(trim(p.rpsr_cod)) AS code
        FROM rpsr_l p JOIN report r ON p.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
        GROUP BY 1, 2
    """).df()
    indi = con.sql("""
        SELECT lower(trim(i.indi_pt)) AS indi, count(DISTINCT r.report_id) AS n
        FROM indi_l i JOIN report r ON i.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
        WHERE trim(i.indi_pt) <> ''
        GROUP BY 1 ORDER BY 2 DESC
    """).df()
    pt_indi = con.sql("""
        SELECT pt, indi FROM (
            SELECT lower(trim(x.pt)) AS pt, lower(trim(i.indi_pt)) AS indi,
                   count(DISTINCT r.report_id) AS n,
                   row_number() OVER (PARTITION BY lower(trim(x.pt))
                                      ORDER BY count(DISTINCT r.report_id) DESC) AS rn
            FROM reac_l x
            JOIN report r ON x.primaryid = r.primaryid
            JOIN drug_reports d ON d.report_id = r.report_id
            JOIN indi_l i ON i.primaryid = x.primaryid
            WHERE trim(i.indi_pt) <> ''
            GROUP BY 1, 2
        ) WHERE rn = 1
    """).df()
    pt_outc = con.sql("""
        SELECT lower(trim(x.pt)) AS pt, upper(trim(o.outc_cod)) AS code,
               count(DISTINCT r.report_id) AS n
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
        JOIN outc_l o ON o.primaryid = x.primaryid
        GROUP BY 1, 2
    """).df()
    pt_rep = con.sql("""
        SELECT lower(trim(x.pt)) AS pt, upper(trim(p.rpsr_cod)) AS code,
               count(DISTINCT r.report_id) AS n
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
        JOIN rpsr_l p ON p.primaryid = x.primaryid
        GROUP BY 1, 2
    """).df()
    pt_serious = con.sql("""
        SELECT lower(trim(x.pt)) AS pt, count(DISTINCT r.report_id) AS n
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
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

    xlsx = os.path.join(OUTDIR, "case_context_%s.xlsx" % tag)
    md = os.path.join(OUTDIR, "case_context_%s.md" % tag)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        ctx.to_excel(w, sheet_name="pt_context", index=False)
        indi.head(30).to_excel(w, sheet_name="top_indications", index=False)
        outc.to_excel(w, sheet_name="outcomes", index=False)

    lines = ["# 英克司兰 FAERS 病例上下文（%s）" % tag, "",
             "## 数据源", "- DEMO/DRUG/REAC：信号；OUTC：严重结局；RPSR：报告人；INDI：适应症",
             "- RPSR 覆盖：%d/%d 份英克司兰报告有报告人类型记录（HP=医务，CSM=消费者）" % (
                 int(reporter["report_id"].nunique()),
                 scalar(con, "SELECT count(*) FROM drug_reports")),
             "", "## 主要适应症（Top 15）", "", "| 适应症 | 报告数 |", "|---|---:|"]
    for _, r in indi.head(15).iterrows():
        lines.append("| %s | %d |" % (r["indi"], r["n"]))
    lines += ["", "## 按 PT 的上下文（Top 15，按 Signal Score）", "",
              "| PT | n | PRR | 死亡 | 危及生命 | 住院 | 严重任一 | 医务 | 消费者 | 主要适应症 | Score |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
    for _, r in ctx.iterrows():
        lines.append("| %s | %d | %.2f | %d | %d | %d | %d | %d | %d | %s | %.1f |" % (
            r["PT"], r["cases"], r["PRR"], r["death_DE"], r["life_threat_LT"],
            r["hospital_HO"], r["serious_any"], r["HCP_reports"], r["consumer_reports"],
            r["top_indication"], r["signal_score"]))
    lines += ["", "> 同一病例可含多个 PT，各列不可相加为唯一病例数。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("[context] top indications=%s" % indi.head(5).set_index("indi")["n"].to_dict(),
          flush=True)
    return ctx


def main():
    global OUTDIR
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    ap.add_argument("--db", default=DB_PATH)
    ap.add_argument("--outdir", default=OUTDIR)
    args = ap.parse_args()
    OUTDIR = args.outdir
    os.makedirs(OUTDIR, exist_ok=True)

    con = duckdb.connect(args.db)
    con.execute("SET memory_limit='4GB'")
    con.execute("SET threads=6")

    demo = demographics(con, args.tag)
    pt = pt_signals(con, args.tag)
    soc = soc_signals(con, args.tag)
    tto = tto_analysis(con, args.tag)
    pt_res = pd.read_excel(os.path.join(OUTDIR, "inclisiran_ror_%s.xlsx" % args.tag),
                           sheet_name="all_PTs")
    case_context(con, args.tag, pt_res)
    con.close()

    print("\n==== SUMMARY (%s) ====" % args.tag, flush=True)
    print("reports=%d serious=%.1f%% PT=%d ROR_sig=%d SOC=%d SOC_ROR_sig=%d TTO=%d/%d median=%.1f" % (
        demo["n"], pct(demo["serious"], demo["n"]), pt["n_pt"], pt["n_ror"],
        soc["n_soc"], soc["n_ror"], tto["with_exact_TTO"],
        tto["inclisiran_drug_records"], tto["median_days"]), flush=True)


if __name__ == "__main__":
    main()
