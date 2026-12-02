# coding: utf-8
"""Map FAERS PT to MedDRA primary SOC and compute SOC-level disproportionality.

Input:
  - a licensed MedDRA ASCII distribution containing MedAscii/mdhier.asc
    (llt.asc is optional and improves coverage via LLT -> PT)
  - the merged FAERS quarter CSV from FAERS-data-toolkit

Primary SOC rule follows WangLabCSU/faers R package: keep the mdhier row with
primary_soc_fg == 'Y' per PT (first one if several / none).

Usage:
    python soc_analysis.py --meddra "D:\\MedDRA_26.1_English" --quarter 2026Q3
"""
import argparse
import math
import os
import re

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
MERGED = os.path.join(BASE, "FAERS-data-toolkit", "FAERSdataMerge", "faersDataLightGBM.csv")
OUTDIR = os.path.join(BASE, "output")
DRUG_RE = r"inclisiran|leqvio"

MDHIER_NAMES = ["pt_code", "hlt_code", "hlgt_code", "soc_code", "pt_name", "hlt_name",
                "hlgt_name", "soc_name", "soc_abbrev", "null_field", "pt_soc_code",
                "primary_soc_fg"]
LLT_NAMES = ["llt_code", "llt_name", "pt_code", "llt_whoart_code", "llt_harts_code",
             "llt_costart_sym", "llt_icd9_code", "llt_icd9cm_code", "llt_icd10_code",
             "llt_currency", "llt_jart_code"]


def find_meddra_files(root):
    """Locate MedAscii/mdhier.asc (and llt.asc) under the MedDRA directory."""
    if not os.path.isdir(root):
        raise SystemExit("MedDRA directory not found: %s" % root)
    candidates = []
    if os.path.basename(root).lower() == "medascii":
        candidates.append(root)
    for dirpath, dirnames, _ in os.walk(root):
        for d in dirnames:
            if d.lower() == "medascii":
                candidates.append(os.path.join(dirpath, d))
    if not candidates:
        candidates = [root]
    found = {}
    for d in candidates:
        for f in os.listdir(d):
            low = f.lower()
            if low == "mdhier.asc":
                found["mdhier"] = os.path.join(d, f)
            elif low == "llt.asc":
                found["llt"] = os.path.join(d, f)
    if "mdhier" not in found:
        raise SystemExit("Cannot find MedAscii/mdhier.asc under %s" % root)
    return found


def read_asc(path, names):
    """MedDRA ASCII files are '$' delimited with no header row."""
    df = pd.read_csv(path, sep="$", header=None, dtype=str, keep_default_na=False,
                     on_bad_lines="skip", engine="python")
    df = df.iloc[:, :len(names)].copy()
    df.columns = names
    return df.apply(lambda s: s.str.strip())


def build_mapping_xlsx(path):
    """Read a Chinese/English MedDRA Excel dictionary (e.g. MedDRA-25.1中英文版本.xlsx).

    Required columns: PT code, PT English, SOC code, SOC English, primary_soc_fg.
    Optional: LLT code, LLT English (greatly improves coverage for non-standard FAERS PTs).
    """
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["MedDRA-25.1版本"] if "MedDRA-25.1版本" in wb.sheetnames else wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = [str(c).strip() if c is not None else "" for c in next(rows)]
    idx = {name: i for i, name in enumerate(header)}
    required = ["PT code", "PT English", "SOC code", "SOC English", "primary_soc_fg"]
    missing = [c for c in required if c not in idx]
    if missing:
        raise SystemExit("MedDRA xlsx missing columns: %s (found %s)" % (missing, header))
    mdhier_rows, llt_rows = [], []
    for r in rows:
        def cell(name):
            i = idx.get(name)
            return "" if i is None or r[i] is None else str(r[i]).strip()
        mdhier_rows.append({
            "pt_code": cell("PT code"), "pt_name": cell("PT English"),
            "soc_code": cell("SOC code"), "soc_name": cell("SOC English"),
            "soc_abbrev": cell("SOC Abbrev"), "primary_soc_fg": cell("primary_soc_fg").upper(),
        })
        if "LLT code" in idx and "LLT English" in idx:
            llt_rows.append({"llt_code": cell("LLT code"), "llt_name": cell("LLT English"),
                             "pt_code": cell("PT code")})
    wb.close()
    mdhier = pd.DataFrame(mdhier_rows)
    llt = pd.DataFrame(llt_rows) if llt_rows else None
    return _primary_and_maps(mdhier, llt)


def build_mapping(files):
    mdhier = read_asc(files["mdhier"], MDHIER_NAMES)
    llt = read_asc(files["llt"], LLT_NAMES) if "llt" in files else None
    return _primary_and_maps(mdhier, llt)


