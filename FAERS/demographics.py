# coding: utf-8
"""Demographics and seriousness of inclisiran reports in FAERS 2026Q3.

Reads the raw DEMO/OUTC txt (all 25 DEMO fields) plus the preprocessed DRUG csv,
deduplicates to one row per case, and reports sex / age / reporter country /
serious outcome proportions.

Usage:
    python demographics.py [--quarter 2026Q3]
"""
import argparse
import os
import re

import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "FAERS-data-toolkit", "FAERSdata")
OUTDIR = os.path.join(BASE, "output")
DRUG_RE = r"inclisiran|leqvio"

SERIOUS_CODES = {
    "DE": "死亡",
    "LT": "危及生命",
    "HO": "住院/住院延长",
    "DS": "残疾",
    "CA": "先天异常",
    "RI": "需干预以避免永久损害",
    "OT": "其他严重事件",
}

COUNTRY_CN = {
    "US": "美国", "GB": "英国", "JP": "日本", "CN": "中国", "FR": "法国",
    "DE": "德国", "IT": "意大利", "ES": "西班牙", "CA": "加拿大", "AU": "澳大利亚",
    "BR": "巴西", "IN": "印度", "KR": "韩国", "NL": "荷兰", "BE": "比利时",
    "CH": "瑞士", "SE": "瑞典", "PL": "波兰", "TR": "土耳其", "IL": "以色列",
    "TW": "中国台湾", "HK": "中国香港", "SG": "新加坡", "MX": "墨西哥",
    "AR": "阿根廷", "ZA": "南非", "RU": "俄罗斯", "UA": "乌克兰", "AE": "阿联酋",
    "SA": "沙特阿拉伯", "EG": "埃及", "TH": "泰国", "MY": "马来西亚",
    "ID": "印度尼西亚", "PH": "菲律宾", "VN": "越南", "NZ": "新西兰",
    "IE": "爱尔兰", "PT": "葡萄牙", "AT": "奥地利", "DK": "丹麦", "NO": "挪威",
    "FI": "芬兰", "CZ": "捷克", "HU": "匈牙利", "RO": "罗马尼亚", "GR": "希腊",
    "CL": "智利", "CO": "哥伦比亚", "PE": "秘鲁", "VE": "委内瑞拉",
    "PK": "巴基斯坦", "BD": "孟加拉国", "LK": "斯里兰卡", "HR": "克罗地亚",
    "SI": "斯洛文尼亚", "SK": "斯洛伐克", "BG": "保加利亚", "LT": "立陶宛",
    "LV": "拉脱维亚", "EE": "爱沙尼亚", "RS": "塞尔维亚", "CY": "塞浦路斯",
    "IS": "冰岛", "LU": "卢森堡", "CR": "哥斯达黎加", "PA": "巴拿马",
    "UY": "乌拉圭", "EC": "厄瓜多尔", "DO": "多米尼加", "GT": "危地马拉",
    "EU": "欧洲（未细分）", "XX": "未知",
}


def read_txt(name):
    path = os.path.join(DATA, name)
    return pd.read_csv(path, sep="$", dtype=str, keep_default_na=False,
                       on_bad_lines="skip", low_memory=False)


def age_to_years(age, cod):
    s = str(age).strip()
    if not re.fullmatch(r"\d+(\.\d+)?", s):
        return None
    v = float(s)
    cod = str(cod).strip().upper()
    if cod == "YR":
        return v
    if cod == "MON":
        return v / 12.0
    if cod == "WK":
        return v / 52.1775
    if cod == "DY":
        return v / 365.25
    if cod == "HR":
        return v / 8766.0
    return None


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


