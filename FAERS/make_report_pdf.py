# coding: utf-8
"""Build a Chinese PDF report from the multi-quarter FAERS outputs.

Pipeline: xlsx outputs -> HTML (inline CSS + SVG charts) -> Edge headless PDF.
No extra Python packages beyond pandas/openpyxl are required.

Usage:
    python make_report_pdf.py [--tag 2021Q1_2026Q3] [--out path.pdf]
"""
import argparse
import html
import math
import os
import subprocess
import tempfile
from datetime import datetime

import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output")
MEDDRA = r"F:\yql桌面文件\2023列净文章\词典\MedDRA-25.1中英文版本.xlsx"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def esc(x):
    return html.escape("" if x is None else str(x))


def year_label(v):
    try:
        return str(int(float(v)))
    except Exception:
        return str(v)


def num(x, nd=2):
    try:
        v = float(x)
        if math.isnan(v) or math.isinf(v):
            return "—"
        return ("%." + str(nd) + "f") % v
    except Exception:
        return "—"


def pval(x):
    try:
        v = float(x)
        if math.isnan(v):
            return "—"
        if v <= 0:
            return "<1e-300"
        if v < 0.001:
            return "%.2e" % v
        return "%.3f" % v
    except Exception:
        return "—"


def load_chinese_maps():
    pt_map, soc_map = {}, {}
    if not os.path.isfile(MEDDRA):
        return pt_map, soc_map
    try:
        import openpyxl
        wb = openpyxl.load_workbook(MEDDRA, read_only=True, data_only=True)
        ws = wb["MedDRA-25.1版本"] if "MedDRA-25.1版本" in wb.sheetnames else wb.worksheets[0]
        rows = ws.iter_rows(values_only=True)
        header = [str(c).strip() if c is not None else "" for c in next(rows)]
        idx = {n: i for i, n in enumerate(header)}
        pt_en_i = idx.get("PT English")
        pt_cn_i = idx.get("PT Chiese", idx.get("PT Chinese"))
        soc_en_i = idx.get("SOC English")
        soc_cn_i = idx.get("SOC Chinese")
        for r in rows:
            if pt_en_i is not None and pt_cn_i is not None:
                en, cn = r[pt_en_i], r[pt_cn_i]
                if en and cn:
                    pt_map.setdefault(str(en).strip().lower(), str(cn).strip())
            if soc_en_i is not None and soc_cn_i is not None:
                en, cn = r[soc_en_i], r[soc_cn_i]
                if en and cn:
                    soc_map.setdefault(str(en).strip().lower(), str(cn).strip())
        wb.close()
    except Exception as exc:
        print("MedDRA Chinese map skipped: %r" % (exc,))
    return pt_map, soc_map


def forest_svg(items, title, xmin=0.2, xmax=25.0, label_w=250, plot_w=360,
               row_h=22, font=8.6):
    n = len(items)
    top, bottom = (30 if title else 12), 36
    width = label_w + plot_w + 105
    height = top + bottom + n * row_h
    x0, x1 = label_w, label_w + plot_w

    def sx(v):
        v = max(xmin, min(xmax, float(v)))
        return x0 + (math.log10(v) - math.log10(xmin)) / (
            math.log10(xmax) - math.log10(xmin)) * plot_w

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d" font-family="Microsoft YaHei, Arial, sans-serif">'
             % (width, height, width, height)]
    if title:
        parts.append('<text x="0" y="15" font-size="10.5" fill="#444">%s</text>' % esc(title))
    for t in [0.25, 0.5, 1, 2, 5, 10, 20]:
        if not (xmin <= t <= xmax):
            continue
        x = sx(t)
        dash = ' stroke-dasharray="3,3"' if t == 1 else ''
        color = "#888" if t == 1 else "#e6e6e6"
        parts.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s"%s/>'
                     % (x, top - 6, x, top + n * row_h, color, dash))
        parts.append('<text x="%.1f" y="%d" font-size="7.6" text-anchor="middle" '
                     'fill="#777">%g</text>' % (x, top + n * row_h + 13, t))
    for i, it in enumerate(items):
        y = top + i * row_h + row_h / 2
        label = it["label"]
        if len(label) > 42:
            label = label[:41] + "…"
        parts.append('<text x="0" y="%.1f" font-size="%.1f" fill="#333">%s</text>'
                     % (y + 2.8, font, esc(label)))
        lo, hi, est = float(it["lo"]), float(it["hi"]), float(it["est"])
        lx, hx, px = sx(lo), sx(hi), sx(est)
        color = "#c0392b" if it.get("signal") else "#2c6f9e"
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                     'stroke-width="1.2"/>' % (lx, y, hx, y, color))
        parts.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (px, y, color))
        parts.append('<text x="%.1f" y="%.1f" font-size="7.6" fill="#555">%.2f (%.2f–%.2f)</text>'
                     % (x1 + 8, y + 2.8, est, lo, hi))
    parts.append("</svg>")
    return "".join(parts)


def nice_ticks(vmax, target=5):
    """0..vmax using a 1-2-5 step, so the axis has ~target ticks."""
    vmax = max(1.0, float(vmax))
    raw = vmax / max(1, target)
    exp = math.floor(math.log10(raw))
    f = raw / (10 ** exp)
    step = next(m for m in (1, 2, 5, 10) if f <= m) * (10 ** exp)
    ticks, v = [], 0.0
    while v <= vmax + 1e-9:
        ticks.append(v)
        v += step
    return ticks


