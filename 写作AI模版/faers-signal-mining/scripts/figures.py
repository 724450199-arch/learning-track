# coding: utf-8
"""Phase 6a - four publication-ready figures from the phase 2/3/4 outputs.

Deliberately minimal and English-only: PT and SOC names in FAERS are English,
and CJK fonts are a common source of silent tofu boxes in headless rendering.

    fig1_pt_ror.png          top 15 PT by report count, ROR with 95% CI
    fig2_soc_ror.png         top 15 SOC by report count, ROR with 95% CI
    fig3_tto.png             time-to-onset distribution
    fig4_reports_by_year.png reports per calendar year

Usage:
    python figures.py --outdir work/inclisiran --label Inclisiran
"""
from __future__ import annotations

import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common import ensure_dir, read_json  # noqa: E402


def forest(df, label_col, title, xlabel, path, top=15):
    d = df.sort_values("a", ascending=False).head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 0.32 * len(d) + 1.4))
    y = range(len(d))
    sig = d["signal_ROR"].fillna(False).astype(bool)
    ax.errorbar(d["ROR"], y,
                xerr=[d["ROR"] - d["ROR_CI_low"], d["ROR_CI_high"] - d["ROR"]],
                fmt="none", ecolor="#666666", elinewidth=1.0, capsize=2.5, zorder=1)
    ax.scatter(d["ROR"], y, s=42,
               c=["#c0392b" if s else "#2c3e50" for s in sig], zorder=2)
    ax.axvline(1.0, color="#999999", linestyle="--", linewidth=1)
    ax.set_xscale("log")
    ax.set_yticks(list(y))
    ax.set_yticklabels([str(v) for v in d[label_col]], fontsize=8)
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_title(title, fontsize=10, loc="left")
    ax.grid(axis="x", alpha=0.25, linewidth=0.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--label", default="Study drug")
    args = ap.parse_args()

    out = args.outdir
    figdir = ensure_dir(os.path.join(out, "figures"))
    pt = pd.read_csv(os.path.join(out, "pt_signals.csv"))
    soc = pd.read_csv(os.path.join(out, "soc_signals.csv"))
    tto = read_json(os.path.join(out, "tto.json"))
    demo = read_json(os.path.join(out, "demographics.json"))

    paths = []
    paths.append(forest(pt, "PT",
                        "Top 15 preferred terms by report count",
                        "Reporting odds ratio (95% CI, log scale)",
                        os.path.join(figdir, "fig1_pt_ror.png")))
    paths.append(forest(soc, "SOC_name",
                        "Top 15 system organ classes by report count",
                        "Reporting odds ratio (95% CI, log scale)",
                        os.path.join(figdir, "fig2_soc_ror.png")))

    vals = [float(v) for v in tto.get("values", [])]
    if vals:
        fig, ax = plt.subplots(figsize=(6.4, 3.6))
        upper = min(max(vals), 730)
        ax.hist([min(v, upper) for v in vals], bins=40, color="#2c3e50", alpha=0.85)
        med = tto.get("median_days")
        if med is not None:
            ax.axvline(med, color="#c0392b", linestyle="--", linewidth=1.2)
            ax.annotate("median %.0f d" % med, xy=(med, ax.get_ylim()[1] * 0.92),
                        xytext=(6, 0), textcoords="offset points",
                        color="#c0392b", fontsize=8)
        ax.set_xlabel("Days from first recorded dose to event (capped at %d)" % upper,
                      fontsize=9)
        ax.set_ylabel("Reports", fontsize=9)
        ax.set_title("Time to onset (n=%d calculable)" % len(vals), fontsize=10, loc="left")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        p = os.path.join(figdir, "fig3_tto.png")
        fig.savefig(p, dpi=200)
        plt.close(fig)
        paths.append(p)

    years = demo.get("by_year", [])
    if years:
        fig, ax = plt.subplots(figsize=(6.4, 3.4))
        ax.bar([str(y["year"]) for y in years], [y["reports"] for y in years],
               color="#2c3e50", alpha=0.85)
        ax.set_ylabel("Reports", fontsize=9)
        ax.set_xlabel("Calendar year (report date)", fontsize=9)
        ax.set_title("%s reports by year" % args.label, fontsize=10, loc="left")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        p = os.path.join(figdir, "fig4_reports_by_year.png")
        fig.savefig(p, dpi=200)
        plt.close(fig)
        paths.append(p)

    for p in paths:
        print("[fig] %s (%.0f KB)" % (p, os.path.getsize(p) / 1024))


if __name__ == "__main__":
    main()