def _primary_and_maps(mdhier, llt):
    multi_primary = 0
    rows = []
    for pt_code, grp in mdhier.groupby("pt_code", sort=False):
        prim = grp[grp["primary_soc_fg"] == "Y"]
        if len(prim) > 1:
            multi_primary += 1
        chosen = prim.iloc[0] if len(prim) else grp.iloc[0]
        rows.append({
            "pt_code": pt_code,
            "pt_name": chosen["pt_name"],
            "soc_code": chosen["soc_code"],
            "soc_name": chosen["soc_name"],
            "soc_abbrev": chosen["soc_abbrev"],
            "primary_soc_fg": chosen["primary_soc_fg"],
        })
    primary = pd.DataFrame(rows)

    pt_name_map = dict(zip(primary["pt_name"].str.lower(), primary["pt_code"]))
    if llt is not None and len(llt):
        llt_name_map = dict(zip(llt["llt_name"].str.lower(), llt["pt_code"]))
    else:
        llt_name_map = {}
    return primary, pt_name_map, llt_name_map, multi_primary


def map_reac_pts(pts, pt_name_map, llt_name_map, primary):
    """Map raw REAC pt strings to MedDRA PT / primary SOC."""
    soc_by_code = primary.set_index("pt_code")[["soc_code", "soc_name", "soc_abbrev",
                                                "pt_name", "primary_soc_fg"]].to_dict("index")
    out = []
    for raw in sorted(set(pts)):
        key = str(raw).strip().lower()
        code = pt_name_map.get(key)
        source = "PT_name" if code else ""
        if not code:
            code = llt_name_map.get(key)
            source = "LLT_name" if code else ""
        if code and code in soc_by_code:
            info = soc_by_code[code]
            out.append({
                "pt_raw": key, "pt_std": info["pt_name"], "pt_code": code,
                "soc_code": info["soc_code"], "soc_name": info["soc_name"],
                "soc_abbrev": info["soc_abbrev"],
                "primary_soc_fg": info["primary_soc_fg"], "match_source": source or "unmatched",
            })
        else:
            out.append({
                "pt_raw": key, "pt_std": "", "pt_code": "", "soc_code": "", "soc_name": "",
                "soc_abbrev": "", "primary_soc_fg": "", "match_source": "unmatched",
            })
    return pd.DataFrame(out)


def ror_prr(a, b, c, d):
    vals = [a, b, c, d]
    corrected = any(x == 0 for x in vals)
    if corrected:
        a, b, c, d = [x + 0.5 for x in vals]
    ror = (a * d) / (b * c)
    se = math.sqrt(1.0 / a + 1.0 / b + 1.0 / c + 1.0 / d)
    prr = (a / (a + b)) / (c / (c + d))
    chi2 = (a + b + c + d) * (abs(a * d - b * c) - (a + b + c + d) / 2.0) ** 2 / (
        (a + b) * (c + d) * (a + c) * (b + d))
    # chi-square(1df) survival function = erfc(sqrt(x/2)), no scipy needed
    p = math.erfc(math.sqrt(max(chi2, 0) / 2.0))
    return {
        "ROR": ror, "ROR_CI_low": math.exp(math.log(ror) - 1.96 * se),
        "ROR_CI_high": math.exp(math.log(ror) + 1.96 * se),
        "PRR": prr, "chi2_yates": chi2, "p_value": p, "corrected_0.5": corrected,
    }


