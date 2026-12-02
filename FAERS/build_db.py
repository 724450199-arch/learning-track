# coding: utf-8
"""Build a single DuckDB database from the per-quarter FAERS ASCII txt files.

Layout produced:
    faers_all.duckdb
      report      one row per deduplicated case (latest caseversion / fda_dt)
      drug_l      DRUG rows of the latest case version
      reac_l      REAC rows of the latest case version
      outc_l      OUTC rows of the latest case version
      ther_l      THER rows of the latest case version
      rpsr_l      RPSR rows of the latest case version
      indi_l      INDI rows of the latest case version
      drug_reports  distinct report_id mentioning inclisiran/leqvio
      pt_counts     distinct report_id per PT (all reports)
      drug_pt_counts distinct drug report_id per PT

Usage:
    python build_db.py [--start 2021Q1] [--end 2026Q3] [--rebuild]
"""
import argparse
import glob
import os
import time

import duckdb

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw")
DB_PATH = os.path.join(BASE, "faers_all.duckdb")
TMP = os.path.join(BASE, "duckdb_tmp")
DRUG_RE = r"inclisiran|leqvio"

# table -> (file prefix, columns kept)
TABLES = {
    "demo": ("DEMO", ["primaryid", "caseid", "caseversion", "event_dt", "fda_dt",
                      "age", "age_cod", "sex", "wt", "wt_cod", "reporter_country",
                      "occr_country", "rept_dt", "occp_cod", "rept_cod"]),
    "drug": ("DRUG", ["primaryid", "caseid", "drug_seq", "role_cod", "drugname",
                      "route", "dose_amt", "dose_unit", "dose_freq", "dose_vbm"]),
    "reac": ("REAC", ["primaryid", "caseid", "pt", "drug_rec_act"]),
    "outc": ("OUTC", ["primaryid", "caseid", "outc_cod"]),
    "ther": ("THER", ["primaryid", "caseid", "dsg_drug_seq", "start_dt", "end_dt",
                      "dur", "dur_cod"]),
    "rpsr": ("RPSR", ["primaryid", "caseid", "rpsr_cod"]),
    "indi": ("INDI", ["primaryid", "caseid", "indi_drug_seq", "indi_pt"]),
}


def scalar(con, sql):
    return con.execute(sql).fetchone()[0]


def quarter_list(start, end):
    y0, q0 = int(start[:4]), int(start[-1])
    y1, q1 = int(end[:4]), int(end[-1])
    out, y, qn = [], y0, q0
    while (y, qn) <= (y1, q1):
        out.append("%dQ%d" % (y, qn))
        qn += 1
        if qn > 4:
            qn = 1
            y += 1
    return out