def pct(n, d):
    return 0.0 if d == 0 else 100.0 * n / d


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quarter", default="2026Q3")
    ap.add_argument("--drug", default=DRUG_RE)
    ap.add_argument("--outdir", default=OUTDIR)
    args = ap.parse_args()
    q = args.quarter
    tag = q.replace("20", "", 1)  # 2026Q3 -> 26Q3

    demo = read_txt("DEMO%s.txt" % tag)
    outc = read_txt("OUTC%s.txt" % tag)
    drug = pd.read_csv(os.path.join(DATA, "DRUG%s.csv" % tag), dtype=str,
                       keep_default_na=False, low_memory=False,
                       usecols=["primaryid", "caseid", "drugname"])

    drug["drugname"] = drug["drugname"].str.lower()
    inc = drug[drug["drugname"].str.contains(args.drug, regex=True, na=False)].copy()
    inc["report_id"] = inc["caseid"].where(inc["caseid"].str.strip() != "", inc["primaryid"])
    report_ids = set(inc["report_id"])
    print("inclisiran drug rows=%d, unique reports=%d" % (len(inc), len(report_ids)))

    demo["report_id"] = demo["caseid"].where(demo["caseid"].str.strip() != "",
                                             demo["primaryid"])
    demo_sub = demo[demo["report_id"].isin(report_ids)].copy()
    demo_sub["_ver"] = pd.to_numeric(demo_sub["caseversion"], errors="coerce").fillna(0)
    demo_sub["_fda"] = pd.to_numeric(demo_sub["fda_dt"], errors="coerce").fillna(0)
    demo_sub = (demo_sub.sort_values(["_ver", "_fda"])
                .drop_duplicates("report_id", keep="last"))
    print("DEMO rows matched=%d, unique reports=%d" % (len(demo_sub), len(demo_sub)))

    # ---- sex ----
    # Raw FAERS DEMO uses M/F/UNK; the preprocessed CSV used 0/1/2. Accept both.
    sex_map = {"M": "男", "F": "女", "UNK": "未知",
               "1": "男", "2": "女", "0": "未知", "": "缺失"}
    demo_sub["sex_cn"] = demo_sub["sex"].map(lambda x: sex_map.get(str(x).strip().upper(), "缺失"))
    sex_counts = demo_sub["sex_cn"].value_counts()

    # ---- age ----
    demo_sub["age_years"] = [
        age_to_years(a, c) for a, c in zip(demo_sub["age"], demo_sub["age_cod"])]
    ages = demo_sub["age_years"].dropna()
    demo_sub["age_group"] = demo_sub["age_years"].map(age_group)
    age_counts = demo_sub["age_group"].value_counts()
    age_stats = {
        "n": len(ages),
        "median": ages.median() if len(ages) else None,
        "q1": ages.quantile(0.25) if len(ages) else None,
        "q3": ages.quantile(0.75) if len(ages) else None,
        "min": ages.min() if len(ages) else None,
        "max": ages.max() if len(ages) else None,
    }

    # ---- country ----
    demo_sub["country_code"] = demo_sub["reporter_country"].str.strip().str.upper()
    demo_sub.loc[demo_sub["country_code"] == "", "country_code"] = (
        demo_sub["occr_country"].str.strip().str.upper())
    demo_sub["country_cn"] = demo_sub["country_code"].map(
        lambda c: COUNTRY_CN.get(c, c if c else "未知"))
    country_counts = demo_sub["country_cn"].value_counts()

    # ---- serious ----
    outc["report_id"] = outc["caseid"].where(outc["caseid"].str.strip() != "",
                                             outc["primaryid"])
    outc_sub = outc[outc["report_id"].isin(report_ids)].copy()
    outc_sub["outc_cod"] = outc_sub["outc_cod"].str.strip().str.upper()
    outc_sub = outc_sub.drop_duplicates(["report_id", "outc_cod"])
    serious_ids = set(outc_sub.loc[outc_sub["outc_cod"].isin(SERIOUS_CODES), "report_id"])
    demo_sub["serious"] = demo_sub["report_id"].isin(serious_ids)
    n_total = len(demo_sub)
    n_serious = int(demo_sub["serious"].sum())

    type_counts = []
    for code, name in SERIOUS_CODES.items():
        ids = set(outc_sub.loc[outc_sub["outc_cod"] == code, "report_id"])
        type_counts.append({"outcome_code": code, "outcome": name,
                            "reports": len(ids), "percent": pct(len(ids), n_total)})

    # ---- outputs ----
    os.makedirs(args.outdir, exist_ok=True)
    xlsx = os.path.join(args.outdir, "demographics_%s.xlsx" % q)
    md = os.path.join(args.outdir, "demographics_%s.md" % q)

    summary = pd.DataFrame([
        {"item": "quarter", "value": q},
        {"item": "inclisiran_reports", "value": n_total},
        {"item": "serious_reports", "value": n_serious},
        {"item": "serious_percent", "value": round(pct(n_serious, n_total), 1)},
        {"item": "age_known", "value": len(ages)},
        {"item": "age_median", "value": round(age_stats["median"], 1) if len(ages) else ""},
        {"item": "age_q1", "value": round(age_stats["q1"], 1) if len(ages) else ""},
        {"item": "age_q3", "value": round(age_stats["q3"], 1) if len(ages) else ""},
        {"item": "age_min", "value": round(age_stats["min"], 1) if len(ages) else ""},
        {"item": "age_max", "value": round(age_stats["max"], 1) if len(ages) else ""},
    ])

    sex_df = pd.DataFrame([
        {"sex": k, "reports": int(v), "percent": round(pct(v, n_total), 1)}
        for k, v in sex_counts.items()])
    age_order = ["<18", "18–44", "45–64", "65–74", "≥75", "未知"]
    age_df = pd.DataFrame([
        {"age_group": k, "reports": int(age_counts.get(k, 0)),
         "percent": round(pct(age_counts.get(k, 0), n_total), 1)}
        for k in age_order if k in age_counts.index or k == "未知"])
    country_df = pd.DataFrame([
        {"country": k, "reports": int(v), "percent": round(pct(v, n_total), 1)}
        for k, v in country_counts.items()])
    serious_df = pd.DataFrame([
        {"serious": "严重报告" if k else "非严重报告",
         "reports": int(v), "percent": round(pct(v, n_total), 1)}
        for k, v in demo_sub["serious"].value_counts().items()])
    type_df = pd.DataFrame(type_counts)

    records = demo_sub[["report_id", "age", "age_cod", "age_years", "age_group",
                        "sex_cn", "country_code", "country_cn", "serious"]].copy()
    records = records.rename(columns={"sex_cn": "sex", "country_code": "country"})
    records = records.sort_values("report_id")

    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        summary.to_excel(w, sheet_name="summary", index=False)
        sex_df.to_excel(w, sheet_name="sex", index=False)
        age_df.to_excel(w, sheet_name="age_groups", index=False)
        country_df.to_excel(w, sheet_name="country", index=False)
        serious_df.to_excel(w, sheet_name="serious", index=False)
        type_df.to_excel(w, sheet_name="serious_by_type", index=False)
        records.to_excel(w, sheet_name="records", index=False)

    lines = ["# 英克司兰 FAERS 人口学与严重性（%s）" % q, "",
             "- 英克司兰报告：%d 份（按 caseid 去重，缺失回退 primaryid）" % n_total,
             "- 严重报告：%d 份，占 **%.1f%%**" % (n_serious, pct(n_serious, n_total)),
             "- 年龄可计算：%d 份；中位 %.1f 岁（IQR %.1f–%.1f，范围 %.0f–%.0f）" % (
                 len(ages), age_stats["median"], age_stats["q1"], age_stats["q3"],
                 age_stats["min"], age_stats["max"]) if len(ages) else "- 年龄可计算：0 份",
             "", "## 性别", "", "| 性别 | 报告数 | 占比 |", "|---|---:|---:|"]
    for _, r in sex_df.iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["sex"], r["reports"], r["percent"]))
    lines += ["", "## 年龄组", "", "| 年龄组 | 报告数 | 占比 |", "|---|---:|---:|"]
    for _, r in age_df.iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["age_group"], r["reports"], r["percent"]))
    lines += ["", "## 报告国家/地区（Top 15）", "",
              "| 国家/地区 | 报告数 | 占比 |", "|---|---:|---:|"]
    for _, r in country_df.head(15).iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["country"], r["reports"], r["percent"]))
    lines += ["", "## 严重结局", "", "| 类别 | 报告数 | 占比 |", "|---|---:|---:|"]
    for _, r in serious_df.iterrows():
        lines.append("| %s | %d | %.1f%% |" % (r["serious"], r["reports"], r["percent"]))
    lines += ["", "| 结局类型 | 报告数 | 占全部报告 |", "|---|---:|---:|"]
    for _, r in type_df.iterrows():
        lines.append("| %s (%s) | %d | %.1f%% |" % (
            r["outcome"], r["outcome_code"], r["reports"], r["percent"]))
    lines += ["", "> 严重报告定义为 OUTC 表中出现 DE/LT/HO/DS/CA/RI/OT 任一结局；",
              "> 同一报告可有多种结局，因此各类型占比之和可超过严重报告总占比。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("reports=%d serious=%d (%.1f%%)" % (n_total, n_serious, pct(n_serious, n_total)))
    print("sex:", sex_counts.to_dict())
    print("age:", age_counts.to_dict())
    print("age median:", age_stats)
    print("country top:", country_counts.head(10).to_dict())
    print("serious types:", {d["outcome_code"]: d["reports"] for d in type_counts})
    print("Wrote", xlsx)
    print("Wrote", md)


if __name__ == "__main__":
    main()