def hist_svg(values, title, bin_width=30, width=640, height=240):
    vmax = max(values) if values else 0
    nbins = int(math.ceil(vmax / bin_width)) if vmax else 1
    nbins = max(1, min(nbins, 14))
    counts = [0] * nbins
    for v in values:
        i = min(nbins - 1, int(v // bin_width))
        counts[i] += 1
    left, right, top, bottom = 46, 16, (34 if title else 14), 46
    plot_w = width - left - right
    plot_h = height - top - bottom
    bw = plot_w / nbins
    ymax = max(counts) or 1
    scale = ymax * 1.12  # headroom so the tallest bar label stays inside the plot
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d" font-family="Microsoft YaHei, Arial, sans-serif">'
             % (width, height, width, height)]
    if title:
        parts.append('<text x="0" y="16" font-size="10.5" fill="#444">%s</text>' % esc(title))
    for v in nice_ticks(ymax):
        y = top + plot_h - v / scale * plot_h
        parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>'
                     % (left, y, width - right, y))
        parts.append('<text x="%d" y="%.1f" font-size="7.6" text-anchor="end" fill="#777">%d</text>'
                     % (left - 6, y + 2.6, round(v)))
    for i, c in enumerate(counts):
        x = left + i * bw + 2
        h = c / scale * plot_h
        y = top + plot_h - h
        parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#3f7fae" rx="1"/>'
                     % (x, y, bw - 4, h))
        if c:
            parts.append('<text x="%.1f" y="%.1f" font-size="7.8" text-anchor="middle" '
                         'fill="#333">%d</text>' % (x + (bw - 4) / 2, y - 3, c))
        parts.append('<text x="%.1f" y="%d" font-size="7.4" text-anchor="middle" fill="#777">%d</text>'
                     % (x + (bw - 4) / 2, top + plot_h + 13, i * bin_width))
    parts.append('<text x="%d" y="%d" font-size="7.6" text-anchor="end" fill="#777">天</text>'
                 % (width - right, top + plot_h + 28))
    parts.append("</svg>")
    return "".join(parts)


def bar_svg(labels, values, title, width=640, height=220):
    left, right, top, bottom = 44, 14, (34 if title else 14), 42
    plot_w, plot_h = width - left - right, height - top - bottom
    ymax = max(values) or 1
    bw = plot_w / max(1, len(values))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d" font-family="Microsoft YaHei, Arial, sans-serif">'
             % (width, height, width, height)]
    if title:
        parts.append('<text x="0" y="16" font-size="10.5" fill="#444">%s</text>' % esc(title))
    for v in nice_ticks(ymax):
        y = top + plot_h - v / ymax * plot_h
        parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>'
                     % (left, y, width - right, y))
        parts.append('<text x="%d" y="%.1f" font-size="7.4" text-anchor="end" fill="#777">%d</text>'
                     % (left - 5, y + 2.5, round(v)))
    for i, (lab, val) in enumerate(zip(labels, values)):
        x = left + i * bw + bw * 0.15
        h = val / ymax * plot_h
        y = top + plot_h - h
        parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#3f7fae" rx="1"/>'
                     % (x, y, bw * 0.7, h))
        parts.append('<text x="%.1f" y="%.1f" font-size="7.4" text-anchor="middle" fill="#333">%d</text>'
                     % (x + bw * 0.35, y - 3, val))
        parts.append('<text x="%.1f" y="%d" font-size="7.4" text-anchor="middle" fill="#777">%s</text>'
                     % (x + bw * 0.35, top + plot_h + 13, esc(lab)))
    parts.append("</svg>")
    return "".join(parts)


