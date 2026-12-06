# coding: utf-8
"""Phase 0 - drug name probe.  This is a hard gate: run it before anything else.

Probing the raw DRUG table answers three questions that decide whether the
whole analysis is meaningful:

  1. which name variants actually occur (generic / brand / code / salt /
     misspellings) and how many reports each covers;
  2. whether a substring match pulls in a different drug (e.g. 'insulin' ->
     'insulin glargine', 'insulin lispro');
  3. whether there are enough reports to make disproportionality stable.

Usage:
    python probe_drug.py --db faers_all.duckdb \
        --term inclisiran --term leqvio --term kjx-839 \
        --outdir work/inclisiran
"""
from __future__ import annotations

import argparse
import os

from common import (cohort_meta, connect_main, ensure_dir, pct, write_json)

MIN_USEFUL_REPORTS = 100


def probe_term(con, term, limit):
    pat = term.strip().lower()
    variants = con.execute("""
        SELECT lower(trim(d.drugname)) AS drugname,
               count(DISTINCT r.report_id) AS reports,
               count(*) AS drug_rows
        FROM drug_l d JOIN report r ON d.primaryid = r.primaryid
        WHERE lower(d.drugname) LIKE ?
        GROUP BY 1 ORDER BY 2 DESC LIMIT ?
    """, ["%" + pat + "%", limit]).df()
    total = con.execute("""
        SELECT count(DISTINCT r.report_id)
        FROM drug_l d JOIN report r ON d.primaryid = r.primaryid
        WHERE lower(d.drugname) LIKE ?
    """, ["%" + pat + "%"]).fetchone()[0]
    return {"term": term, "pattern": "%" + pat + "%", "reports": int(total),
            "variants": variants.to_dict("records")}


def union_stats(con, terms):
    likes = " OR ".join("lower(d.drugname) LIKE ?" for _ in terms)
    params = ["%" + t.strip().lower() + "%" for t in terms]
    total = con.execute("""
        SELECT count(DISTINCT r.report_id)
        FROM drug_l d JOIN report r ON d.primaryid = r.primaryid
        WHERE %s
    """ % likes, params).fetchone()[0]
    roles = con.execute("""
        SELECT coalesce(upper(trim(d.role_cod)), '') AS role_cod,
               count(DISTINCT r.report_id) AS reports
        FROM drug_l d JOIN report r ON d.primaryid = r.primaryid
        WHERE %s
        GROUP BY 1 ORDER BY 2 DESC
    """ % likes, params).df()
    years = con.execute("""
        SELECT substr(trim(r.rept_dt), 1, 4) AS year,
               count(DISTINCT r.report_id) AS reports
        FROM drug_l d JOIN report r ON d.primaryid = r.primaryid
        WHERE %s AND regexp_full_match(trim(r.rept_dt), '[0-9]{8}')
        GROUP BY 1 ORDER BY 1
    """ % likes, params).df()
    return int(total), roles.to_dict("records"), years.to_dict("records")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True, help="faers_all.duckdb (read-only)")
    ap.add_argument("--term", action="append", required=True,
                    help="substring to probe; repeat for each alias")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--limit", type=int, default=40,
                    help="max name variants listed per term")
    args = ap.parse_args()

    ensure_dir(args.outdir)
    con = connect_main(args.db)
    probes = [probe_term(con, t, args.limit) for t in args.term]
    total, roles, years = union_stats(con, args.term)
    con.close()

    variants = sorted({v["drugname"] for p in probes for v in p["variants"]})
    verdict = "PASS" if total >= MIN_USEFUL_REPORTS else "FAIL"
    if total < MIN_USEFUL_REPORTS:
        note = ("Only %d reports: disproportionality estimates are unstable and "
                "the analysis is not worth running without a strong reason." % total)
    else:
        note = "%d reports: enough for PT-level disproportionality." % total

    result = {
        "phase": 0,
        "terms": [p["term"] for p in probes],
        "probes": probes,
        "union_reports": total,
        "role_distribution": roles,
        "reports_by_year": years,
        "variant_names": variants,
        "min_useful_reports": MIN_USEFUL_REPORTS,
        "verdict": verdict,
        "note": note,
    }
    write_json(os.path.join(args.outdir, "phase0_probe.json"), result)

    lines = ["# Phase 0 药品名称探测", "",
             "| 检索词 | 命中报告数 | 名称变体数 |", "|---|---:|---:|"]
    for p in probes:
        lines.append("| `%s` | %d | %d |" % (p["term"], p["reports"], len(p["variants"])))
    lines += ["", "**合并去重后报告数：%d**（阈值 %d）→ **%s**" % (
        total, MIN_USEFUL_REPORTS, verdict), "", "> " + note, "",
        "## 角色分布（PS=首要怀疑药）", "", "| role_cod | 报告数 | 占比 |", "|---|---:|---:|"]
    for r in roles:
        lines.append("| %s | %d | %.1f%% |" % (
            r["role_cod"] or "(空)", r["reports"], pct(r["reports"], total)))
    lines += ["", "## 按报告年份", "", "| 年份 | 报告数 |", "|---|---:|"]
    for y in years:
        lines.append("| %s | %d |" % (y["year"], y["reports"]))

    lines += ["", "## 名称变体（必须人工确认没有混入别的药）", ""]
    for p in probes:
        lines.append("### `%s`" % p["term"])
        lines.append("")
        lines.append("| drugname | 报告数 | 记录数 |")
        lines.append("|---|---:|---:|")
        for v in p["variants"]:
            lines.append("| %s | %d | %d |" % (v["drugname"], v["reports"], v["drug_rows"]))
        lines.append("")

    lines += ["> 确认检索式之前不要继续。子串匹配极易混入同类药"
              "（如 insulin 命中 insulin glargine），必须逐行核对上表。", ""]
    with open(os.path.join(args.outdir, "phase0_probe.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("[phase0] reports=%d variants=%d verdict=%s" % (total, len(variants), verdict))
    for p in probes:
        print("[phase0]   %-14s reports=%d variants=%d" % (
            p["term"], p["reports"], len(p["variants"])))
    print("[phase0] wrote %s" % os.path.join(args.outdir, "phase0_probe.md"))
    if verdict == "FAIL":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
