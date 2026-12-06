# coding: utf-8
"""Run phases 0-6 in order and self-check the exit contract.

Each phase is a separate script on purpose: you can rerun one phase without
paying for the others, and every step stays inspectable on its own.

    python run_pipeline.py --db faers_all.duckdb ^
        --drug "inclisiran|leqvio" --label 英克司兰 --role all ^
        --tag 2021Q1_2026Q3 --workdir work/inclisiran

Phase 0 is a gate.  With --probe-only the pipeline stops after printing the
name-hit table; nothing is written to the shared database at any point.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

from common import ensure_dir, read_json, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
DEFAULT_MEDDRA = r"F:\yql桌面文件\2023列净文章\词典\MedDRA-25.1中英文版本.xlsx"


def run(script, args):
    cmd = [PY, os.path.join(HERE, script)] + [str(a) for a in args]
    print("\n>>> %s" % " ".join(os.path.basename(c) if i == 0 else c
                                for i, c in enumerate(cmd[1:])), flush=True)
    proc = subprocess.run(cmd, cwd=HERE)
    if proc.returncode != 0:
        raise SystemExit("%s failed with exit code %d" % (script, proc.returncode))


def _bad_numbers(obj, path=""):
    """Recursively find NaN/inf floats.  A substring check would fire on
    'infections_and_infestations', which is a legitimate key."""
    import math
    bad = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            bad += _bad_numbers(v, "%s/%s" % (path, k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bad += _bad_numbers(v, "%s[%d]" % (path, i))
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            bad.append(path)
    return bad


def self_check(outdir):
    problems, notes = [], []

    required = ["phase0_probe.json", "cohort.json", "cohort.duckdb",
                "pt_signals.csv", "pt_signals.json", "soc_signals.csv",
                "soc_signals.json", "demographics.json", "tto.json",
                "case_context.json", "results_faers.json"]
    for name in required:
        if not os.path.isfile(os.path.join(outdir, name)):
            problems.append("missing artifact: %s" % name)

    if problems:
        return problems, notes

    cohort = read_json(os.path.join(outdir, "cohort.json"))
    sig = read_json(os.path.join(outdir, "pt_signals.json"))
    soc = read_json(os.path.join(outdir, "soc_signals.json"))
    demo = read_json(os.path.join(outdir, "demographics.json"))
    tto = read_json(os.path.join(outdir, "tto.json"))
    res = read_json(os.path.join(outdir, "results_faers.json"))
    n = int(cohort["reports"])

    checks = [
        ("cohort reports == PT-phase reports", n == sig["n_drug"]),
        ("cohort reports == demographics reports", n == demo["reports"]),
        ("cohort reports == comparator + drug", sig["n_total"] == sig["n_drug"] + sig["n_other"]),
        ("PT a >= min_a for every row", all(r["a"] >= 2 for r in sig["top_by_a"])),
        ("SOC table non-empty", soc["n_soc"] > 0),
        ("TTO calculable <= drug records", tto["with_exact_TTO"] <= tto["drug_records"]),
        ("numbers.reports_drug matches cohort", res["numbers"]["reports_drug"] == n),
        ("numbers has PT block", isinstance(res["numbers"].get("pt"), dict)
         and len(res["numbers"]["pt"]) > 0),
        ("numbers has SOC block", isinstance(res["numbers"].get("soc"), dict)),
        ("figures referenced", len(res.get("figures", [])) >= 3),
        ("tables referenced", len(res.get("tables", [])) == 2),
    ]
    for name, ok in checks:
        if ok:
            notes.append("PASS  " + name)
        else:
            problems.append("FAIL  " + name)

    forbidden = _bad_numbers(res)
    for path in forbidden:
        problems.append("non-finite number in results_faers.json: %s" % path)

    if tto["with_exact_TTO"] < 0.2 * tto["drug_records"]:
        notes.append("WARN  only %.1f%% of drug records have a calculable TTO; "
                     "report the proportion, not just the median" % (
                         100.0 * tto["with_exact_TTO"] / max(tto["drug_records"], 1)))

    return problems, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True)
    ap.add_argument("--drug", required=True, help="regex on drugname")
    ap.add_argument("--label", required=True, help="display name, e.g. 英克司兰")
    ap.add_argument("--term", action="append", default=None,
                    help="name(s) for the phase-0 probe; default: split --drug on '|'")
    ap.add_argument("--role", required=True,
                    help="'all' or role_cod list such as 'PS'")
    ap.add_argument("--tag", required=True, help="e.g. 2021Q1_2026Q3")
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--meddra", default=os.environ.get("FAERS_MEDDRA", DEFAULT_MEDDRA))
    ap.add_argument("--approval-date", default=None,
                    help="YYYY-MM-DD; dates before it are treated as entry errors")
    ap.add_argument("--drug-en", default=None, help="English drug name for the manuscript")
    ap.add_argument("--condition", default="")
    ap.add_argument("--min-a", type=int, default=2)
    ap.add_argument("--probe-only", action="store_true",
                    help="stop after phase 0 (the name gate)")
    ap.add_argument("--skip-figures", action="store_true")
    ap.add_argument("--skip-soc", action="store_true")
    ap.add_argument("--check-only", action="store_true",
                    help="skip all phases and only re-run the self-check")
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args()

    out = ensure_dir(args.workdir)
    if args.check_only:
        problems, notes = self_check(out)
        for n in notes:
            print(" ", n)
        for p in problems:
            print(" ", p)
        raise SystemExit(1 if problems else 0)

    terms = args.term or [t for t in args.drug.split("|") if t.strip()]

    run("probe_drug.py", ["--db", args.db, "--outdir", out]
        + sum([["--term", t] for t in terms], []))
    if args.probe_only:
        print("\nPhase 0 gate reached.  Review %s before continuing."
              % os.path.join(out, "phase0_probe.md"))
        return

    run("make_cohort.py", ["--db", args.db, "--drug", args.drug,
                           "--role", args.role, "--workdir", out]
        + (["--rebuild"] if args.rebuild else []))

    run("signal.py", ["--db", args.db, "--cohort", os.path.join(out, "cohort.duckdb"),
                      "--outdir", out, "--tag", args.tag, "--label", args.label,
                      "--min-a", args.min_a])

    if not args.skip_soc:
        if not os.path.isfile(args.meddra):
            raise SystemExit("MedDRA dictionary not found: %s\n"
                             "Pass --meddra or set FAERS_MEDDRA." % args.meddra)
        run("soc.py", ["--db", args.db, "--cohort", os.path.join(out, "cohort.duckdb"),
                       "--meddra", args.meddra, "--outdir", out,
                       "--tag", args.tag, "--label", args.label])

    clinical_args = ["--db", args.db, "--cohort", os.path.join(out, "cohort.duckdb"),
                     "--outdir", out, "--tag", args.tag, "--label", args.label]
    if args.approval_date:
        clinical_args += ["--approval-date", args.approval_date]
    run("clinical.py", clinical_args)

    if not args.skip_figures:
        run("figures.py", ["--outdir", out, "--label", args.drug_en or args.label])

    run("export_results.py", ["--outdir", out, "--tag", args.tag,
                              "--drug", args.drug_en or args.label,
                              "--condition", args.condition])

    problems, notes = self_check(out)
    lines = ["# Pipeline self-check", "",
             "- status: **%s**" % ("PASS" if not problems else "FAIL"),
             "- workdir: `%s`" % out, "", "## Checks", ""]
    lines += ["- " + n for n in notes] if notes else ["- (none)"]
    if problems:
        lines += ["", "## Problems", ""] + ["- " + p for p in problems]
    path = os.path.join(out, "pipeline_report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("\n==== SELF-CHECK ====")
    for n in notes:
        print(" ", n)
    for p in problems:
        print(" ", p)
    print("\nreport ->", path)
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