def bh_fdr(pvals):
    """Benjamini-Hochberg adjusted q values."""
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    if n == 0:
        return p
    order = np.argsort(p)
    ranked = p[order] * n / (np.arange(n) + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.clip(q, 0, 1)
    return out


def compute_soc_signal(merged, reac_map, drug_pattern):
    df = merged.copy()
    df["report_id"] = df["caseid"].fillna(df["primaryid"])
    df["drugname"] = df["drugname"].astype(str).str.lower()
    df["pt"] = df["pt"].astype(str).str.strip().str.lower()
    df = df.merge(reac_map[["pt_raw", "pt_code", "soc_code", "soc_name"]],
                  left_on="pt", right_on="pt_raw", how="left")
    is_drug = df["drugname"].str.contains(drug_pattern, regex=True, na=False)
    drug_reports = set(df.loc[is_drug, "report_id"])
    all_reports = set(df["report_id"])
    other_reports = all_reports - drug_reports

    rows = []
    for soc_code, grp in df.dropna(subset=["soc_code"]).groupby("soc_code"):
        if not soc_code:
            continue
        soc_reports = set(grp["report_id"])
        a = len(drug_reports & soc_reports)
        c = len(other_reports & soc_reports)
        b, d = len(drug_reports) - a, len(other_reports) - c
        rows.append({
            "SOC_code": soc_code, "SOC_name": grp["soc_name"].iloc[0],
            "a": a, "b": b, "c": c, "d": d,
            **ror_prr(a, b, c, d),
        })
    result = pd.DataFrame(rows)
    if not result.empty:
        result["q_value_BH"] = bh_fdr(result["p_value"].tolist())
        result["signal_ROR"] = (result["ROR_CI_low"] > 1) & (result["a"] >= 3)
        result["signal_PRR"] = (result["PRR"] >= 2) & (result["chi2_yates"] >= 4) & (result["a"] >= 3)
        result = result.sort_values("a", ascending=False).reset_index(drop=True)
    return result, len(drug_reports), len(other_reports)


def write_outputs(reac_map, result, coverage, n_drug, n_other, quarter, outdir, multi_primary):
    os.makedirs(outdir, exist_ok=True)
    xlsx = os.path.join(outdir, "soc_signal_%s.xlsx" % quarter)
    md = os.path.join(outdir, "soc_signal_%s.md" % quarter)
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        result.to_excel(w, sheet_name="soc_signal", index=False)
        reac_map.to_excel(w, sheet_name="pt_to_soc", index=False)
        coverage.to_excel(w, sheet_name="coverage", index=False)
        reac_map[reac_map["match_source"] == "unmatched"].to_excel(
            w, sheet_name="unmatched_pt", index=False)

    lines = ["# 英克司兰 FAERS SOC 级信号（MedDRA 主要 SOC，%s）" % quarter, "",
             "## 数据来源与方法",
             "- 原始 PT → MedDRA 标准 PT → 主要 SOC：`mdhier.asc` 中 `primary_soc_fg='Y'`，每个 PT 取一条（多主要 SOC 的取第一条，共 %d 个 PT 受影响）" % multi_primary,
             "- 优先用标准 PT 名称匹配，未命中再用 LLT 名称匹配；未匹配 PT 单列报告，不静默丢弃",
             "- 四格表按报告去重（caseid，缺失回退 primaryid），a/b/c/d 与 PT 级口径一致",
             "- ROR/PRR 95%CI 用 Altman 公式；p 值来自 Yates χ²(1df)；q 值为 Benjamini–Hochberg FDR 校正",
             "", "## 映射覆盖率", ""]
    for _, r in coverage.iterrows():
        lines.append("- %s：%d" % (r["item"], r["value"]))
    lines += ["", "## SOC 级信号（按报告数 a 排序）", "",
              "| SOC | a | b | c | d | ROR (95%CI) | PRR | χ² | p | q(FDR) | ROR信号 | PRR信号 |",
              "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|:---:|:---:|"]
    for _, r in result.iterrows():
        lines.append("| %s | %d | %d | %d | %d | %.2f (%.2f–%.2f) | %.2f | %.1f | %.3g | %.3g | %s | %s |" % (
            r["SOC_name"], r["a"], r["b"], r["c"], r["d"], r["ROR"], r["ROR_CI_low"],
            r["ROR_CI_high"], r["PRR"], r["chi2_yates"], r["p_value"], r["q_value_BH"],
            "✔" if r["signal_ROR"] else "", "✔" if r["signal_PRR"] else ""))
    lines += ["", "- 英克司兰报告 %d 份；其他药物报告 %d 份" % (n_drug, n_other),
              "", "> 报告比例失衡不等于发生率或因果关系；多重 SOC 归属已按主要 SOC 归并。", ""]
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("Wrote %s" % xlsx, flush=True)
    print("Wrote %s" % md, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--meddra", required=True,
                    help="MedDRA ASCII directory (contains MedAscii/mdhier.asc) or a MedDRA Excel dictionary (.xlsx)")
    ap.add_argument("--merged", default=MERGED)
    ap.add_argument("--quarter", default="2026Q3")
    ap.add_argument("--drug", default=DRUG_RE)
    ap.add_argument("--outdir", default=OUTDIR)
    args = ap.parse_args()

    if args.meddra.lower().endswith((".xlsx", ".xlsm")):
        print("MedDRA source: xlsx %s" % args.meddra, flush=True)
        primary, pt_name_map, llt_name_map, multi_primary = build_mapping_xlsx(args.meddra)
    else:
        files = find_meddra_files(args.meddra)
        print("MedDRA files: %s" % files, flush=True)
        primary, pt_name_map, llt_name_map, multi_primary = build_mapping(files)
    print("MedDRA primary-SOC PTs: %d (with LLT names: %d, multi-primary: %d)" % (
        len(primary), len(llt_name_map), multi_primary), flush=True)

    merged = pd.read_csv(args.merged, dtype=str, keep_default_na=False, low_memory=False,
                         on_bad_lines="skip",
                         usecols=["primaryid", "caseid", "drugname", "pt"])
    print("Merged rows: %d" % len(merged), flush=True)
    reac_map = map_reac_pts(merged["pt"], pt_name_map, llt_name_map, primary)
    counts = reac_map["match_source"].value_counts().to_dict()
    coverage = pd.DataFrame([
        {"item": "unique_PT_in_FAERS", "value": len(reac_map)},
        {"item": "matched_by_PT_name", "value": counts.get("PT_name", 0)},
        {"item": "matched_by_LLT_name", "value": counts.get("LLT_name", 0)},
        {"item": "unmatched", "value": counts.get("unmatched", 0)},
    ])
    print("PT mapping: %s" % counts, flush=True)

    result, n_drug, n_other = compute_soc_signal(merged, reac_map, args.drug)
    print("SOCs analysed: %d (drug reports=%d, other=%d)" % (
        len(result), n_drug, n_other), flush=True)
    print(result.head(15)[["SOC_name", "a", "ROR", "ROR_CI_low", "q_value_BH"]].to_string(index=False),
          flush=True)
    write_outputs(reac_map, result, coverage, n_drug, n_other, args.quarter, args.outdir,
                  multi_primary)


if __name__ == "__main__":
    main()
