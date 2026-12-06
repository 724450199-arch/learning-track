# coding: utf-8
"""Phase 3 - map PT to MedDRA primary SOC and run SOC-level disproportionality.

The PT -> primary SOC rule follows the mdhier table: for each PT keep the row
with ``primary_soc_fg == 'Y'`` (first one when several exist).  Raw FAERS PT
strings are matched to standard PT names first, then to LLT names; unmatched
PTs are reported, never silently dropped.

Usage:
    python soc.py --db faers_all.duckdb --cohort work/inclisiran/cohort.duckdb ^
        --meddra "D:/MedDRA/MedDRA-25.1.xlsx" --outdir work/inclisiran ^
        --tag 2021Q1_2026Q3 --label 英克司兰
"""
from __future__ import annotations

import argparse
import os

import pandas as pd

from common import (attach_cohort, bcpnn, bh_fdr, connect_main, ensure_dir,
                    ror_prr, write_json)

MDHIER_NAMES = ["pt_code", "hlt_code", "hlgt_code", "soc_code", "pt_name", "hlt_name",
                "hlgt_name", "soc_name", "soc_abbrev", "null_field", "pt_soc_code",
                "primary_soc_fg"]
LLT_NAMES = ["llt_code", "llt_name", "pt_code", "llt_whoart_code", "llt_harts_code",
             "llt_costart_sym", "llt_icd9_code", "llt_icd9cm_code", "llt_icd10_code",
             "llt_currency", "llt_jart_code"]


# --------------------------------------------------------------- MedDRA input
def find_meddra_files(root):
    """Locate MedAscii/mdhier.asc (and llt.asc) under a MedDRA directory."""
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
    df = pd.read_csv(path, sep="$", header=None, dtype=str, keep_default_na=False,
                     on_bad_lines="skip", engine="python")
    df = df.iloc[:, :len(names)].copy()
    df.columns = names
    return df.apply(lambda s: s.str.strip())


