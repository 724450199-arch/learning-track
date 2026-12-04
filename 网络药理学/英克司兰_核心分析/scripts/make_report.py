# -*- coding: utf-8 -*-
"""根据分析结果生成 Markdown 报告（供 pandoc 转 PDF）。"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE = Path(r"E:\learning-track\网络药理学\英克司兰_核心分析")
DATA = BASE / "data"
OUT = BASE / "英克司兰_网络药理学核心分析报告.md"

summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
enr = pd.read_csv(DATA / "enrichment_results.csv")
nodes = pd.read_csv(DATA / "ppi_nodes.csv")
edges = pd.read_csv(DATA / "ppi_edges.csv")
ot = pd.read_csv(DATA / "opentargets_disease_targets.csv")
dg = pd.read_csv(DATA / "disgenet_disease_targets.csv")
partners = pd.read_csv(DATA / "pcsk9_string_partners.csv")


def md_table(df: pd.DataFrame, cols: dict) -> str:
    header = "| " + " | ".join(cols.values()) + " |"
    sep = "|" + "|".join(["------"] * len(cols)) + "|"
    rows = []
    for _, r in df.iterrows():
        vals = []
        for c in cols:
            v = r[c]
            if isinstance(v, float):
                if c == "p_value":
                    vals.append(f"{v:.2e}")
                elif c == "gene_ratio":
                    vals.append(f"{v:.2f}")
                else:
                    vals.append(f"{v:g}")
            else:
                vals.append(str(v))
        rows.append("| " + " | ".join(vals) + " |")
    return "\n".join([header, sep] + rows)


disease_counts = ot.groupby("disease").size().reset_index(name="count")
dg_counts = dg.groupby("disease").size().reset_index(name="count")

top_hubs = nodes.sort_values("degree", ascending=False).head(10).copy()
top_hubs["in_drug_side"] = top_hubs["in_drug_side"].map({True: "是", False: "否"})
top_hubs["in_disease"] = top_hubs["in_disease"].map({True: "是", False: "否"})

top_enr = enr.sort_values("p_value").head(15).copy()
top_enr["gene_ratio"] = top_enr["intersection_size"] / top_enr["query_size"]

intersection = summary["intersection_genes"]

md = f"""# 英克司兰（Inclisiran）治疗高胆固醇血症 / ASCVD
## 网络药理学核心分析报告

> 分析日期：{summary['date']}
> 数据来源：Open Targets Platform、DisGeNET（经 Enrichr）、STRING、g:Profiler
> 分析脚本：`scripts/run_analysis.py`（可复现）

---

## 一、研究背景与适配说明

英克司兰是一种 **GalNAc 偶联小干扰 RNA（siRNA）**，靶向 **PCSK9 mRNA**，通过 RNA 干扰降低 PCSK9 蛋白水平，进而增加肝细胞表面 LDLR、降低血浆 LDL-C。它不属于中药复方或小分子化合物，因此本分析对经典网络药理学流程做了如下适配：

- **不进行** TCMSP 成分筛选（OB/DL）、SwissADME Lipinski 规则、SwissTargetPrediction 小分子靶点预测；
- 药物侧靶点定义为 **PCSK9 及其 STRING 一阶互作蛋白**；
- 疾病侧靶点来自 Open Targets 与 DisGeNET，取并集；
- PPI 与 GO/KEGG 富集按标准网络药理学流程执行；
- **不进行** AutoDock Vina 小分子对接（siRNA 不适用），相互作用验证建议用 RNA–RNA 杂交 / GalNAc–ASGPR 体系。

## 二、数据与方法

### 2.1 疾病靶点

| 疾病（Open Targets） | 关联靶点总数 | 本次取 Top |
|---|---:|---:|
{md_table(disease_counts, {"disease": "疾病", "count": "纳入靶点数"})}

补充 DisGeNET 基因集（经 Enrichr）：

| DisGeNET 疾病条目 | 基因数 |
|---|---:|
{md_table(dg_counts, {"disease": "疾病条目", "count": "基因数"})}

四类疾病 Open Targets Top 200 靶点与 DisGeNET 基因集合并去重后，共得到 **{summary['disease_genes']}** 个疾病相关靶点。

### 2.2 药物侧靶点

- 直接靶点：**PCSK9**（siRNA 降解 PCSK9 mRNA）
- STRING 一阶互作蛋白（confidence > 0.7，Top 50）：**{len(partners)}** 个
- 药物侧靶点合计：**{summary['drug_side_genes']}** 个

