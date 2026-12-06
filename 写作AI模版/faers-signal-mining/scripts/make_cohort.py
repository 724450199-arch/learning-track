# coding: utf-8
"""Phase 1 - build the drug cohort in a separate, small DuckDB file.

Why a separate file: faers_all.duckdb is a 4 GB shared asset.  Rewriting its
cohort tables for every new drug would force a database rebuild (about an
hour) and would leave the shared file in a state that depends on the last drug
analysed.  Instead the cohort lives in ``<workdir>/cohort.duckdb``:

    drug_reports(report_id)          one row per report mentioning the drug
    drug_pt_counts(pt, a)            report-level PT counts inside the cohort
    drug_rows(...)                   the matching DRUG rows (dose / route)
    meta(key, value)                 provenance: regex, role, counts, time

The main database is attached READ_ONLY and never written.

Usage:
    python make_cohort.py --db faers_all.duckdb ^
        --drug "inclisiran|leqvio" --role all --workdir work/inclisiran
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re

import duckdb

from common import connect_main, ensure_dir, pct, write_json


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True, help="faers_all.duckdb (read-only)")
    ap.add_argument("--drug", required=True,
                    help="case-insensitive regex on drugname, e.g. 'inclisiran|leqvio'")
    ap.add_argument("--role", required=True,
                    help="role_cod filter: 'all' or a comma list, usually 'PS'. "
                         "There is no default on purpose - report which one you used.")
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--rebuild", action="store_true",
                    help="overwrite an existing cohort.duckdb")
    args = ap.parse_args()

    try:
        re.compile(args.drug, re.IGNORECASE)
    except re.error as exc:
        raise SystemExit("invalid --drug regex: %s" % exc)

    ensure_dir(args.workdir)
    cohort_db = os.path.join(args.workdir, "cohort.duckdb")
    if os.path.isfile(cohort_db):
        if not args.rebuild:
            raise SystemExit("%s exists; pass --rebuild to replace it" % cohort_db)
        os.remove(cohort_db)

    role = "TRUE" if args.role.strip().lower() in ("", "all", "*") else (
        "upper(trim(d.role_cod)) IN (%s)" % ", ".join(
            "'%s'" % c.strip().upper() for c in re.split(r"[,+|/ ]+", args.role)
            if c.strip()))

    main_con = connect_main(args.db)
    con = duckdb.connect(cohort_db)
    con.execute("SET memory_limit='4GB'")
    con.execute("SET threads=6")
    con.execute("ATTACH ? AS src (READ_ONLY)", [args.db])

    rx = args.drug
    con.execute("""
        CREATE OR REPLACE TABLE drug_reports AS
        SELECT DISTINCT r.report_id
        FROM src.drug_l d JOIN src.report r ON d.primaryid = r.primaryid
        WHERE regexp_matches(lower(d.drugname), ?) AND %s
    """ % role, [rx])

    con.execute("""
        CREATE OR REPLACE TABLE drug_pt_counts AS
        SELECT lower(trim(x.pt)) AS pt, count(DISTINCT r.report_id) AS a
        FROM src.reac_l x
        JOIN src.report r ON x.primaryid = r.primaryid
        JOIN drug_reports dr ON dr.report_id = r.report_id
        WHERE trim(x.pt) <> ''
        GROUP BY 1
    """)

    con.execute("""
        CREATE OR REPLACE TABLE drug_rows AS
        SELECT DISTINCT r.report_id, d.primaryid, d.drug_seq,
               lower(trim(d.drugname)) AS drugname, upper(trim(d.role_cod)) AS role_cod,
               d.route, d.dose_amt, d.dose_unit, d.dose_freq, d.dose_vbm
        FROM src.drug_l d JOIN src.report r ON d.primaryid = r.primaryid
        WHERE regexp_matches(lower(d.drugname), ?) AND %s
    """ % role, [rx])

    n_reports = con.execute("SELECT count(*) FROM drug_reports").fetchone()[0]
    n_rows = con.execute("SELECT count(*) FROM drug_rows").fetchone()[0]
    n_pt = con.execute("SELECT count(*) FROM drug_pt_counts").fetchone()[0]
    n_total = main_con.execute("SELECT count(*) FROM report").fetchone()[0]
    roles = con.execute("""
        SELECT role_cod, count(DISTINCT report_id) AS reports
        FROM drug_rows GROUP BY 1 ORDER BY 2 DESC
    """).fetchall()

    meta = {
        "drug_regex": rx,
        "role": args.role,
        "reports": str(n_reports),
        "drug_rows": str(n_rows),
        "distinct_pt": str(n_pt),
        "reports_in_faers": str(n_total),
        "created": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_db": os.path.abspath(args.db),
    }
    con.execute("CREATE OR REPLACE TABLE meta(key VARCHAR, value VARCHAR)")
    con.executemany("INSERT INTO meta VALUES (?, ?)", list(meta.items()))
    con.execute("CHECKPOINT")
    con.close()
    main_con.close()

    write_json(os.path.join(args.workdir, "cohort.json"), {
        **meta,
        "role_distribution": [{"role_cod": r, "reports": int(n)} for r, n in roles],
        "cohort_db": cohort_db,
    })

    print("[cohort] regex=%r role=%s" % (rx, args.role))
    print("[cohort] reports=%d (%.1f%% of %d) drug_rows=%d distinct_PT=%d" % (
        n_reports, pct(n_reports, n_total), n_total, n_rows, n_pt))
    for r, n in roles:
        print("[cohort]   role %-4s %d" % (r or "(empty)", n))
    print("[cohort] wrote %s" % cohort_db)


if __name__ == "__main__":
    main()
