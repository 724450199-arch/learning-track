#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_generator.py — 中药网络药理学分析方案生成器

输入药名 + 疾病，输出分阶段的分析方案 Markdown 表（工具/数据库、关键参数、预期产出、预期图表）。
是 "药小希" 网络药理学 Skill 的执行组件，把纯方法论升级为可一键生成的方案。

支持「反填已有数据」：若你已拿到真实的药物成分 / 药物靶点 / 疾病靶点列表，
传入后脚本会自动标注哪些阶段可跳过，并在同时提供药物靶点 + 疾病靶点时
直接计算交集靶点，生成「从阶段X开始」的执行起点。

用法:
  python plan_generator.py --drug "补阳还五汤" --disease "缺血性脑卒中" --depth advanced --out plan.md
  python plan_generator.py --drug "地黄-麻黄药对" --disease "HFpEF" --depth standard --match-case
  python plan_generator.py --drug "XX复方" --disease "YY病" --drug-targets targets.txt --disease-targets disease_genes.txt --out plan.md
"""

import argparse
import os
import re

# ---------------------------------------------------------------------------
# 阶段配置（知识库，源自 6 篇 2026 文献的方法学提炼）
# ---------------------------------------------------------------------------
PHASES = [
    {
        "phase": 1,
        "name": "活性成分筛选",
        "tools": "TCMSP (OB≥30%, DL≥0.18) / BATMAN-TCM (Score≥20, P≤0.05) / SwissADME (Lipinski 五规则)",
        "params": "OB≥30%, DL≥0.18（过少可放宽至 OB≥20%, DL≥0.10）；SwissADME 须全满足 Lipinski：MW≤500, MLOGP≤4.15, HBA≤10, HBD≤5",
        "output": "活性化合物列表（含 PubChem CID、SMILES）",
        "chart": "—",
    },
    {
        "phase": 2,
        "name": "靶点预测",
        "tools": "SwissTargetPrediction (Probability>0) / TCMSP 内置 / PharmMapper / STITCH",
        "params": "SwissTargetPrediction 必须用 SMILES 输入（勿用化合物名称）；保留 Probability>0 的靶点",
        "output": "药物靶点基因列表",
        "chart": "—",
    },
    {
        "phase": 3,
        "name": "疾病靶点获取",
        "tools": "GeneCards / OMIM / DisGeNET (score≥0.1) / TTD",
        "params": "GeneCards 取 relevance score > 中位数或 Top 10%；多库联合去重合并；建议注明查询日期",
        "output": "疾病相关基因列表",
        "chart": "—",
    },
    {
        "phase": 4,
        "name": "交集靶点分析",
        "tools": "Venny 2.1 / bioinformatics.com.cn / R (VennDiagram)",
        "params": "取药物-疾病共同靶点；多组学场景可叠加组学差异基因取交集",
        "output": "药物-疾病共同靶点列表",
        "chart": "韦恩图 (Venn Diagram)",
    },
    {
        "phase": 5,
        "name": "PPI 网络构建",
        "tools": "STRING v11.5/v12.0 + Cytoscape v3.10.x (NetworkAnalyzer)",
        "params": "物种 Homo sapiens, confidence>0.4；按 Degree/Betweenness/Closeness 阈值筛核心；MCODE/cytoHubba(MCC) 做模块",
        "output": "核心靶点列表 + PPI 拓扑参数表",
        "chart": "PPI 网络图（节点大小=Degree, 颜色=连接度）",
    },
    {
        "phase": 6,
        "name": "GO/KEGG 富集分析",
        "tools": "DAVID / Metascape / R (clusterProfiler)",
        "params": "GO 三大类 (BP/CC/MF) + KEGG 通路；比较不同实验需记录 DAVID 版本号",
        "output": "富集结果表 + 通路可视化图",
        "chart": "气泡图 / 柱状图 / 弦图",
    },
    {
        "phase": 7,
        "name": "分子对接验证",
        "tools": "AutoDock Vina / MOE / SwissDock / Discovery Studio",
        "params": "结构来自 PDB/AlphaFold；Grid box 覆盖活性位点，生成 9–30 构象；BE < -5 kcal/mol 较好, < -7 优秀",
        "output": "结合能结果 + 关键相互作用",
        "chart": "对接 3D 图 / 2D 相互作用图 (PyMOL/LigPlot/PLIP)",
    },
    {
        "phase": 8,
        "name": "分子动力学模拟 (进阶)",
        "tools": "GROMACS / AMBER",
        "params": "力场 AMBER99SB-ILDN/CHARMM36；水模型 TIP3P/SPC/E；50–100 ns（平衡 10–20 ns）；RMSD 稳定后 20 ns 用于分析",
        "output": "轨迹稳定性与自由能数据",
        "chart": "RMSD/RMSF/Rg 曲线 + MM-PBSA 自由能图",
    },
    {
        "phase": 9,
        "name": "多组学整合 (进阶)",
        "tools": "RNA-seq(DESeq2/limma) / 蛋白质组(DIA/TMT, MaxQuant) / 代谢组(UHPLC-QTOF-MS, XCMS) / 16S(QIIME2) / WGCNA / ML(LASSO,SVM-RFE,RF) / CIBERSORT",
        "params": "差异分析→通路富集→共表达模块→核心基因筛选→免疫浸润；与网药结果交叉验证",
        "output": "多组学一致的核心靶点与通路",
        "chart": "热图 / 火山图 / 免疫浸润堆叠柱状图",
    },
    {
        "phase": 10,
        "name": "实验验证指导",
        "tools": "Western Blot / RT-qPCR / 免疫荧光(IF) / 流式 / 动物模型(HE,Nissl,IHC,ELISA)",
        "params": "分子→细胞→动物三层验证；网药结论须有实验支撑方可发表",
        "output": "验证实验方案",
        "chart": "—",
    },
]

# 案例索引（用于 --match-case 相似度推荐）
CASES = [
    {"name": "Case 1 地黄-麻黄药对→HFpEF", "kw": ["药对", "hfpef", "心衰", "地黄", "麻黄", "pi3k", "akt"], "flow": "TCMSP→SwissTarget→STRING→Cytoscape→DAVID→AutoDock Vina"},
    {"name": "Case 2 参芪刺五颗粒→急性高山病", "kw": ["复方", "ams", "高山", "蛋白组", "hif", "tnf", "nf-κb"], "flow": "SwissTarget→GeneCards→STRING→Cytoscape (D-C-T-D)"},
    {"name": "Case 3 鳖甲煎丸→肝癌", "kw": ["复方", "肝癌", "hcc", "糖酵解", "cd8", "hif", "pi3k"], "flow": "TCMSP+BATMAN→Metascape→Cytoscape→SwissDock"},
    {"name": "Case 4 补阳还五汤→缺血性脑卒中", "kw": ["名方", "卒中", "缺血", "神经炎症", "gpc4", "tlr4", "nf-κb", "md"], "flow": "SwissADME→SwissTarget→STRING→Cytoscape→Metascape→AutoDock Vina→GROMACS"},
    {"name": "Case 5 石菖蒲-远志药对→卒中后抑郁", "kw": ["药对", "抑郁", "psd", "卒中", "pi3k", "akt", "质谱"], "flow": "UPLC-MS→SwissTarget→STRING→DAVID→AutoDock"},
    {"name": "Case 6 六味药食同源→结直肠癌", "kw": ["药食同源", "结直肠癌", "crc", "wgcna", "机器学习", "免疫浸润"], "flow": "TCMSP→GEO/WGCNA→STRING→3 ML→CIBERSORT→对接"},
]


def parse_list(val):
    """解析基因/化合物列表：支持「文件路径」（每行一个，支持 # 注释）或「逗号分隔字符串」。"""
    if not val:
        return []
    if os.path.isfile(val):
        items = []
        with open(val, "r", encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln or ln.startswith("#"):
                    continue
                # 兼容 "AKT1\t0.95" 或 "AKT1, 0.95" 这类带评分的格式，只取第一列
                items.append(re.split(r"[\t,]", ln)[0].strip())
        return items
    return [x.strip() for x in val.split(",") if x.strip()]


def build_plan(drug, disease, depth):
    max_phase = 7 if depth == "standard" else 10
    phases = [p for p in PHASES if p["phase"] <= max_phase]

    lines = []
    lines.append(f"# 网络药理学分析方案：{drug} 治疗 {disease}")
    lines.append("")
    lines.append(f"> 生成深度：**{'标准流程（阶段1–7）' if depth == 'standard' else '完整流程（阶段1–10，含 MD 模拟与多组学整合）'}**")
    lines.append("")
    lines.append("## 阶段路线图")
    lines.append("")
    lines.append("| 阶段 | 分析步骤 | 推荐工具/数据库 | 关键参数 | 预期产出 | 预期图表 |")
    lines.append("|------|---------|----------------|---------|---------|---------|")
    for p in phases:
        lines.append(
            f"| {p['phase']} | {p['name']} | {p['tools']} | {p['params']} | {p['output']} | {p['chart']} |"
        )
    lines.append("")
    lines.append("## 研究背景与可行性")
    lines.append("")
    lines.append(f"- **药物**：{drug}")
    lines.append(f"- **疾病**：{disease}")
    lines.append("- **可行性**：建议先确认药物已有成分/靶点文献基础，再进入标准化筛选流程。")
    lines.append("")
    lines.append("## 时间与资源估计")
    lines.append("")
    lines.append("- 数据库检索与筛选：1–2 天")
    lines.append("- PPI 与富集分析：0.5–1 天")
    lines.append("- 分子对接：1–2 天（视化合物数量）")
    lines.append("- MD 模拟（进阶）：1–2 周（算力依赖）")
    lines.append("- 多组学整合（进阶）：2–4 周（含组学数据获取）")
    lines.append("- 实验验证：按实际课题周期")
    lines.append("")
    lines.append("> 提示：网络药理学结论必须通过实验验证，单靠计算预测不足以发表。详细工具库、案例与图表规范见 Skill 的 `references/`。")
    return "\n".join(lines)


def build_backfill(compounds, drug_targets, disease_targets):
    """根据已有数据反填方案：标注可跳过阶段，并在双列表齐全时计算交集靶点。"""
    if not (compounds or drug_targets or disease_targets):
        return "", 1

    lines = ["## 已有数据反填", ""]
    start = 1

    if compounds:
        preview = ", ".join(compounds[:8]) + ("…" if len(compounds) > 8 else "")
        lines.append(f"- **药物活性成分**：{len(compounds)} 个（如 {preview}）→ 阶段1 可跳过")
        start = max(start, 2)
    if drug_targets:
        lines.append(f"- **药物靶点**：{len(drug_targets)} 个 → 阶段2 可跳过")
        start = max(start, 3)
    if disease_targets:
        lines.append(f"- **疾病靶点**：{len(disease_targets)} 个 → 阶段3 可跳过")
        start = max(start, 4)

    if drug_targets and disease_targets:
        common = sorted(set(drug_targets) & set(disease_targets))
        only_drug = sorted(set(drug_targets) - set(disease_targets))
        only_disease = sorted(set(disease_targets) - set(drug_targets))
        lines.append(f"- **交集靶点（药物∩疾病）**：**{len(common)} 个**")
        if common:
            lines.append("")
            lines.append("| 交集靶点 | 角色 |")
            lines.append("|---------|------|")
            for g in common:
                lines.append(f"| {g} | 候选核心靶点 |")
        lines.append("")
        lines.append(f"- 仅药物侧靶点：{len(only_drug)} 个；仅疾病侧靶点：{len(only_disease)} 个（可作为补充验证方向）")
        lines.append("")
        lines.append("→ **阶段2–4 已完成，建议从阶段5（PPI 网络构建）直接开始。**")
        start = max(start, 5)
    else:
        lines.append(f"→ 建议从**阶段{start}**开始执行（尚未提供双侧靶点，交集分析待补）。")
    lines.append("")
    return "\n".join(lines), start


def match_case(drug, disease):
    text = (drug + " " + disease).lower()
    best, best_score = None, 0
    for c in CASES:
        score = sum(1 for k in c["kw"] if k in text)
        if score > best_score:
            best, best_score = c, score
    if best is None:
        return "未找到强匹配，建议直接查阅 references/case-studies.md 挑选相似研究。"
    if best_score == 0:
        return (f"未检测到关键词强匹配，可参考最通用配置：**{best['name']}**\n"
                f"  代表流程：{best['flow']}\n"
                f"  建议查阅 references/case-studies.md 选取更贴近的研究。")
    return (f"推荐参考案例：**{best['name']}**（匹配度 {best_score}）\n"
            f"  代表流程：{best['flow']}\n"
            f"  详见 references/case-studies.md。")


def main():
    ap = argparse.ArgumentParser(description="中药网络药理学分析方案生成器")
    ap.add_argument("--drug", required=True, help="中药/药对/复方名称，如 '补阳还五汤'")
    ap.add_argument("--disease", required=True, help="目标疾病，如 '缺血性脑卒中'")
    ap.add_argument("--depth", choices=["standard", "advanced"], default="advanced",
                    help="standard=阶段1–7；advanced=阶段1–10（默认）")
    ap.add_argument("--out", default=None, help="输出 Markdown 文件路径（不填则打印到终端）")
    ap.add_argument("--match-case", action="store_true", help="从案例库推荐最相似的已有研究")
    ap.add_argument("--compounds", default=None, help="已有药物成分列表：文件路径(每行一个) 或 逗号分隔")
    ap.add_argument("--drug-targets", dest="drug_targets", default=None,
                    help="已有药物靶点基因列表：文件路径(每行一个,可带评分) 或 逗号分隔")
    ap.add_argument("--disease-targets", dest="disease_targets", default=None,
                    help="已有疾病靶点基因列表：文件路径(每行一个,可带评分) 或 逗号分隔")
    args = ap.parse_args()

    compounds = parse_list(args.compounds)
    drug_targets = parse_list(args.drug_targets)
    disease_targets = parse_list(args.disease_targets)

    plan = build_plan(args.drug, args.disease, args.depth)

    backfill, start = build_backfill(compounds, drug_targets, disease_targets)
    if backfill:
        plan += "\n\n" + backfill
        plan = plan.replace(
            f"# 网络药理学分析方案：{args.drug} 治疗 {args.disease}",
            f"# 网络药理学分析方案：{args.drug} 治疗 {args.disease}\n\n> **执行起点：阶段{start}**（已反填 {len(compounds)} 成分 / {len(drug_targets)} 药物靶点 / {len(disease_targets)} 疾病靶点）",
        )

    if args.match_case:
        plan += "\n\n## 相似案例推荐\n\n" + match_case(args.drug, args.disease)

    if args.out:
        out_path = os.path.abspath(args.out)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(plan)
        print(f"[plan_generator] 方案已生成: {out_path}")
    else:
        print(plan)


if __name__ == "__main__":
    main()
