# coding: utf-8
"""Build a readable Chinese PDF report from the FAERS 2026Q3 outputs.

Pipeline: xlsx outputs -> HTML (inline CSS + SVG charts) -> Edge headless PDF.
No extra Python packages beyond pandas/openpyxl are required.
"""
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

REPORT_HTML = os.path.join(OUT, "英克司兰FAERS分析报告_2026Q3.html")
REPORT_PDF = os.path.join(OUT, "英克司兰FAERS分析报告_2026Q3.pdf")


def esc(x):
    return html.escape("" if x is None else str(x))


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
        if v < 0.001:
            return "%.2e" % v
        return "%.3f" % v
    except Exception:
        return "—"


def load_chinese_maps():
    """MedDRA English -> Chinese for PT and SOC, best effort."""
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
    except Exception as exc:  # dictionary is optional
        print("MedDRA Chinese map skipped: %r" % (exc,))
    return pt_map, soc_map


def forest_svg(items, title, xmin=0.2, xmax=25.0, label_w=245, plot_w=360,
               row_h=22, font=8.6):
    """items: dicts with label, est, lo, hi, signal."""
    n = len(items)
    top, bottom = 30, 36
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
        if len(label) > 30:
            label = label[:29] + "…"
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


def hist_svg(values, title, bin_width=30, width=640, height=240):
    vmax = max(values) if values else 0
    nbins = int(math.ceil(vmax / bin_width)) if vmax else 1
    nbins = max(1, min(nbins, 14))
    counts = [0] * nbins
    for v in values:
        i = min(nbins - 1, int(v // bin_width))
        counts[i] += 1
    left, right, top, bottom = 46, 16, 34, 46
    plot_w = width - left - right
    plot_h = height - top - bottom
    bw = plot_w / nbins
    ymax = max(counts) or 1
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'viewBox="0 0 %d %d" font-family="Microsoft YaHei, Arial, sans-serif">'
             % (width, height, width, height)]
    parts.append('<text x="0" y="16" font-size="10.5" fill="#444">%s</text>' % esc(title))
    for i in range(ymax + 1):
        y = top + plot_h - i / ymax * plot_h
        parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee"/>'
                     % (left, y, width - right, y))
        parts.append('<text x="%d" y="%.1f" font-size="7.6" text-anchor="end" fill="#777">%d</text>'
                     % (left - 6, y + 2.6, i))
    for i, c in enumerate(counts):
        x = left + i * bw + 2
        h = c / ymax * plot_h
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