def main():
    global OUT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    ap.add_argument("--out", default=None)
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    OUT = args.outdir
    tag = args.tag
    period_cn = tag.replace("_", "–")

    def path(name):
        return os.path.join(OUT, "%s_%s.xlsx" % (name, tag))

    ror_sum = pd.read_excel(path("inclisiran_ror"), sheet_name="summary").iloc[0]
    ror = pd.read_excel(path("inclisiran_ror"), sheet_name="all_PTs")
    sig = pd.read_excel(path("inclisiran_ror"), sheet_name="signals")
    soc = pd.read_excel(path("soc_signal"), sheet_name="soc_signal")
    ctx = pd.read_excel(path("case_context"), sheet_name="pt_context")
    indi_top = pd.read_excel(path("case_context"), sheet_name="top_indications")
    tto_rec = pd.read_excel(path("tto_inclisiran"), sheet_name="records")
    tto_overall = pd.read_excel(path("tto_inclisiran"), sheet_name="overall").iloc[0]
    tto_pt = pd.read_excel(path("tto_inclisiran"), sheet_name="by_PT")
    demo_sum = pd.read_excel(path("demographics"), sheet_name="summary")
    demo = {r["item"]: r["value"] for _, r in demo_sum.iterrows()}
    sex_df = pd.read_excel(path("demographics"), sheet_name="sex")
    age_df = pd.read_excel(path("demographics"), sheet_name="age_groups")
    country_df = pd.read_excel(path("demographics"), sheet_name="country")
    serious_df = pd.read_excel(path("demographics"), sheet_name="serious")
    type_df = pd.read_excel(path("demographics"), sheet_name="serious_by_type")
    year_df = pd.read_excel(path("demographics"), sheet_name="by_year")

    pt_cn, soc_cn = load_chinese_maps()

    n_drug = int(ror_sum["n_drug"])
    n_other = int(ror_sum["n_other"])
    n_total_rep = int(ror_sum["n_total"])
    n_pt = int(ror_sum["n_pt"])
    n_ror_sig = int(ror_sum["n_ror_sig"])
    n_prr_sig = int(ror_sum["n_prr_sig"])
    n_strong = int(ror_sum["n_strong_sig"])
    n_soc = len(soc)
    n_soc_ror = int(soc["signal_ROR"].sum())
    n_soc_prr = int(soc["signal_PRR"].sum())
    n_serious = int(demo["serious_reports"])
    serious_pct = float(demo["serious_percent"])
    age_median = float(demo["age_median"])
    age_q1, age_q3 = float(demo["age_q1"]), float(demo["age_q3"])
    age_min, age_max = float(demo["age_min"]), float(demo["age_max"])
    age_known = int(demo["age_known"])

    tto_vals = [float(v) for v in tto_rec["_tto"].dropna().tolist()]
    n_tto = int(tto_overall["with_exact_TTO"])
    n_rec = int(tto_overall["inclisiran_drug_records"])
    tto_median = float(tto_overall["median_days"])
    tto_q1, tto_q3 = float(tto_overall["q1_days"]), float(tto_overall["q3_days"])
    tto_min, tto_max = float(tto_overall["min_days"]), float(tto_overall["max_days"])
    n_dur = int(tto_overall["with_duration"])
    dur_median = float(tto_overall["median_duration_days"])

    def pt_name(en):
        cn = pt_cn.get(str(en).strip().lower(), "")
        return ("%s<br><span class='cn'>%s</span>" % (esc(en), esc(cn))) if cn else esc(en)

    def soc_name(en):
        cn = soc_cn.get(str(en).strip().lower(), "")
        return ("%s<br><span class='cn'>%s</span>" % (esc(en), esc(cn))) if cn else esc(en)

    # ---------- derived narrative ----------
    soc_by_a = soc.sort_values("a", ascending=False)
    top_soc = soc_by_a.iloc[0]
    sig_soc = soc[soc["signal_ROR"]].sort_values("ROR", ascending=False)
    strongest_soc = sig_soc.iloc[0] if len(sig_soc) else top_soc
    top_pt = ror.sort_values("a", ascending=False).iloc[0]
    sig_big = sig[sig["a"] >= 10].sort_values("ROR", ascending=False)
    top_sig_pts = sig_big.head(5)
    below = soc[soc["signal_ROR"] & (soc["ROR"] < 1)].sort_values("ROR")
    sex_top = sex_df.iloc[0]
    country_top = country_df.iloc[0]

    # ---------- tables ----------
    top20 = ror.sort_values("a", ascending=False).head(20)
    pt_rows = []
    for _, r in top20.iterrows():
        pt_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td>%.2f (%.2f–%.2f)</td>"
            "<td class='n'>%.2f</td><td class='n'>%s</td><td class='c'>%s</td></tr>"
            % (pt_name(r["PT"]), r["a"], r["ROR"], r["ROR_CI_low"], r["ROR_CI_high"],
               r["PRR"], pval(r["q_value_BH"]),
               "✔" if r["signal_ROR"] else ""))
    pt_table = ("<table><thead><tr><th>PT（中文）</th><th>a</th><th>ROR (95%%CI)</th>"
                "<th>PRR</th><th>q(FDR)</th><th>ROR 信号</th></tr></thead><tbody>%s</tbody></table>"
                % "".join(pt_rows))

    soc_rows = []
    for _, r in soc_by_a.iterrows():
        mark = "✔✔" if r["signal_PRR"] else ("✔" if r["signal_ROR"] else "")
        soc_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td>%.2f (%.2f–%.2f)</td>"
            "<td class='n'>%.2f</td><td class='n'>%s</td><td class='c'>%s</td></tr>"
            % (soc_name(r["SOC_name"]), r["a"], r["ROR"], r["ROR_CI_low"], r["ROR_CI_high"],
               r["PRR"], pval(r["q_value_BH"]), mark))
    soc_table = ("<table><thead><tr><th>SOC（中文）</th><th>a</th><th>ROR (95%%CI)</th>"
                 "<th>PRR</th><th>q(FDR)</th><th>信号</th></tr></thead><tbody>%s</tbody></table>"
                 % "".join(soc_rows))

    tto_rows = []
    for _, r in tto_pt.head(15).iterrows():
        med = r["median_days"]
        iqr = "—" if pd.isna(med) else "%.1f–%.1f" % (r["q1_days"], r["q3_days"])
        tto_rows.append("<tr><td class='pt'>%s</td><td class='n'>%d</td><td class='n'>%s</td>"
                        "<td class='n'>%s</td></tr>"
                        % (pt_name(r["PT"]), int(r["with_exact_TTO"]),
                           "—" if pd.isna(med) else "%.1f" % med, iqr))
    tto_table = ("<table><thead><tr><th>PT（中文）</th><th>可算 TTO 条数</th>"
                 "<th>中位天数</th><th>IQR</th></tr></thead><tbody>%s</tbody></table>"
                 % "".join(tto_rows))

    ctx_rows = []
    for _, r in ctx.iterrows():
        ctx_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td class='n'>%.2f</td>"
            "<td class='n'>%d</td><td class='n'>%d</td><td class='n'>%d</td><td class='n'>%d</td>"
            "<td class='n'>%d</td><td class='n'>%d</td><td>%s</td><td class='n'>%.1f</td></tr>"
            % (pt_name(r["PT"]), r["cases"], r["PRR"], r["death_DE"], r["life_threat_LT"],
               r["hospital_HO"], r["serious_any"], r["HCP_reports"], r["consumer_reports"],
               esc(r["top_indication"]), r["signal_score"]))
    ctx_table = ("<table class='tight'><thead><tr><th>PT（中文）</th><th>n</th><th>PRR</th>"
                 "<th>死亡</th><th>危及生命</th><th>住院</th><th>严重任一</th><th>医务</th>"
                 "<th>消费者</th><th>主要适应症</th><th>Score</th></tr></thead>"
                 "<tbody>%s</tbody></table>" % "".join(ctx_rows))

    sig_rows = []
    for _, r in sig.sort_values(["a", "ROR"], ascending=[False, False]).iterrows():
        sig_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td class='n'>%d</td>"
            "<td class='n'>%d</td><td class='n'>%d</td><td>%.2f (%.2f–%.2f)</td>"
            "<td class='n'>%.2f</td><td class='n'>%s</td><td class='c'>%s</td></tr>"
            % (pt_name(r["PT"]), r["a"], r["b"], r["c"], r["d"], r["ROR"],
               r["ROR_CI_low"], r["ROR_CI_high"], r["PRR"], pval(r["q_value_BH"]),
               "✔" if r["signal_PRR"] else ""))
    sig_table = ("<table class='tight'><thead><tr><th>PT（中文）</th><th>a</th><th>b</th><th>c</th>"
                 "<th>d</th><th>ROR (95%%CI)</th><th>PRR</th><th>q(FDR)</th><th>PRR 信号</th>"
                 "</tr></thead><tbody>%s</tbody></table>" % "".join(sig_rows))

    strong = pd.read_excel(path("inclisiran_ror"), sheet_name="strong_signals")
    strong = strong.sort_values("a", ascending=False).head(100)
    strong_rows = []
    for _, r in strong.iterrows():
        strong_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td class='n'>%d</td>"
            "<td class='n'>%d</td><td class='n'>%d</td><td>%.2f (%.2f–%.2f)</td>"
            "<td class='n'>%.2f</td><td class='n'>%s</td></tr>"
            % (pt_name(r["PT"]), r["a"], r["b"], r["c"], r["d"], r["ROR"],
               r["ROR_CI_low"], r["ROR_CI_high"], r["PRR"], pval(r["q_value_BH"])))
    strong_table = ("<table class='tight'><thead><tr><th>PT（中文）</th><th>a</th><th>b</th>"
                    "<th>c</th><th>d</th><th>ROR (95%%CI)</th><th>PRR</th><th>q(FDR)</th>"
                    "</tr></thead><tbody>%s</tbody></table>" % "".join(strong_rows))

    sex_rows = "".join("<tr><td>%s</td><td class='n'>%d</td><td class='n'>%.1f%%</td></tr>"
                       % (r["sex"], r["reports"], r["percent"]) for _, r in sex_df.iterrows())
    age_rows = "".join("<tr><td>%s</td><td class='n'>%d</td><td class='n'>%.1f%%</td></tr>"
                       % (r["age_group"], r["reports"], r["percent"]) for _, r in age_df.iterrows())
    country_rows = "".join("<tr><td>%s</td><td class='n'>%d</td><td class='n'>%.1f%%</td></tr>"
                           % (r["country"], r["reports"], r["percent"])
                           for _, r in country_df.head(12).iterrows())
    type_rows = "".join("<tr><td>%s (%s)</td><td class='n'>%d</td><td class='n'>%.1f%%</td></tr>"
                        % (r["outcome"], r["outcome_code"], r["reports"], r["percent"])
                        for _, r in type_df.iterrows())
    year_rows = "".join(
        "<tr><td>%s</td><td class='n'>%d</td><td class='n'>%d</td><td class='n'>%.1f%%</td></tr>"
        % (year_label(r["year"]), r["reports"], r["serious"], r["serious_percent"])
        for _, r in year_df.iterrows())

    # ---------- charts ----------
    forest_pt = forest_svg(
        [{"label": r["PT"], "est": r["ROR"], "lo": r["ROR_CI_low"], "hi": r["ROR_CI_high"],
          "signal": bool(r["signal_ROR"])}
         for _, r in ror.sort_values("a", ascending=False).head(15).iterrows()],
        "图 1  Top 15 PT 的 ROR 及 95%CI（红点=ROR 信号；虚线=1）")
    forest_soc = forest_svg(
        [{"label": soc_cn.get(str(r["SOC_name"]).strip().lower(), r["SOC_name"]),
          "est": r["ROR"], "lo": r["ROR_CI_low"], "hi": r["ROR_CI_high"],
          "signal": bool(r["signal_ROR"])}
         for _, r in soc_by_a.head(15).iterrows()],
        "图 2  Top 15 SOC 的 ROR 及 95%CI（红点=ROR 信号；虚线=1）")
    hist = hist_svg(tto_vals, "图 3  可计算 TTO 的分布（n=%d，中位 %.1f 天）" % (len(tto_vals), tto_median))
    years = [year_label(y) for y in year_df["year"].tolist()]
    year_counts = [int(v) for v in year_df["reports"].tolist()]
    year_chart = bar_svg(years, year_counts, "图 4  英克司兰报告数的年份分布")

    # ---------- page ----------
    css = """
    @page { size: A4; margin: 15mm 13mm 16mm 13mm; }
    * { box-sizing: border-box; }
    body { margin:0; font-family:"Microsoft YaHei","SimSun",sans-serif; font-size:10pt;
           color:#222; line-height:1.55; -webkit-print-color-adjust:exact; print-color-adjust:exact; }
    .cover { height: 262mm; text-align:center; padding-top: 46mm; page-break-after: always; }
    .cover .kicker { color:#2c6f9e; font-size:11pt; letter-spacing:2px; }
    .cover h1 { font-size:25pt; margin:10px 0 6px; color:#16324a; }
    .cover h2 { font-size:13pt; font-weight:normal; color:#555; border:0; margin:0 0 28px; padding:0; }
    .cover .meta { margin: 0 auto; width: 128mm; text-align:left; font-size:9.5pt; color:#444; }
    .cover .meta div { border-bottom:1px dotted #ccc; padding:5px 0; }
    .cover .meta b { display:inline-block; width:32mm; color:#16324a; }
    .cover .warn { margin: 22mm auto 0; width: 132mm; font-size:8.6pt; color:#777; text-align:left; }
    h2 { font-size:14pt; color:#16324a; border-left:4px solid #2c6f9e; padding-left:8px;
         margin:20px 0 8px; page-break-after: avoid; }
    h3 { font-size:11pt; color:#2c6f9e; margin:13px 0 5px; page-break-after: avoid; }
    p { margin:5px 0; text-align:justify; }
    ul,ol { margin:5px 0 5px 18px; padding:0; }
    li { margin:2px 0; }
    table { width:100%; border-collapse:collapse; font-size:8.2pt; margin:6px 0 4px; }
    thead { display: table-header-group; }
    th { background:#eaf1f7; color:#16324a; font-weight:600; padding:4px 5px;
         border-bottom:1px solid #b9cddd; text-align:left; }
    td { padding:3.2px 5px; border-bottom:1px solid #ececec; vertical-align:top; }
    tbody tr:nth-child(even) td { background:#fafbfc; }
    tr { page-break-inside: avoid; }
    td.n, th.n { text-align:right; }
    td.c, th.c { text-align:center; }
    td.pt { line-height:1.25; }
    .cn { color:#666; font-size:7.4pt; }
    .tight { font-size:7.6pt; }
    .cards { display:flex; gap:8px; margin:8px 0 4px; }
    .card { flex:1; border:1px solid #d7e3ee; border-radius:4px; padding:8px 9px; background:#f7fafd; }
    .card .v { font-size:16pt; color:#2c6f9e; font-weight:600; line-height:1.2; }
    .card .l { font-size:8pt; color:#666; margin-top:2px; }
    .note { background:#fff8e6; border-left:3px solid #e0a800; padding:7px 9px; font-size:8.6pt; margin:8px 0; }
    .key { background:#eef6f1; border-left:3px solid #2e8b57; padding:7px 9px; font-size:8.8pt; margin:8px 0; }
    .fig { margin:8px 0 10px; page-break-inside: avoid; }
    .fig svg { width:100%; height:auto; }
    .small { font-size:8.4pt; color:#666; }
    .pagebreak { page-break-before: always; }
    .appendix h2 { border-left-color:#7a8b99; }
    .two { display:flex; gap:14px; }
    .two > div { flex:1; }
    """

    today = datetime.now().strftime("%Y-%m-%d")
    body = []
    body.append("""
<div class="cover">
  <div class="kicker">药物警戒 · 报告比例失衡分析</div>
  <h1>英克司兰 FAERS 信号挖掘报告</h1>
  <h2>Inclisiran / Leqvio · FAERS %(period)s</h2>
  <div class="meta">
    <div><b>数据范围</b>FAERS ASCII %(period)s，23 个季度，7 张表</div>
    <div><b>去重口径</b>按 caseid 保留最新 caseversion</div>
    <div><b>报告规模</b>英克司兰 %(ndrug)s 份 / 对照 %(nother)s 份</div>
    <div><b>分析层级</b>人口学 / PT / SOC / TTO / 病例上下文</div>
    <div><b>生成日期</b>%(today)s</div>
  </div>
  <div class="warn">本报告为探索性药物警戒分析。ROR/PRR 反映“报告数是否高于背景”，
  不等于真实发生率，也不能证明因果关系。多季度合并已按 caseid 去重，但仍存在漏报、
  重复报告、适应症混杂与 Weber 效应，结论应按“假设生成”解读。</div>
</div>
""" % {"period": esc(period_cn), "ndrug": n_drug, "nother": n_other, "today": today})

    body.append("""
<h2>摘要</h2>
<div class="cards">
  <div class="card"><div class="v">%d</div><div class="l">英克司兰报告数</div></div>
  <div class="card"><div class="v">%d</div><div class="l">PT 级 ROR 信号</div></div>
  <div class="card"><div class="v">%d</div><div class="l">SOC 级 ROR 信号</div></div>
  <div class="card"><div class="v">%d/%d</div><div class="l">可计算 TTO 记录</div></div>
</div>
<div class="key">
<b>核心结论：</b>
<ol>
<li><b>%s</b> 报告数最多（a=%d，ROR %.2f，95%%CI %.2f–%.2f，q=%s）。</li>
<li>效应量最强的 SOC 是 <b>%s</b>（ROR %.2f，95%%CI %.2f–%.2f，q=%s）。</li>
<li>报告数最多的 PT 是 <b>%s</b>（a=%d，ROR %.2f）；共 <b>%d</b> 个强信号（a≥10 且 ROR≥2），
以关节痛、肌痛、注射部位反应及血脂指标类 PT 为主。</li>
<li>TTO 可计算 %d/%d 条，中位 <b>%.1f 天</b>（IQR %.1f–%.1f），提示部分事件在首剂后数月出现。</li>
<li>严重报告 %d 份（%.1f%%），死亡 %d 份（%.1f%%）；需结合病史与合并用药做个案审阅。</li>
</ol>
</div>
""" % (n_drug, n_ror_sig, n_soc_ror, n_tto, n_rec,
       esc(top_soc["SOC_name"]), top_soc["a"], top_soc["ROR"], top_soc["ROR_CI_low"],
       top_soc["ROR_CI_high"], pval(top_soc["q_value_BH"]),
       esc(strongest_soc["SOC_name"]), strongest_soc["ROR"], strongest_soc["ROR_CI_low"],
       strongest_soc["ROR_CI_high"], pval(strongest_soc["q_value_BH"]),
       esc(top_pt["PT"]), top_pt["a"], top_pt["ROR"], n_strong,
       n_tto, n_rec, tto_median, tto_q1, tto_q3,
       n_serious, serious_pct,
       int(type_df.loc[type_df["outcome_code"] == "DE", "reports"].sum()),
       float(type_df.loc[type_df["outcome_code"] == "DE", "percent"].sum())))

    body.append("""
<h2>一、数据与方法</h2>
<h3>1.1 数据源与合并</h3>
<ul>
<li>FAERS ASCII %(period)s 共 23 个季度，使用 DEMO / DRUG / REAC / OUTC / THER / RPSR / INDI 七张表。</li>
<li><b>按 caseid 去重</b>：同一病例在后续季度以随访版本重复上报，保留 <code>caseversion</code> 最大者，
同版本再按 <code>fda_dt</code> 取最新，避免同一病例被重复计数。</li>
<li>药物识别：<code>drugname</code> 含 <code>inclisiran</code> 或 <code>leqvio</code>；同一报告同一 PT 只计一次。</li>
<li>对照为同期未提及英克司兰的其他药物报告（%(nother)s 份）。</li>
</ul>
<div class="note">
<b>与早期版本的关键差异：</b>此前使用的合并宽表来自 FAERS-data-toolkit 的
<code>faersPreprocess.py</code>，该脚本为机器学习建模会删除年龄或体重缺失的报告，
使 DEMO 从全量仅保留约 15%%，英克司兰报告从 %(ndrug)s 份缩到 143 份，造成明显选择偏倚。
本版直接读取原始 DEMO 全量数据，不再做该过滤。
</div>
<h3>1.2 报告比例失衡（PT 级）</h3>
<p>对每个 PT 构建四格表：a=用药且发生该 PT 的报告数；b=用药且未发生；c=未用药且发生；
d=未用药且未发生。ROR=(a×d)/(b×c)，95%%CI 采用 Altman 公式
exp(log ROR ± 1.96×√(1/a+1/b+1/c+1/d))；PRR=[a/(a+b)]/[c/(c+d)]，χ² 采用 Yates 校正；
任一格为 0 时四格均加 0.5。</p>
<p><b>信号判据：</b>ROR 为 a≥3 且 95%%CI 下限 &gt;1；PRR 为 a≥3、PRR≥2、χ²≥4。
同时给出 BH-FDR 校正后的 q 值。</p>
<h3>1.3 SOC 级分析</h3>
<p>使用 MedDRA 25.1，按 <code>primary_soc_fg='Y'</code> 为每个 PT 取一个主要 SOC；
原始 PT 优先按标准 PT 英文名匹配，未命中再用 LLT 英文名兜底。SOC 级四格表同样按报告去重。</p>
<h3>1.4 TTO 与疗程</h3>
<p>开始日期来自 THER 的 <code>START_DT</code>，通过 <code>primaryid + dsg_drug_seq</code> 关联 DRUG；
事件日期来自 DEMO 的 <code>EVENT_DT</code>。TTO = 事件日期 − 最早开始日期 + 1（首剂为第 1 天），
仅使用精确到日且合理的日期，并剔除早于 2020 年（英克司兰获批前）的日期。
疗程由 <code>DUR × DUR_COD</code> 换算为天。</p>
<h3>1.5 病例上下文</h3>
<p>OUTC 提供严重结局，RPSR 提供报告人类型（HP=医务，CSM=消费者），INDI 提供适应症。
Signal Score = PRR × 严重度权重 × log10(n+1)，仅用于排序，不是统计检验。</p>
""" % {"period": esc(period_cn), "nother": n_other, "ndrug": n_drug})

    body.append("""
<h2>二、报告概况与人口学</h2>
<div class="cards">
  <div class="card"><div class="v">%d</div><div class="l">英克司兰报告</div></div>
  <div class="card"><div class="v">%d (%.1f%%)</div><div class="l">严重报告</div></div>
  <div class="card"><div class="v">%.0f 岁</div><div class="l">年龄中位（可算 %d 份）</div></div>
  <div class="card"><div class="v">%d</div><div class="l">PT（a≥2）</div></div>
</div>
<div class="two">
<div>
<h3>性别</h3>
<table><thead><tr><th>性别</th><th class="n">报告数</th><th class="n">占比</th></tr></thead>
<tbody>%s</tbody></table>
<h3>年龄组</h3>
<table><thead><tr><th>年龄组</th><th class="n">报告数</th><th class="n">占比</th></tr></thead>
<tbody>%s</tbody></table>
</div>
<div>
<h3>报告国家/地区（Top 12）</h3>
<table><thead><tr><th>国家/地区</th><th class="n">报告数</th><th class="n">占比</th></tr></thead>
<tbody>%s</tbody></table>
</div>
</div>
<h3>严重结局</h3>
<table><thead><tr><th>结局类型</th><th class="n">报告数</th><th class="n">占全部报告</th></tr></thead>
<tbody>%s</tbody></table>
<h3>按报告年份</h3>
<table><thead><tr><th>年份</th><th class="n">报告数</th><th class="n">严重报告</th>
<th class="n">严重占比</th></tr></thead><tbody>%s</tbody></table>
<p class="small">年龄可计算 %d/%d 份（%.1f%%），中位 %.1f 岁（IQR %.1f–%.1f，范围 %.0f–%.0f）；
女性占 %.1f%%。严重报告占比由 2022–2023 年的约 14%% 升至 2025–2026 年的 43%%–68%%，
更可能反映上报来源与“其他严重事件(OT)”口径变化，不能直接解读为风险上升。</p>
<div class="fig">%s</div>
""" % (n_drug, n_serious, serious_pct, age_median, age_known, n_pt,
       sex_rows, age_rows, country_rows, type_rows, year_rows,
       age_known, n_drug, 100.0 * age_known / n_drug, age_median, age_q1, age_q3,
       age_min, age_max, float(sex_top["percent"]), year_chart))

    body.append("""
<h2>三、PT 级信号</h2>
<p>下表按报告数 a 排序列出 Top 20；完整 %d 个 PT 见 <code>inclisiran_ror_%s.xlsx</code>，
%d 个 ROR 信号 PT 见附录 A。</p>
%s
<div class="fig">%s</div>
<p class="small">解读：报告数最多的是 %s（a=%d）与 %s（a=%d），以关节痛、肌痛和注射部位反应为主；
效应量最高的是低密度脂蛋白升高、载脂蛋白 B 降低等实验室指标类 PT，更可能与疗效监测或适应症记录相关，
不宜按一般不良反应解读。症状性信号仍需结合适应症与合并用药判断是否为类效应。</p>
<p class="small">此外，心肌梗死（a=157，ROR 4.94）、急性心肌梗死（a=59，ROR 8.11）、
冠状动脉疾病（a=41，ROR 8.89）、急性冠脉综合征等心血管 PT 也进入强信号，但英克司兰的
适用人群本身即为动脉粥样硬化性心血管病或高胆固醇人群，这类信号更可能是<b>适应症混杂</b>，
不能据此推断药物增加心血管风险；如需回答该问题，应采用活性对照与事件时间分析。</p>
""" % (n_pt, tag, n_ror_sig, pt_table, forest_pt,
       esc(top_pt["PT"]), top_pt["a"],
       esc(ror.sort_values("a", ascending=False).iloc[1]["PT"]),
       ror.sort_values("a", ascending=False).iloc[1]["a"]))

    body.append("""
<h2>四、SOC 级信号</h2>
<p>下表列出全部 %d 个主要 SOC，按报告数 a 排序；q 为 BH-FDR 校正后的 p 值。</p>
%s
<div class="fig">%s</div>
<div class="key">
<b>要点：</b>报告数最多的 SOC 为 <b>%s</b>（a=%d，ROR %.2f，q=%s）；
效应量最强的是 <b>%s</b>（ROR %.2f，95%%CI %.2f–%.2f，q=%s）。
%s
</div>
""" % (n_soc, soc_table, forest_soc,
       esc(top_soc["SOC_name"]), top_soc["a"], top_soc["ROR"], pval(top_soc["q_value_BH"]),
       esc(strongest_soc["SOC_name"]), strongest_soc["ROR"], strongest_soc["ROR_CI_low"],
       strongest_soc["ROR_CI_high"], pval(strongest_soc["q_value_BH"]),
       ("低于背景的 SOC 包括 %s，更可能反映报告结构差异而非保护效应。" %
        "、".join(esc(x) for x in below["SOC_name"].head(3).tolist())) if len(below) else ""))

    body.append("""
<h2>五、TTO 与疗程</h2>
<div class="cards">
  <div class="card"><div class="v">%d/%d</div><div class="l">可计算 TTO 的记录</div></div>
  <div class="card"><div class="v">%.1f 天</div><div class="l">TTO 中位（IQR %.1f–%.1f）</div></div>
  <div class="card"><div class="v">%d</div><div class="l">有疗程记录</div></div>
  <div class="card"><div class="v">%.1f 天</div><div class="l">疗程中位</div></div>
</div>
<p>TTO 范围 %.0f–%.0f 天；%d 条药物记录中仅 %d 条可算出精确 TTO（%.1f%%），
其余因开始日期缺失/不完整、事件日期不精确或事件早于首剂而被剔除。任何“中位潜伏期”结论
都必须同时报告这一缺失比例。</p>
<div class="fig">%s</div>
<h3>按 PT 的 TTO（Top 15）</h3>
%s
<p class="small">TTO 为报告日期差，不等于真实生物学潜伏期；自发报告的回溯偏倚、
日期缺填和用药史不完整都会影响结果。</p>
""" % (n_tto, n_rec, tto_median, tto_q1, tto_q3, n_dur, dur_median,
       tto_min, tto_max, n_rec, n_tto, 100.0 * n_tto / n_rec, hist, tto_table))

    body.append("""
<h2>六、病例上下文</h2>
<p>下表按 Signal Score 列出报告数 Top 15 PT 的严重结局、报告人类型与主要适应症。
同一病例可含多个 PT，各列计数不能相加为唯一病例数；RPSR 覆盖率有限，报告人类型仅作参考。</p>
%s
<h3>主要适应症（Top 10）</h3>
<table><thead><tr><th>适应症</th><th class="n">报告数</th></tr></thead><tbody>
%s
</tbody></table>
<div class="note">Signal Score 仅用于优先级排序，受严重度权重与 PRR 共同影响，
需回到原始病例逐条审阅，尤其是死亡与危及生命报告。</div>
""" % (ctx_table,
       "".join("<tr><td>%s</td><td class='n'>%d</td></tr>" % (esc(r["indi"]), r["n"])
               for _, r in indi_top.head(10).iterrows())))

    body.append("""
<h2>七、结论与局限</h2>
<h3>7.1 结论</h3>
<ol>
<li>多季度合并去重后，英克司兰报告共 <b>%d</b> 份，信号集中在 <b>肌肉骨骼与结缔组织</b>
及<b>全身性/给药部位反应</b>，与注射类 siRNA 的已知反应谱方向一致。</li>
<li>PT 级 ROR 信号 <b>%d</b> 个、SOC 级 <b>%d</b> 个；关节痛、肢端痛、肌痛、注射部位疼痛
构成主要驱动 PT，效应量大且 FDR 后仍显著。</li>
<li>报告数随上市时间与地区扩散增长，美国占 %.1f%%；年龄中位 %.0f 岁，女性占 %.1f%%。</li>
<li>TTO 中位 %.1f 天，但仅 %d/%d 条可精确计算，不能据此估计真实潜伏期。</li>
<li>严重报告 %.1f%%，死亡 %d 份；未观察到某一 PT 的死亡/危及生命结局系统性集中，
但个别病例仍需结合病史、合并用药与时间关系判断。</li>
</ol>
<h3>7.2 局限</h3>
<ul>
<li>自发上报存在漏报、重复报告、刺激效应（Weber effect）与适应症混杂。</li>
<li>ROR/PRR 是报告比例失衡指标，不是发生率、相对危险度或因果效应。</li>
<li>对照为“其他所有药物”，未做活性对照（PCSK9 单抗、他汀、依折麦布）比较。</li>
<li>未做 HCP-only 敏感性分析、序列对称性分析（Omega）与剂量-反应分析。</li>
<li>TTO 缺失比例高，报告日期与实际发病日期可能不一致。</li>
</ul>
<h3>7.3 下一步建议</h3>
<ol>
<li>以 PCSK9 单抗或他汀为活性对照，做 PT/SOC 级间接比较。</li>
<li>仅保留 HCP 报告做敏感性分析，评估消费者报告对信号的贡献。</li>
<li>对 Signal Score 前 10 的 PT 逐例审阅，提取用药至事件时间、合并用药、既往史与转归。</li>
<li>补充按季度/年份的趋势分析与剂量-反应分析。</li>
</ol>
""" % (n_drug, n_ror_sig, n_soc_ror, float(country_top["percent"]), age_median,
       float(sex_top["percent"]), tto_median, n_tto, n_rec, serious_pct,
       int(type_df.loc[type_df["outcome_code"] == "DE", "reports"].sum())))

    body.append("""
<div class="appendix pagebreak">
<h2>附录 A　强信号 PT（a≥10 且 ROR≥2，Top 100）</h2>
<p>按报告数 a 降序，q 为 BH-FDR。全部 %d 个 ROR 信号 PT 见
<code>inclisiran_ror_%s.xlsx</code> 的 <code>signals</code> 与 <code>strong_signals</code> 工作表。</p>
%s
</div>
""" % (len(sig), tag, strong_table))

    body.append("""
<div class="appendix">
<h2>附录 B　数据与复现</h2>
<ul>
<li>数据构建：<code>download_multi.py</code>（23 季度下载解压）→ <code>build_db.py</code>
（DuckDB 合并、caseid 去重）→ <code>analysis_all.py</code>（全部统计）。</li>
<li>报告生成：<code>make_report_pdf.py</code>；表格数字直接读取 xlsx，未手工誊抄。</li>
<li>结果文件：<code>demographics_%s.xlsx</code>、<code>inclisiran_ror_%s.xlsx</code>、
<code>soc_signal_%s.xlsx</code>、<code>tto_inclisiran_%s.xlsx</code>、
<code>case_context_%s.xlsx</code>。</li>
<li>MedDRA 词典：25.1 中英文版，按 <code>primary_soc_fg='Y'</code> 取主要 SOC。</li>
</ul>
<p class="small">生成时间：%s　|　数据范围：FAERS %s（23 个季度）　|　
英克司兰 %d 份，对照 %d 份，合计 %d 份去重报告</p>
</div>
""" % (tag, tag, tag, tag, tag, datetime.now().strftime("%Y-%m-%d %H:%M"),
       esc(period_cn), n_drug, n_other, n_total_rep))

    doc = ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<title>英克司兰 FAERS 信号挖掘报告（%s）</title><style>%s</style></head>"
           "<body>%s</body></html>" % (esc(period_cn), css, "".join(body)))

    report_html = os.path.join(OUT, "英克司兰FAERS分析报告_%s.html" % tag)
    report_pdf = args.out or os.path.join(OUT, "英克司兰FAERS分析报告_%s.pdf" % tag)
    with open(report_html, "w", encoding="utf-8") as f:
        f.write(doc)
    print("HTML:", report_html, os.path.getsize(report_html))

    profile = os.path.join(tempfile.gettempdir(), "edge_pdf_profile")
    cmd = [EDGE, "--headless=new", "--disable-gpu", "--no-first-run",
           "--user-data-dir=" + profile, "--no-pdf-header-footer",
           "--run-all-compositor-stages-before-draw", "--virtual-time-budget=10000",
           "--print-to-pdf=" + report_pdf, pathlib_uri(report_html)]
    print("Running Edge ...")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    print("Edge exit:", proc.returncode)
    if proc.stderr.strip():
        print(proc.stderr.strip()[:600])
    if not os.path.isfile(report_pdf):
        raise SystemExit("PDF not created")
    print("PDF:", report_pdf, os.path.getsize(report_pdf), "bytes")


def pathlib_uri(path):
    from pathlib import Path
    return Path(path).resolve().as_uri()


if __name__ == "__main__":
    main()