### 2.3 交集与 PPI

- 药物侧 ∩ 疾病靶点：**{len(intersection)}** 个
- STRING PPI 网络（confidence > 0.4）：**{summary['ppi_nodes']}** 个节点、**{summary['ppi_edges']}** 条边

交集靶点：

{", ".join("`" + g + "`" for g in intersection)}

### 2.4 富集分析

使用 g:Profiler 对交集靶点做 GO（BP/CC/MF）与 KEGG 富集，显著性阈值 P < 0.05，共得到 **{summary['enrichment_count']}** 个显著条目。

## 三、结果

### 3.1 药物侧与疾病靶点交集

![Venn](figures/fig1_venn.png)

### 3.2 PPI 网络与核心靶点

![PPI](figures/fig2_ppi.png)

按 Degree 排序的核心靶点：

{md_table(top_hubs, {"gene": "基因", "degree": "Degree", "in_drug_side": "药物侧", "in_disease": "疾病侧"})}

### 3.3 GO / KEGG 富集

![Enrichment](figures/fig3_enrichment.png)

Top 15 富集条目：

{md_table(top_enr, {"source": "来源", "native": "ID", "name": "条目", "p_value": "P 值", "intersection_size": "命中基因数", "query_size": "输入基因数", "gene_ratio": "Gene Ratio"})}

### 3.4 药物—靶点—通路网络

![DTP](figures/fig4_dtp.png)

## 四、结果解读

1. **核心通路高度集中在胆固醇代谢**：KEGG「Cholesterol metabolism」富集最显著（P = {enr.iloc[0]['p_value']:.2e}，12/20 个基因命中），GO 的 cholesterol metabolic process、cholesterol homeostasis、sterol transport 等同样居前，与英克司兰降 LDL-C 的药理机制一致。
2. **核心靶点符合已知机制**：PPI 网络中 PCSK9（Degree {int(nodes.loc[nodes.gene=='PCSK9','degree'].iloc[0])}）、LDLR（{int(nodes.loc[nodes.gene=='LDLR','degree'].iloc[0])}）、APOE、APOB、HMGCR、CETP 等构成中心节点，覆盖「PCSK9 → LDLR 降解 → 血浆 LDL-C」主轴，并连接胆固醇合成（HMGCR）、脂蛋白组装/转运（APOB、APOE、APOA1、APOC3）与肠道吸收（NPC1L1、ABCG5）。
3. **网络药理学视角的价值**：除直接靶点 PCSK9 外，交集还提示 ANGPTL3、LPA、CETP、NPC1L1 等与残余心血管风险相关的节点，可作为联合治疗或耐药机制研究的候选方向。

## 五、局限性

- 英克司兰是 siRNA，本分析未做小分子成分筛选与分子对接，药物侧靶点以 PCSK9 及一阶互作蛋白近似，不能等同于 siRNA 的直接结合组学。
- Open Targets 关联分数反映综合证据强度，不等同于因果关系；每种疾病仅取 Top 200，可能遗漏低分但生物学相关的靶点。
- DisGeNET 基因集来自文献/数据库整合，存在文献偏倚；不同版本结果可能不同。
- STRING PPI 基于数据库证据与预测，confidence > 0.4 属于中等置信度，核心节点需实验验证。
- **网络药理学结果必须通过实验验证**（如 HepG2 中 PCSK9 mRNA、LDLR 蛋白、LDL 摄取实验），单靠计算预测不足以支撑论文结论。

## 六、复现方式

```bash
# 1. 运行分析（需联网；脚本会写入 raw/、data/、figures/）
python scripts/run_analysis.py

# 2. 生成报告 Markdown
python scripts/make_report.py
```

原始 API 返回保存在 `raw/`，整理后的表格保存在 `data/`，图片保存在 `figures/`。

## 七、参考数据源

- Open Targets Platform GraphQL API：<https://api.platform.opentargets.org/api/v4/graphql>
- Enrichr / DisGeNET 基因集：<https://maayanlab.cloud/Enrichr/>
- STRING DB API：<https://string-db.org/api>
- g:Profiler API：<https://biit.cs.ut.ee/gprofiler/api/gost/profile/>

> 查询日期：{summary['date']}。数据库会持续更新，复现时结果可能略有差异。
"""

OUT.write_text(md, encoding="utf-8")
print(f"report written: {OUT} ({len(md)} chars)")