def main():
    ror = pd.read_excel(os.path.join(OUT, "inclisiran_ror_2026Q3.xlsx"), sheet_name="all_PTs")
    sig = pd.read_excel(os.path.join(OUT, "inclisiran_ror_2026Q3.xlsx"), sheet_name="signals")
    soc = pd.read_excel(os.path.join(OUT, "soc_signal_2026Q3.xlsx"), sheet_name="soc_signal")
    ctx = pd.read_excel(os.path.join(OUT, "case_context_2026Q3.xlsx"), sheet_name="pt_context")
    tto_rec = pd.read_excel(os.path.join(OUT, "tto_inclisiran_2026Q3.xlsx"), sheet_name="records")
    tto_overall = pd.read_excel(os.path.join(OUT, "tto_inclisiran_2026Q3.xlsx"), sheet_name="overall")
    tto_pt = pd.read_excel(os.path.join(OUT, "tto_inclisiran_2026Q3.xlsx"), sheet_name="by_PT")

    pt_cn, soc_cn = load_chinese_maps()
    n_drug, n_other = 143, 61620
    n_pt = len(ror)
    n_ror_sig = int(sig["signal_ROR"].sum()) if "signal_ROR" in sig else len(sig)
    n_prr_sig = int(sig["signal_PRR"].sum()) if "signal_PRR" in sig else 0
    n_soc = len(soc)
    n_soc_ror = int(soc["signal_ROR"].sum())
    n_soc_prr = int(soc["signal_PRR"].sum())

    ov = tto_overall.iloc[0]
    tto_vals = [float(v) for v in tto_rec["_tto"].dropna().tolist()]
    dur_vals = [float(v) for v in tto_rec["_dur_days"].dropna().tolist()]
    tto_median = float(ov["median_days"])
    tto_q1, tto_q3 = float(ov["q1_days"]), float(ov["q3_days"])
    tto_min, tto_max = float(ov["min_days"]), float(ov["max_days"])
    n_tto = int(ov["with_exact_TTO"])
    n_dur = int(ov["with_duration"])
    dur_median = float(ov["median_duration_days"])

    # ---------- tables ----------
    def pt_name(en):
        cn = pt_cn.get(str(en).strip().lower(), "")
        return ("%s<br><span class='cn'>%s</span>" % (esc(en), esc(cn))) if cn else esc(en)

    def soc_name(en):
        cn = soc_cn.get(str(en).strip().lower(), "")
        return ("%s<br><span class='cn'>%s</span>" % (esc(en), esc(cn))) if cn else esc(en)

    top20 = ror.sort_values("a", ascending=False).head(20)
    pt_rows = []
    for _, r in top20.iterrows():
        pt_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td>%.2f (%.2f–%.2f)</td>"
            "<td class='n'>%.2f</td><td class='n'>%.1f</td><td class='c'>%s</td></tr>"
            % (pt_name(r["PT"]), r["a"], r["ROR"], r["ROR_CI_low"], r["ROR_CI_high"],
               r["PRR"], r["chi2_yates"],
               "✔" if r["signal_ROR"] else ""))
    pt_table = ("<table><thead><tr><th>PT（中文）</th><th>a</th><th>ROR (95%%CI)</th>"
                "<th>PRR</th><th>χ²</th><th>ROR 信号</th></tr></thead><tbody>%s</tbody></table>"
                % "".join(pt_rows))

    soc_rows = []
    for _, r in soc.sort_values("a", ascending=False).iterrows():
        sig_mark = "✔" if r["signal_ROR"] else ""
        if r["signal_PRR"]:
            sig_mark = "✔✔"
        soc_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td>%.2f (%.2f–%.2f)</td>"
            "<td class='n'>%.2f</td><td class='n'>%s</td><td class='n'>%s</td><td class='c'>%s</td></tr>"
            % (soc_name(r["SOC_name"]), r["a"], r["ROR"], r["ROR_CI_low"], r["ROR_CI_high"],
               r["PRR"], pval(r["q_value_BH"]), pval(r["p_value"]), sig_mark))
    soc_table = ("<table><thead><tr><th>SOC（中文）</th><th>a</th><th>ROR (95%%CI)</th>"
                 "<th>PRR</th><th>q(FDR)</th><th>p</th><th>信号</th></tr></thead><tbody>%s</tbody></table>"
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
                 "<th>消费者</th><th>主要适应症</th><th>Signal Score</th></tr></thead>"
                 "<tbody>%s</tbody></table>" % "".join(ctx_rows))

    sig_rows = []
    for _, r in sig.sort_values(["a", "ROR"], ascending=[False, False]).iterrows():
        sig_rows.append(
            "<tr><td class='pt'>%s</td><td class='n'>%d</td><td class='n'>%d</td>"
            "<td class='n'>%d</td><td class='n'>%d</td><td>%.2f (%.2f–%.2f)</td>"
            "<td class='n'>%.2f</td><td class='n'>%.1f</td><td class='c'>%s</td></tr>"
            % (pt_name(r["PT"]), r["a"], r["b"], r["c"], r["d"], r["ROR"],
               r["ROR_CI_low"], r["ROR_CI_high"], r["PRR"], r["chi2_yates"],
               "✔" if r["signal_PRR"] else ""))
    sig_table = ("<table class='tight'><thead><tr><th>PT（中文）</th><th>a</th><th>b</th><th>c</th>"
                 "<th>d</th><th>ROR (95%%CI)</th><th>PRR</th><th>χ²</th><th>PRR 信号</th>"
                 "</tr></thead><tbody>%s</tbody></table>" % "".join(sig_rows))

    # ---------- charts ----------
    forest_pt = forest_svg(
        [{"label": r["PT"], "est": r["ROR"], "lo": r["ROR_CI_low"], "hi": r["ROR_CI_high"],
          "signal": bool(r["signal_ROR"])}
         for _, r in ror.sort_values("a", ascending=False).head(15).iterrows()],
        "图 1  Top 15 PT 的 ROR 及 95%CI（红点=ROR 信号；虚线=1）")

    soc_top = soc.sort_values("a", ascending=False).head(15)
    forest_soc = forest_svg(
        [{"label": soc_cn.get(str(r["SOC_name"]).strip().lower(), r["SOC_name"]),
          "est": r["ROR"], "lo": r["ROR_CI_low"], "hi": r["ROR_CI_high"],
          "signal": bool(r["signal_ROR"])}
         for _, r in soc_top.iterrows()],
        "图 2  Top 15 SOC 的 ROR 及 95%CI（红点=ROR 信号；虚线=1）")

    hist = hist_svg(tto_vals, "图 3  可计算 TTO 的分布（n=%d，中位 %.1f 天）" % (len(tto_vals), tto_median))

    # ---------- page ----------
    css = """
    @page { size: A4; margin: 15mm 13mm 16mm 13mm; }
    * { box-sizing: border-box; }
    body { margin:0; font-family:"Microsoft YaHei","SimSun",sans-serif; font-size:10pt;
           color:#222; line-height:1.55; -webkit-print-color-adjust:exact; print-color-adjust:exact; }
    .cover { height: 262mm; text-align:center; padding-top: 48mm; page-break-after: always; }
    .cover .kicker { color:#2c6f9e; font-size:11pt; letter-spacing:2px; }
    .cover h1 { font-size:25pt; margin:10px 0 6px; color:#16324a; }
    .cover h2 { font-size:13pt; font-weight:normal; color:#555; border:0; margin:0 0 30px; padding:0; }
    .cover .meta { margin: 0 auto; width: 118mm; text-align:left; font-size:9.5pt; color:#444; }
    .cover .meta div { border-bottom:1px dotted #ccc; padding:5px 0; }
    .cover .meta b { display:inline-block; width:30mm; color:#16324a; }
    .cover .warn { margin: 26mm auto 0; width: 130mm; font-size:8.6pt; color:#777; text-align:left; }
    h2 { font-size:14pt; color:#16324a; border-left:4px solid #2c6f9e; padding-left:8px;
         margin:22px 0 8px; page-break-after: avoid; }
    h3 { font-size:11pt; color:#2c6f9e; margin:14px 0 5px; page-break-after: avoid; }
    p { margin:5px 0; text-align:justify; }
    ul,ol { margin:5px 0 5px 18px; padding:0; }
    li { margin:2px 0; }
    table { width:100%; border-collapse:collapse; font-size:8.2pt; margin:6px 0 4px; }
    thead { display: table-header-group; }
    th { background:#eaf1f7; color:#16324a; font-weight:600; padding:4px 5px; border-bottom:1px solid #b9cddd; text-align:left; }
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
    .card .v { font-size:17pt; color:#2c6f9e; font-weight:600; line-height:1.2; }
    .card .l { font-size:8pt; color:#666; margin-top:2px; }
    .note { background:#fff8e6; border-left:3px solid #e0a800; padding:7px 9px; font-size:8.6pt; margin:8px 0; }
    .key { background:#eef6f1; border-left:3px solid #2e8b57; padding:7px 9px; font-size:8.8pt; margin:8px 0; }
    .fig { margin:8px 0 10px; page-break-inside: avoid; }
    .fig svg { width:100%; height:auto; }
    .small { font-size:8.4pt; color:#666; }
    .pagebreak { page-break-before: always; }
    .appendix h2 { border-left-color:#7a8b99; }
    """

    today = datetime.now().strftime("%Y-%m-%d")
    body = []
    body.append("""
<div class="cover">
  <div class="kicker">药物警戒 · 报告比例失衡分析</div>
  <h1>英克司兰 FAERS 信号挖掘报告</h1>
  <h2>Inclisiran / Leqvio · FAERS 2026Q3</h2>
  <div class="meta">
    <div><b>数据来源</b>FAERS ASCII 季度数据（2026Q3，7 张表）</div>
    <div><b>药物识别</b>drugname 含 inclisiran 或 leqvio</div>
    <div><b>分析层级</b>PT 级 / SOC 级 / TTO / 病例上下文</div>
    <div><b>对照</b>同季度其他药物报告</div>
    <div><b>生成日期</b>%s</div>
  </div>
  <div class="warn">本报告为探索性药物警戒分析。报告比例失衡（ROR/PRR）反映的是“报告数是否高于背景”，
  不等于真实发生率，也不能证明因果关系。单季度结果仅作方法演示与假设生成，正式结论需多季度合并、
  去重、敏感性分析及病例审阅。</div>
</div>
""" % today)

    body.append("""
<h2>摘要</h2>
<div class="cards">
  <div class="card"><div class="v">%d</div><div class="l">英克司兰报告数</div></div>
  <div class="card"><div class="v">%d</div><div class="l">对照（其他药物）报告数</div></div>
  <div class="card"><div class="v">%d</div><div class="l">PT 级 ROR 信号</div></div>
  <div class="card"><div class="v">%d</div><div class="l">SOC 级 ROR 信号</div></div>
</div>
<div class="key">
<b>核心结论：</b>
<ol>
<li><b>肌肉骨骼与结缔组织疾病</b>是最强信号（a=54，ROR 4.13，95%%CI 2.95–5.80，q=4.3×10⁻¹⁷），
主要由关节痛（arthralgia）、肢端痛（pain in extremity）、肌痛（myalgia）、肌痉挛（muscle spasms）驱动。</li>
<li><b>全身性及给药部位反应</b>报告数最多（a=69，ROR 1.61，q=0.037），包括乏力、注射部位疼痛、
流感样症状，符合注射类 siRNA 药物的已知反应谱。</li>
<li><b>神经系统</b>呈弱信号（a=44，ROR 1.63，q=0.049），由头痛、头晕、失眠等常见症状构成，解释需谨慎。</li>
<li><b>TTO</b> 可计算 27/%d 条，中位 <b>93 天</b>（IQR 29.5–119.5），提示部分事件在首剂后数月出现；
但 81%% 记录缺精确日期，只能作探索性描述。</li>
<li>未观察到死亡/危及生命结局的明显集中；但 malaise、headache、oropharyngeal pain 各有 1 例死亡报告，
需个案审阅。</li>
</ol>
</div>
""" % (n_drug, n_other, n_ror_sig, n_soc_ror, n_drug))

    body.append("""
<h2>一、数据与方法</h2>
<h3>1.1 数据源与药物识别</h3>
<ul>
<li>FAERS 2026Q3 ASCII 季度数据，使用 DEMO / DRUG / REAC / OUTC / THER / RPSR / INDI 共 7 张表，
经 FAERS-data-toolkit 预处理并合并为分析宽表。</li>
<li>药物识别：<code>drugname</code> 转小写后包含 <code>inclisiran</code> 或 <code>leqvio</code>。</li>
<li>报告去重：按 <code>caseid</code> 去重，缺失时回退 <code>primaryid</code>；同一报告同一 PT 只计一次。</li>
</ul>
<h3>1.2 报告比例失衡（PT 级）</h3>
<p>对每个 PT 构建四格表：a=用药且发生该 PT 的报告数；b=用药且发生其他 PT；c=未用药且发生该 PT；
d=未用药且发生其他 PT。ROR=(a×d)/(b×c)，95%CI 采用 Altman 公式
exp(log ROR ± 1.96×√(1/a+1/b+1/c+1/d))；PRR=[a/(a+b)]/[c/(c+d)]，χ² 采用 Yates 校正；
任一格为 0 时四格均加 0.5。</p>
<p><b>信号判据：</b>ROR 信号为 a≥3 且 95%CI 下限 &gt;1；PRR 信号为 a≥3、PRR≥2、χ²≥4。
本报告同时给出两者，避免单一指标假阳性。</p>
<h3>1.3 SOC 级分析</h3>
<p>使用 MedDRA 25.1 词典，按 <code>primary_soc_fg='Y'</code> 为每个 PT 取一个主要 SOC；
原始 PT 优先按标准 PT 英文名匹配，未命中再用 LLT 英文名兜底。8070 个唯一 PT 中，
7795 个由 PT 名命中、34 个由 LLT 名命中、241 个未匹配（3.0%），未匹配 PT 单独列出，不静默丢弃。
SOC 级四格表同样按报告去重，p 值经 Benjamini–Hochberg 校正为 q 值。</p>
<h3>1.4 TTO 与疗程</h3>
<p>开始日期来自 THER 表的 <code>START_DT</code>，通过 <code>primaryid + dsg_drug_seq</code> 关联 DRUG；
事件日期来自 DEMO 的 <code>EVENT_DT</code>。TTO = 事件日期 − 最早开始日期 + 1（首次给药日记为第 1 天）。
仅使用精确到日且合理的日期；事件早于首次给药的剔除；不完整日期（YYYYMM / YYYY）记为缺失并报告原因。
疗程由 THER 的 <code>DUR × DUR_COD</code> 换算为天。</p>
<h3>1.5 病例上下文</h3>
<p>OUTC 提供严重结局（死亡、危及生命、住院等），RPSR 提供报告人类型（医务/消费者），
INDI 提供适应症。Signal Score = PRR × 严重度权重 × log10(n+1)，仅用于排序，不是统计检验。</p>
""")

    body.append("""
<h2>二、报告概况</h2>
<ul>
<li>英克司兰报告 <b>%d</b> 份；同季度其他药物报告 <b>%d</b> 份。</li>
<li>报告数 a≥2 的 PT 共 <b>%d</b> 个；ROR 信号 <b>%d</b> 个，PRR 信号 <b>%d</b> 个。</li>
<li>MedDRA 主要 SOC 共 <b>%d</b> 个；SOC 级 ROR 信号 <b>%d</b> 个，PRR 信号 <b>%d</b> 个。</li>
</ul>
<div class="note">单季度、单药、报告自发上报，存在漏报、重复报告、适应症混杂与 Weber 效应；
以下所有结果均应按“假设生成”而非“因果结论”解读。</div>
""" % (n_drug, n_other, n_pt, n_ror_sig, n_prr_sig, n_soc, n_soc_ror, n_soc_prr))

    body.append("""
<h2>三、PT 级信号</h2>
<p>下表按报告数 a 排序列出 Top 20。完整 121 个 PT 见输出文件
<code>inclisiran_ror_2026Q3.xlsx</code>；30 个 ROR 信号 PT 见附录 A。</p>
%s
<div class="fig">%s</div>
<p class="small">解读：关节痛、肢端痛、肌痛、肌痉挛、流感样症状的 ROR 明显高于 1；
头痛、腹泻虽也达信号，但 ROR 接近 1–2，提示为非特异性背景症状；乏力未达 ROR 信号。</p>
""" % (pt_table, forest_pt))

    body.append("""
<h2>四、SOC 级信号</h2>
<p>下表列出全部 %d 个主要 SOC，按报告数 a 排序。q 值为 BH-FDR 校正后的 p 值。</p>
%s
<div class="fig">%s</div>
<div class="key">
<b>要点：</b>肌肉骨骼与结缔组织疾病是唯一同时满足 ROR 与 PRR 信号且 FDR 后极显著的 SOC
（ROR 4.13，PRR 2.95，q=4.3×10⁻¹⁷）；全身性及给药部位反应、神经系统为弱信号；
损伤/中毒/操作并发症（ROR 0.39，q=8.9×10⁻⁴）与产品问题（ROR 0.08，q=0.013）显著低于背景，
更可能反映报告结构差异而非保护效应。
</div>
""" % (n_soc, soc_table, forest_soc))

    body.append("""
<h2>五、TTO 与疗程</h2>
<div class="cards">
  <div class="card"><div class="v">%d/%d</div><div class="l">可计算 TTO 的记录</div></div>
  <div class="card"><div class="v">%.1f 天</div><div class="l">TTO 中位数（IQR %.1f–%.1f）</div></div>
  <div class="card"><div class="v">%d</div><div class="l">有疗程记录</div></div>
  <div class="card"><div class="v">%.1f 天</div><div class="l">疗程中位数</div></div>
</div>
<p>TTO 范围 %.0f–%.0f 天。缺失原因：开始日期缺失或不完整 72 条、事件早于首次给药 26 条、
事件日期不精确 18 条。也就是说，<b>143 条药物记录中只有 %d 条能算出精确 TTO</b>，
任何“中位潜伏期”结论都必须同时报告这一缺失比例。</p>
<div class="fig">%s</div>
<h3>按 PT 的 TTO（Top 15）</h3>
%s
<p class="small">TTO 是“报告事件日期 − 首次给药日期”的差值，不等于真实生物学潜伏期；
自发报告的回溯偏倚、日期缺填和用药史不完整都会影响结果。</p>
""" % (n_tto, n_drug, tto_median, tto_q1, tto_q3, n_dur, dur_median,
       tto_min, tto_max, n_tto, hist, tto_table))

    body.append("""
<h2>六、病例上下文</h2>
<p>下表按报告数列出 Top 15 PT 的严重结局、报告人类型、主要适应症与 Signal Score。
同一病例可能同时包含多个 PT，因此各列计数不能直接相加为唯一病例数。</p>
%s
<div class="note">Signal Score 仅用于优先级排序：oropharyngeal pain（73.0）、malaise（51.7）、
myalgia（38.2）、pain in extremity（36.5）、muscle spasms（34.8）排在前列，
主要受严重度权重与 PRR 共同影响，需回到原始病例逐条审阅。</div>
""" % ctx_table)

    body.append("""
<h2>七、结论与局限</h2>
<h3>7.1 结论</h3>
<ol>
<li>英克司兰在 FAERS 2026Q3 的信号高度集中在<b>肌肉骨骼与结缔组织</b>，
关节痛、肢端痛、肌痛、肌痉挛构成主要驱动 PT，与本品已知的关节痛等不良反应方向一致；
肌痛、肌痉挛是否属于类效应，仍需结合临床试验与文献进一步核实。</li>
<li><b>给药部位与全身反应</b>（注射部位疼痛、乏力、流感样症状）报告数多但效应量中等，
符合注射类 siRNA 产品的反应谱。</li>
<li><b>神经系统</b>仅为弱信号，且由头痛、头晕、失眠等非特异症状构成，不宜过度解读。</li>
<li>TTO 中位 93 天提示部分事件在首剂后数月出现，但可计算比例仅 27/143，<b>不能据此估计真实潜伏期</b>。</li>
<li>未发现死亡/危及生命结局的明显集中；个别死亡报告需结合病史、合并用药与时间关系做个案判断。</li>
</ol>
<h3>7.2 局限</h3>
<ul>
<li>单季度数据，报告量有限（143 份），置信区间较宽，亚组分析功效不足。</li>
<li>自发上报存在漏报、重复报告、刺激效应（Weber effect）与适应症混杂。</li>
<li>ROR/PRR 是报告比例失衡指标，不是发生率、相对危险度或因果效应。</li>
<li>未做多季度合并去重、未与活性对照药（PCSK9 单抗、他汀、依折麦布）比较、
未做 HCP-only 敏感性分析与序列对称性分析。</li>
<li>TTO 缺失比例高，且报告日期与实际发病日期可能不一致。</li>
</ul>
<h3>7.3 下一步建议</h3>
<ol>
<li>合并 2021–2026 全部季度，按 caseid 去重后复算，观察信号是否稳定。</li>
<li>以 PCSK9 单抗或他汀为活性对照，做 PT/SOC 级间接比较。</li>
<li>仅保留 HCP 报告做敏感性分析，评估消费者报告对信号的贡献。</li>
<li>对 Signal Score 前 10 的 PT 逐例审阅，提取用药至事件时间、合并用药、既往史与转归。</li>
<li>补充年龄/性别分布、报告年份趋势与剂量-反应分析。</li>
</ol>
""")

    body.append("""
<div class="appendix pagebreak">
<h2>附录 A　30 个 ROR 信号 PT 全表</h2>
<p>按报告数 a 降序；PRR 信号以 ✔ 标记。</p>
%s
</div>
""" % sig_table)

    body.append("""
<div class="appendix">
<h2>附录 B　数据与复现</h2>
<ul>
<li>分析脚本：<code>ror_inclisiran.py</code>、<code>soc_analysis.py</code>、
<code>tto_analysis.py</code>、<code>case_context.py</code>、<code>pt_dose_analysis.py</code>。</li>
<li>结果文件：<code>output/inclisiran_ror_2026Q3.xlsx</code>、<code>soc_signal_2026Q3.xlsx</code>、
<code>tto_inclisiran_2026Q3.xlsx</code>、<code>case_context_2026Q3.xlsx</code>。</li>
<li>MedDRA 词典：25.1 中英文版，按 <code>primary_soc_fg='Y'</code> 取主要 SOC。</li>
<li>本报告由 <code>make_report_pdf.py</code> 自动生成；表格数字直接读取上述结果文件，
未手工誊抄。</li>
</ul>
<p class="small">生成时间：%s　|　数据范围：FAERS 2026Q3　|　报告数：英克司兰 %d，对照 %d</p>
</div>
""" % (datetime.now().strftime("%Y-%m-%d %H:%M"), n_drug, n_other))

    doc = ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<title>英克司兰 FAERS 信号挖掘报告（2026Q3）</title><style>%s</style></head>"
           "<body>%s</body></html>" % (css, "".join(body)))

    with open(REPORT_HTML, "w", encoding="utf-8") as f:
        f.write(doc)
    print("HTML:", REPORT_HTML, os.path.getsize(REPORT_HTML))

    profile = os.path.join(tempfile.gettempdir(), "edge_pdf_profile")
    cmd = [EDGE, "--headless=new", "--disable-gpu", "--no-first-run",
           "--user-data-dir=" + profile, "--no-pdf-header-footer",
           "--run-all-compositor-stages-before-draw", "--virtual-time-budget=8000",
           "--print-to-pdf=" + REPORT_PDF, pathlib_uri(REPORT_HTML)]
    print("Running Edge ...")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print("Edge exit:", proc.returncode)
    if proc.stderr.strip():
        print(proc.stderr.strip()[:800])
    if os.path.isfile(REPORT_PDF):
        print("PDF:", REPORT_PDF, os.path.getsize(REPORT_PDF), "bytes")
    else:
        raise SystemExit("PDF not created")


def pathlib_uri(path):
    from pathlib import Path
    return Path(path).resolve().as_uri()


if __name__ == "__main__":
    main()