def build_mapping_xlsx(path):
    """Read a MedDRA dictionary Excel file (Chinese/English editions both work).

    Required columns: PT code, PT English, SOC code, SOC English, primary_soc_fg.
    Optional: LLT code, LLT English (improves coverage for non-standard PTs).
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
            "pt_code": pt_code, "pt_name": chosen["pt_name"],
            "soc_code": chosen["soc_code"], "soc_name": chosen["soc_name"],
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
                "primary_soc_fg": info["primary_soc_fg"],
                "match_source": source or "unmatched",
            })
        else:
            out.append({
                "pt_raw": key, "pt_std": "", "pt_code": "", "soc_code": "",
                "soc_name": "", "soc_abbrev": "", "primary_soc_fg": "",
                "match_source": "unmatched",
            })
    return pd.DataFrame(out)


# ------------------------------------------------------------------ analysis
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True)
    ap.add_argument("--cohort", required=True)
    ap.add_argument("--meddra", required=True,
                    help="MedDRA .xlsx dictionary or a directory containing MedAscii/mdhier.asc")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    ap.add_argument("--label", default="该药")
    args = ap.parse_args()

    ensure_dir(args.outdir)
    if args.meddra.lower().endswith((".xlsx", ".xlsm")):
        primary, pt_name_map, llt_name_map, multi_primary = build_mapping_xlsx(args.meddra)
    else:
        primary, pt_name_map, llt_name_map, multi_primary = build_mapping(
            find_meddra_files(args.meddra))

    con = connect_main(args.db)
    attach_cohort(con, args.cohort)

    pts = con.execute("SELECT pt FROM pt_counts").df()["pt"].tolist()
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
        JOIN ch.drug_reports d ON d.report_id = r.report_id
        JOIN pt_soc_map s ON lower(trim(x.pt)) = s.pt_raw
        GROUP BY 1
    """)
    all_soc = con.execute("SELECT * FROM soc_all").df()
    drug_soc = con.execute("SELECT * FROM soc_drug").df()
    n_drug = con.execute("SELECT count(*) FROM ch.drug_reports").fetchone()[0]
    n_total = con.execute("SELECT count(*) FROM report").fetchone()[0]
    con.close()

    n_other = n_total - n_drug
    df = all_soc.merge(drug_soc, on="soc_code", how="left")
    df["a"] = df["a"].fillna(0).astype(int)
    df["c"] = df["n"] - df["a"]
    df["b"] = n_drug - df["a"]
    df["d"] = n_other - df["c"]

    rows = []
    for r in df.itertuples(index=False):
        a, b, c, d = int(r.a), int(r.b), int(r.c), int(r.d)
        rows.append({"SOC_code": r.soc_code, "SOC_name": r.soc_name,
                     "a": a, "b": b, "c": c, "d": d,
                     **ror_prr(a, b, c, d), **bcpnn(a, b, c, d)})
    res = pd.DataFrame(rows)
    res["q_value_BH"] = bh_fdr(res["p_value"].tolist())
    res["signal_ROR"] = (res["ROR_CI_low"] > 1) & (res["a"] >= 3)
    res["signal_PRR"] = (res["PRR"] >= 2) & (res["chi2_yates"] >= 4) & (res["a"] >= 3)
    res["signal_BCPNN"] = (res["IC025"] > 0) & (res["a"] >= 3)
    res = res.sort_values("a", ascending=False).reset_index(drop=True)

    xlsx = os.path.join(args.outdir, "soc_signals.xlsx")
    csv = os.path.join(args.outdir, "soc_signals.csv")
    res.to_csv(csv, index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame([{"period": args.tag, "n_drug": n_drug, "n_other": n_other,
                       "n_soc": len(res), "n_ror_sig": int(res["signal_ROR"].sum()),
                       "n_prr_sig": int(res["signal_PRR"].sum()),
                       "n_bcpnn_sig": int(res["signal_BCPNN"].sum())}]).to_excel(
            w, sheet_name="summary", index=False)
        res.to_excel(w, sheet_name="soc_signal", index=False)
        reac_map.to_excel(w, sheet_name="pt_to_soc", index=False)
        coverage.to_excel(w, sheet_name="coverage", index=False)
        reac_map[reac_map["match_source"] == "unmatched"].to_excel(
            w, sheet_name="unmatched_pt", index=False)

    lines = ["# %s FAERS SOC 级信号（MedDRA 主要 SOC，%s）" % (args.label, args.tag), "",
             "## 数据来源与方法",
             "- PT → MedDRA 主要 SOC（`primary_soc_fg='Y'`，多主要 SOC 取第一条，共 %d 个 PT 受影响）" % multi_primary,
             "- 优先标准 PT 名称匹配，未命中用 LLT 名称兜底；未匹配 PT 单列",
             "- 四格表按报告去重，与 PT 级口径一致；q 值为 BH-FDR",
             "", "## 映射覆盖率", ""]
    for r in coverage.itertuples(index=False):
        lines.append("- %s：%d" % (r.item, r.value))
    lines += ["", "## SOC 级信号（按 a 排序）", "",
              "| SOC | a | b | c | d | ROR (95%CI) | PRR | χ² | IC025 | q(FDR) | ROR | PRR | BCPNN |",
              "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|:---:|:---:|:---:|"]
    for r in res.itertuples(index=False):
        lines.append("| %s | %d | %d | %d | %d | %.2f (%.2f–%.2f) | %.2f | %.1f | %.2f | %.3g | %s | %s | %s |" % (
            r.SOC_name, r.a, r.b, r.c, r.d, r.ROR, r.ROR_CI_low, r.ROR_CI_high,
            r.PRR, r.chi2_yates, r.IC025, r.q_value_BH,
            "✔" if r.signal_ROR else "", "✔" if r.signal_PRR else "",
            "✔" if r.signal_BCPNN else ""))
    lines += ["", "- 目标药报告 %d 份；其他药物报告 %d 份" % (n_drug, n_other),
              "", "> 报告比例失衡不等于发生率或因果关系。", ""]
    with open(os.path.join(args.outdir, "soc_signals.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    summary = {
        "phase": 3, "tag": args.tag, "label": args.label,
        "n_soc": int(len(res)), "n_ror": int(res["signal_ROR"].sum()),
        "n_prr": int(res["signal_PRR"].sum()),
        "n_bcpnn": int(res["signal_BCPNN"].sum()),
        "coverage": coverage.to_dict("records"),
        "top": res.head(10)[["SOC_name", "a", "ROR", "ROR_CI_low", "ROR_CI_high",
                             "PRR", "IC025", "q_value_BH"]].to_dict("records"),
        "all": res[["SOC_name", "a", "b", "c", "d", "ROR", "ROR_CI_low",
                    "ROR_CI_high", "PRR", "IC025", "q_value_BH",
                    "signal_ROR", "signal_PRR", "signal_BCPNN"]].to_dict("records"),
    }
    write_json(os.path.join(args.outdir, "soc_signals.json"), summary)

    print("[SOC] SOCs=%d ROR=%d PRR=%d BCPNN=%d mapping=%s" % (
        len(res), summary["n_ror"], summary["n_prr"], summary["n_bcpnn"], counts))
    print(res.head(8)[["SOC_name", "a", "ROR", "IC025", "q_value_BH"]].to_string(index=False))
    print("[SOC] wrote %s" % xlsx)


if __name__ == "__main__":
    main()