def files_for(prefix, quarters):
    files = []
    for q in quarters:
        tag = q[2:4] + q[-2:]  # 2021Q1 -> 21Q1
        p = os.path.join(RAW, q, "%s%s.txt" % (prefix, tag))
        if os.path.isfile(p):
            files.append(p)
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--start", default="2021Q1")
    ap.add_argument("--end", default="2026Q3")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--memory", default="5GB")
    ap.add_argument("--db", default=DB_PATH)
    args = ap.parse_args()

    quarters = quarter_list(args.start, args.end)
    if os.path.isfile(args.db) and args.rebuild:
        os.remove(args.db)
    os.makedirs(TMP, exist_ok=True)

    con = duckdb.connect(args.db)
    con.execute("SET memory_limit='%s'" % args.memory)
    con.execute("SET temp_directory='%s'" % TMP.replace("\\", "/"))
    con.execute("SET threads=6")
    con.execute("SET preserve_insertion_order=false")

    total_rows = {}
    for table, (prefix, cols) in TABLES.items():
        files = files_for(prefix, quarters)
        if not files:
            raise SystemExit("No files for %s" % table)
        missing_q = [q for q in quarters
                     if not os.path.isfile(os.path.join(RAW, q, "%s%s.txt" % (prefix, q[2:4] + q[-2:])))]
        print("[load] %-5s %2d files (missing quarters: %s)" % (
            table, len(files), ", ".join(missing_q) or "none"), flush=True)
        t0 = time.time()
        sel = ", ".join(cols)
        con.execute(
            "CREATE OR REPLACE TABLE %s AS SELECT %s FROM read_csv(?, delim='$', "
            "header=true, quote='', all_varchar=true, union_by_name=true, "
            "ignore_errors=true, null_padding=true, sample_size=4096)" % (table, sel),
            [files])
        n = scalar(con, "SELECT count(*) FROM %s" % table)
        total_rows[table] = n
        print("       %-5s rows=%d  %.1fs" % (table, n, time.time() - t0), flush=True)

    print("[dedup] keeping latest caseversion per caseid", flush=True)
    con.execute("""
        CREATE OR REPLACE TABLE report AS
        WITH ranked AS (
            SELECT *,
                   coalesce(nullif(trim(caseid), ''), primaryid) AS report_id,
                   row_number() OVER (
                       PARTITION BY coalesce(nullif(trim(caseid), ''), primaryid)
                       ORDER BY try_cast(caseversion AS INTEGER) DESC NULLS LAST,
                                try_cast(fda_dt AS BIGINT) DESC NULLS LAST,
                                try_cast(primaryid AS BIGINT) DESC
                   ) AS rn
            FROM demo
        )
        SELECT * EXCLUDE (rn) FROM ranked WHERE rn = 1
    """)
    n_report = scalar(con, "SELECT count(*) FROM report")
    print("       reports=%d (raw demo rows=%d, dropped %d old versions)" % (
        n_report, total_rows["demo"], total_rows["demo"] - n_report), flush=True)

    for table in ["drug", "reac", "outc", "ther", "rpsr", "indi"]:
        con.execute("""
            CREATE OR REPLACE TABLE {t}_l AS
            SELECT x.* FROM {t} x JOIN report r ON x.primaryid = r.primaryid
        """.format(t=table))
        n = scalar(con, "SELECT count(*) FROM %s_l" % table)
        print("       %-5s_l rows=%d (raw %d)" % (table, n, total_rows[table]), flush=True)
        con.execute("DROP TABLE %s" % table)

    print("[aggregate] drug reports and PT counts", flush=True)
    con.execute("""
        CREATE OR REPLACE TABLE drug_reports AS
        SELECT DISTINCT r.report_id
        FROM drug_l d JOIN report r ON d.primaryid = r.primaryid
        WHERE lower(d.drugname) LIKE '%inclisiran%' OR lower(d.drugname) LIKE '%leqvio%'
    """)
    n_drug = scalar(con, "SELECT count(*) FROM drug_reports")
    print("       inclisiran reports=%d" % n_drug, flush=True)

    con.execute("""
        CREATE OR REPLACE TABLE pt_counts AS
        SELECT lower(trim(x.pt)) AS pt, count(DISTINCT r.report_id) AS n
        FROM reac_l x JOIN report r ON x.primaryid = r.primaryid
        WHERE trim(x.pt) <> ''
        GROUP BY 1
    """)
    con.execute("""
        CREATE OR REPLACE TABLE drug_pt_counts AS
        SELECT lower(trim(x.pt)) AS pt, count(DISTINCT r.report_id) AS a
        FROM reac_l x
        JOIN report r ON x.primaryid = r.primaryid
        JOIN drug_reports d ON d.report_id = r.report_id
        WHERE trim(x.pt) <> ''
        GROUP BY 1
    """)
    n_pt = scalar(con, "SELECT count(*) FROM pt_counts")
    print("       distinct PT=%d, PT with drug reports=%d" % (
        n_pt, scalar(con, "SELECT count(*) FROM drug_pt_counts")), flush=True)

    con.execute("CHECKPOINT")
    size = os.path.getsize(args.db) / 1024 / 1024
    print("DB: %s (%.0f MB)" % (args.db, size), flush=True)
    con.close()


if __name__ == "__main__":
    main()
