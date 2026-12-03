# coding: utf-8
"""Export the report figures as standalone SVG + high-resolution PNG.

Figures are generated with the same functions used by make_report_pdf.py, so
they match the PDF exactly. PNG is rasterised with Edge headless at 2x.

Usage:
    python make_figures.py [--tag 2021Q1_2026Q3] [--scale 2]
"""
import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

from make_report_pdf import bar_svg, forest_svg, hist_svg, load_chinese_maps

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def svg_size(svg):
    m = re.search(r'width="(\d+)" height="(\d+)"', svg)
    return int(m.group(1)), int(m.group(2))


def render_png(svg_path, png_path, scale):
    w, h = svg_size(Path(svg_path).read_text(encoding="utf-8"))
    profile = os.path.join(tempfile.gettempdir(), "edge_fig_profile")
    cmd = [EDGE, "--headless=new", "--disable-gpu", "--no-first-run",
           "--hide-scrollbars", "--default-background-color=FFFFFFFF",
           "--force-device-scale-factor=%d" % scale,
           "--user-data-dir=" + profile,
           "--window-size=%d,%d" % (w, h),
           "--screenshot=" + png_path,
           Path(svg_path).resolve().as_uri()]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0 or not os.path.isfile(png_path):
        raise RuntimeError("Edge screenshot failed: %s" % proc.stderr[:400])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--no-title", action="store_true", help="omit the in-figure title (for Word captions)")
    args = ap.parse_args()
    tag = args.tag
    figdir = os.path.join(OUT, "figures")
    os.makedirs(figdir, exist_ok=True)

    def path(name):
        return os.path.join(OUT, "%s_%s.xlsx" % (name, tag))

    ror = pd.read_excel(path("inclisiran_ror"), sheet_name="all_PTs")
    soc = pd.read_excel(path("soc_signal"), sheet_name="soc_signal")
    tto_rec = pd.read_excel(path("tto_inclisiran"), sheet_name="records")
    tto_overall = pd.read_excel(path("tto_inclisiran"), sheet_name="overall").iloc[0]
    year_df = pd.read_excel(path("demographics"), sheet_name="by_year")
    _, soc_cn = load_chinese_maps()

    tto_vals = [float(v) for v in tto_rec["_tto"].dropna().tolist()]
    tto_median = float(tto_overall["median_days"])

    figures = {}
    t1 = "" if args.no_title else "Figure 1  Top 15 PT by report count: ROR and 95% CI (red = ROR signal)"
    figures["fig1_PT_ROR"] = forest_svg(
        [{"label": r["PT"], "est": r["ROR"], "lo": r["ROR_CI_low"],
          "hi": r["ROR_CI_high"], "signal": bool(r["signal_ROR"])}
         for _, r in ror.sort_values("a", ascending=False).head(15).iterrows()],
        t1)
    t2 = "" if args.no_title else "Figure 2  Top 15 SOC by report count: ROR and 95% CI (red = ROR signal)"
    figures["fig2_SOC_ROR"] = forest_svg(
        [{"label": soc_cn.get(str(r["SOC_name"]).strip().lower(), r["SOC_name"]),
          "est": r["ROR"], "lo": r["ROR_CI_low"], "hi": r["ROR_CI_high"],
          "signal": bool(r["signal_ROR"])}
         for _, r in soc.sort_values("a", ascending=False).head(15).iterrows()],
        t2)
    t3 = "" if args.no_title else ("Figure 3  Time-to-onset distribution (n=%d, median %.1f days)" % (len(tto_vals), tto_median))
    figures["fig3_TTO_distribution"] = hist_svg(
        tto_vals, t3)
    t4 = "" if args.no_title else "Figure 4  Inclisiran reports by year"
    figures["fig4_reports_by_year"] = bar_svg(
        [str(int(float(y))) for y in year_df["year"].tolist()],
        [int(v) for v in year_df["reports"].tolist()],
        t4)

    suffix = "_docx" if args.no_title else ""
    for name, svg in figures.items():
        svg_path = os.path.join(figdir, "%s%s.svg" % (name, suffix))
        png_path = os.path.join(figdir, "%s%s@%dx.png" % (name, suffix, args.scale))
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg)
        render_png(svg_path, png_path, args.scale)
        print("[fig] %-26s %5d B svg | %6.1f KB png"
              % (name, os.path.getsize(svg_path), os.path.getsize(png_path) / 1024))

    print("figures ->", figdir)


if __name__ == "__main__":
    main()
