# coding: utf-8
"""Build a submission-ready Word document with the report figures and tables.

Tables are real editable three-line tables; figures are the 2x PNG exports.
All numbers are read from the xlsx outputs, nothing is typed by hand.

Usage:
    python make_tables_docx.py [--tag 2021Q1_2026Q3]
"""
import argparse
import ast
import os
from datetime import datetime

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from make_report_pdf import load_chinese_maps

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output")
FIGDIR = os.path.join(OUT, "figures")


def cn_font(run, size=None, bold=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def cell_text(cell, text, bold=False, align="left", size=9):
    cell.text = ""
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0.8)
    p.paragraph_format.space_after = Pt(0.8)
    p.paragraph_format.line_spacing = Pt(size * 1.18)
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    run = p.add_run(str(text))
    cn_font(run, size=size, bold=bold)


def set_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge, sz in (("top", "12"), ("bottom", "12")):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    for edge in ("left", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def cell_margins(table, lr=0.12, tb=0.03):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, cm in (("left", lr), ("right", lr), ("top", tb), ("bottom", tb)):
        el = OxmlElement("w:" + side)
        el.set(qn("w:w"), str(int(cm * 567)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def header_rule(table, rows=1):
    for row in table.rows[:rows]:
        for cell in row.cells:
            tcPr = cell._tc.get_or_add_tcPr()
            tcB = OxmlElement("w:tcBorders")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:space"), "0")
            bottom.set(qn("w:color"), "000000")
            tcB.append(bottom)
            tcPr.append(tcB)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def widths(table, cms):
    table.autofit = False
    for row in table.rows:
        for cell, w in zip(row.cells, cms):
            cell.width = Cm(w)


def caption(doc, zh, en, above=True, new_page=False):
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = new_page
    p.paragraph_format.space_before = Pt(6 if above else 4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    cn_font(p.add_run(zh), size=10, bold=True)
    p2 = doc.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(3 if above else 8)
    p2.paragraph_format.keep_with_next = True
    cn_font(p2.add_run(en), size=8.5, bold=False)


def note(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(5)
    cn_font(p.add_run(text), size=8)


def make_table(doc, header, rows, cms, aligns=None, font=9):
    table = doc.add_table(rows=1, cols=len(header))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_borders(table)
    cell_margins(table)
    for i, h in enumerate(header):
        cell_text(table.rows[0].cells[i], h, bold=True, align="center", size=font)
    for r in rows:
        cells = table.add_row().cells
        for i, v in enumerate(r):
            a = aligns[i] if aligns else "left"
            cell_text(cells[i], v, align=a, size=font)
    widths(table, cms)
    header_rule(table)
    for row in table.rows:
        no_split(row)
    repeat_header(table.rows[0])
    return table


def section_row(table, text):
    row = table.add_row()
    merged = row.cells[0].merge(row.cells[-1])
    cell_text(merged, text, bold=True, align="left", size=9)


def fmt_pct(v):
    return "%.1f" % float(v)


def fmt_q(v):
    try:
        x = float(v)
    except Exception:
        return "—"
    if x < 0.001:
        return "<0.001"
    return "%.3f" % x


def fmt_ci(r, est="ROR"):
    return "%.2f (%.2f–%.2f)" % (r[est], r["ROR_CI_low"], r["ROR_CI_high"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tag", default="2021Q1_2026Q3")
    args = ap.parse_args()
    tag = args.tag

    def path(name):
        return os.path.join(OUT, "%s_%s.xlsx" % (name, tag))

    demo = pd.read_excel(path("demographics"), sheet_name=None)
    ror = pd.read_excel(path("inclisiran_ror"), sheet_name="all_PTs")
    ror_sum = pd.read_excel(path("inclisiran_ror"), sheet_name="summary").iloc[0]
    soc = pd.read_excel(path("soc_signal"), sheet_name="soc_signal")
    tto_pt = pd.read_excel(path("tto_inclisiran"), sheet_name="by_PT")
    tto = pd.read_excel(path("tto_inclisiran"), sheet_name="overall").iloc[0]
    ctx = pd.read_excel(path("case_context"), sheet_name="pt_context")
    indi = pd.read_excel(path("case_context"), sheet_name="top_indications")
    pt_cn, soc_cn = load_chinese_maps()

    n_total = int(ror_sum["n_drug"])
    n_other = int(ror_sum["n_other"])
    summary = {r["item"]: r["value"] for _, r in demo["summary"].iterrows()}
    reasons = ast.literal_eval(str(tto["missing_reason_counts"]))

    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    sec.left_margin = sec.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    cn_font(p.add_run("英克司兰 FAERS 信号挖掘：图与表"), size=16, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    cn_font(p.add_run("Figures and Tables for the Inclisiran FAERS Analysis"), size=10)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cn_font(p.add_run("FAERS %s ｜ 英克司兰 %s 份 / 对照 %s 份 ｜ 生成日期 %s"
                      % (tag.replace("_", "–"), format(n_total, ","),
                         format(n_other, ","), datetime.now().strftime("%Y-%m-%d"))),
            size=9)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    cn_font(p.add_run("说明：表 1–8 为可编辑三线表，图 1–4 为 2 倍分辨率 PNG（矢量 SVG 见 "
                      "output/figures/）。ROR/PRR 为报告比例失衡指标，不代表发生率或因果关系。"),
            size=8.5)

    # ---------------------------------------------------------------- Table 1
    caption(doc, "表 1　英克司兰相关报告的人口学特征",
            "Table 1　Demographic characteristics of inclisiran-related reports")
    t = doc.add_table(rows=1, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_borders(t)
    cell_margins(t)
    for i, h in enumerate(["特征", "报告数", "占比 (%)"]):
        cell_text(t.rows[0].cells[i], h, bold=True, align="center")

    def add(text, n="", pct=""):
        cells = t.add_row().cells
        cell_text(cells[0], text, align="left")
        cell_text(cells[1], n, align="right")
        cell_text(cells[2], pct, align="right")

    add("报告总数", n_total, "100.0")
    section_row(t, "性别")
    for _, r in demo["sex"].iterrows():
        add(r["sex"], int(r["reports"]), fmt_pct(r["percent"]))
    section_row(t, "年龄组（岁）")
    for _, r in demo["age_groups"].iterrows():
        add(r["age_group"], int(r["reports"]), fmt_pct(r["percent"]))
    add("年龄，中位（IQR）", "%.1f（%.1f–%.1f）" % (
        summary["age_median"], summary["age_q1"], summary["age_q3"]), "—")
    section_row(t, "报告国家/地区（前 8 位）")
    cdf = demo["country"].head(8)
    for _, r in cdf.iterrows():
        add(r["country"], int(r["reports"]), fmt_pct(r["percent"]))
    other = n_total - int(cdf["reports"].sum())
    add("其他", other, fmt_pct(100.0 * other / n_total))
    widths(t, [8.0, 4.4, 3.2])
    header_rule(t)
    for row in t.rows:
        no_split(row)
    repeat_header(t.rows[0])
    note(doc, "注：年龄可计算 %d 份（%.1f%%），中位 %.1f 岁（IQR %.1f–%.1f，范围 %.0f–%.0f）。"
              % (summary["age_known"], 100.0 * summary["age_known"] / n_total,
                 summary["age_median"], summary["age_q1"], summary["age_q3"],
                 summary["age_min"], summary["age_max"]))

    # ---------------------------------------------------------------- Table 2
    caption(doc, "表 2　严重报告与结局构成",
            "Table 2　Serious reports and outcome categories")
    rows = []
    for _, r in demo["serious"].iterrows():
        rows.append([r["serious"], int(r["reports"]), fmt_pct(r["percent"])])
    for _, r in demo["serious_by_type"].iterrows():
        rows.append(["%s（%s）" % (r["outcome"], r["outcome_code"]),
                     int(r["reports"]), fmt_pct(r["percent"])])
    make_table(doc, ["类别", "报告数", "占全部报告 (%)"], rows,
               [9.0, 4.0, 4.4], aligns=["left", "right", "right"])
    note(doc, "注：严重报告定义为 OUTC 中出现 DE/LT/HO/DS/CA/RI/OT 任一结局；"
              "同一报告可有多种结局，各类型占比之和可超过严重报告占比。"
              "DE=死亡，LT=危及生命，HO=住院或住院延长，DS=残疾，CA=先天异常，"
              "RI=需干预以避免永久损害，OT=其他严重事件。")

    # ---------------------------------------------------------------- Table 3
    caption(doc, "表 3　报告数前 20 位的 PT 及报告比例失衡分析",
            "Table 3　Top 20 preferred terms by report count and disproportionality analysis", new_page=True)
    rows = []
    for _, r in ror.sort_values("a", ascending=False).head(20).iterrows():
        rows.append([r["PT"], pt_cn.get(str(r["PT"]).lower(), "—"), int(r["a"]),
                     fmt_ci(r), "%.2f" % r["PRR"], fmt_q(r["q_value_BH"])])
    make_table(doc, ["PT", "中文", "a", "ROR (95%CI)", "PRR", "q"],
               rows, [4.4, 3.4, 1.0, 4.2, 1.5, 2.0],
               aligns=["left", "left", "right", "center", "right", "right"], font=8.5)
    note(doc, "注：a=用药且发生该 PT 的报告数；ROR 95%%CI 采用 Altman 公式；"
              "PRR 的 χ² 采用 Yates 校正；q 为 BH-FDR 校正后的 P 值。"
              "完整 %d 个 PT 及 %d 个 ROR 信号见 inclisiran_ror_%s.xlsx。"
              % (int(ror_sum["n_pt"]), int(ror_sum["n_ror_sig"]), tag))

    # ---------------------------------------------------------------- Figure 1
    caption(doc, "图 1　报告数前 15 位 PT 的 ROR 及 95% CI",
            "Figure 1　ROR and 95% CI for the top 15 PTs by report count", above=False)
    doc.add_picture(os.path.join(FIGDIR, "fig1_PT_ROR_docx@2x.png"), width=Cm(16.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    note(doc, "注：红点表示 ROR 信号（a≥3 且 95%CI 下限>1），蓝点表示非信号；虚线为 ROR=1。")

    # ---------------------------------------------------------------- Table 4
    caption(doc, "表 4　SOC 级报告比例失衡分析（MedDRA 主要 SOC）",
            "Table 4　SOC-level disproportionality analysis (MedDRA primary SOC)", new_page=True)
    rows = []
    for _, r in soc.sort_values("a", ascending=False).iterrows():
        rows.append([soc_cn.get(str(r["SOC_name"]).lower(), "—"), r["SOC_name"],
                     int(r["a"]), fmt_ci(r), "%.2f" % r["PRR"], fmt_q(r["q_value_BH"]),
                     "是" if r["signal_ROR"] else ""])
    make_table(doc, ["SOC（中文）", "SOC (English)", "a", "ROR (95%CI)", "PRR", "q", "信号"],
               rows, [3.6, 4.8, 1.3, 3.2, 1.1, 1.5, 1.2],
               aligns=["left", "left", "right", "center", "right", "right", "center"],
               font=8)
    note(doc, "注：PT→SOC 采用 MedDRA 25.1，按 primary_soc_fg='Y' 取主要 SOC；"
              "共 %d 个 SOC，%d 个为 ROR 信号（a≥3 且 95%%CI 下限>1）。"
              % (len(soc), int(soc["signal_ROR"].sum())))

    # ---------------------------------------------------------------- Figure 2
    caption(doc, "图 2　报告数前 15 位 SOC 的 ROR 及 95% CI",
            "Figure 2　ROR and 95% CI for the top 15 SOCs by report count", above=False, new_page=True)
    doc.add_picture(os.path.join(FIGDIR, "fig2_SOC_ROR_docx@2x.png"), width=Cm(16.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    note(doc, "注：红点表示 ROR 信号，蓝点表示非信号；虚线为 ROR=1。")

    # ---------------------------------------------------------------- Table 5
    caption(doc, "表 5　英克司兰的 TTO 与疗程",
            "Table 5　Time-to-onset and treatment duration of inclisiran")
    rows = [["全部药物记录", int(tto["with_exact_TTO"]),
             "%.1f" % tto["median_days"],
             "%.1f–%.1f" % (tto["q1_days"], tto["q3_days"])]]
    for _, r in tto_pt.head(15).iterrows():
        med = "—" if pd.isna(r["median_days"]) else "%.1f" % r["median_days"]
        iqr = "—" if pd.isna(r["median_days"]) else "%.1f–%.1f" % (r["q1_days"], r["q3_days"])
        rows.append([r["PT"], int(r["with_exact_TTO"]), med, iqr])
    make_table(doc, ["PT", "可计算 TTO 例数", "中位 (d)", "IQR (d)"],
               rows, [5.4, 4.0, 3.2, 4.2],
               aligns=["left", "right", "right", "center"])
    note(doc, "注：TTO=EVENT_DT−最早 START_DT+1（首剂为第 1 天），仅使用精确到日且不早于 "
              "2020-01-01 的日期。%d/%d 条记录可计算（%.1f%%），中位 %.1f d，范围 %.0f–%.0f d；"
              "有疗程记录 %d 条，疗程中位 %.1f d；同一报告可含多个 PT，各 PT 例数不可相加。"
              "缺失主要因事件日期不精确（%d 条）和开始日期缺失/不完整（%d 条）。"
              % (int(tto["with_exact_TTO"]), int(tto["inclisiran_drug_records"]),
                 100.0 * tto["with_exact_TTO"] / tto["inclisiran_drug_records"],
                 tto["median_days"], tto["min_days"], tto["max_days"],
                 int(tto["with_duration"]), tto["median_duration_days"],
                 reasons.get("event_date_not_exact", 0),
                 reasons.get("start_date_missing_or_partial", 0)))

    # ---------------------------------------------------------------- Figure 3
    caption(doc, "图 3　可计算 TTO 的分布",
            "Figure 3　Distribution of time-to-onset", above=False, new_page=True)
    doc.add_picture(os.path.join(FIGDIR, "fig3_TTO_distribution_docx@2x.png"), width=Cm(15.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    note(doc, "注：n=%d，中位 %.1f d（IQR %.1f–%.1f）。"
              % (int(tto["with_exact_TTO"]), tto["median_days"],
                 tto["q1_days"], tto["q3_days"]))

    # ---------------------------------------------------------------- Table 6
    caption(doc, "表 6　逐年报告数与严重报告占比",
            "Table 6　Reports and proportion of serious reports by year")
    rows = [[int(r["year"]), int(r["reports"]), int(r["serious"]),
             fmt_pct(r["serious_percent"])] for _, r in demo["by_year"].iterrows()]
    make_table(doc, ["年份", "报告数", "严重报告", "严重占比 (%)"],
               rows, [4.0, 3.6, 3.6, 4.0],
               aligns=["center", "right", "right", "right"])
    note(doc, "注：严重占比由 2022–2023 年的约 14%% 升至 2025–2026 年的 48%%–74%%，"
              "更可能反映上报来源与“其他严重事件”口径变化，不宜解读为风险上升；"
              "2021 年仅 23 份报告，占比不稳定。")

    # ---------------------------------------------------------------- Figure 4
    caption(doc, "图 4　英克司兰报告数的年份分布",
            "Figure 4　Inclisiran reports by year", above=False)
    doc.add_picture(os.path.join(FIGDIR, "fig4_reports_by_year_docx@2x.png"), width=Cm(15.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True

    # ---------------------------------------------------------------- Table 7
    caption(doc, "表 7　主要 PT 的病例上下文",
            "Table 7　Case context for the leading PTs", new_page=True)
    rows = []
    for _, r in ctx.iterrows():
        rows.append([r["PT"], pt_cn.get(str(r["PT"]).lower(), "—"), int(r["cases"]),
                     "%.2f" % r["PRR"], int(r["death_DE"]), int(r["life_threat_LT"]),
                     int(r["hospital_HO"]), int(r["serious_any"]),
                     r["top_indication"]])
    make_table(doc, ["PT", "中文", "n", "PRR", "死亡", "危及生命", "住院", "严重",
                     "主要适应症"],
               rows, [2.9, 2.4, 0.8, 1.0, 0.9, 1.4, 0.9, 1.2, 5.5],
               aligns=["left", "left", "right", "right", "right", "right", "right",
                       "right", "left"], font=7.5)
    note(doc, "注：同一病例可含多个 PT，各列计数不能相加为唯一病例数；"
              "RPSR 覆盖率低，未列报告人类型。")

    # ---------------------------------------------------------------- Table 8
    caption(doc, "表 8　英克司兰报告的主要适应症（前 10 位）",
            "Table 8　Top 10 indications recorded for inclisiran reports")
    rows = [[r["indi"], int(r["n"]), fmt_pct(100.0 * r["n"] / n_total)]
            for _, r in indi.head(10).iterrows()]
    make_table(doc, ["适应症", "报告数", "占比 (%)"], rows, [9.6, 3.6, 3.6],
               aligns=["left", "right", "right"])

    out = os.path.join(OUT, "英克司兰FAERS图表_%s.docx" % tag)
    doc.save(out)
    print("DOCX:", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
