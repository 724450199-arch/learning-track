# 网络药理学文献案例库

本文件整理了源文献中采用网络药理学的 6 篇研究论文的详细方法配置，供快速检索和方案设计参考。

---

## Case 1: 地黄-麻黄药对 (MD) 治疗 HFpEF

**文献**: Cao et al. (2026) — Investigating the mechanism of Rehmannia glutinosa–Ephedra sinica in heart failure with preserved ejection fraction by network pharmacology, metabolomics and experimental validation

**药物信息**: 地黄-麻黄药对 (MD)，2 味中药
**疾病**: Heart Failure with Preserved Ejection Fraction (HFpEF)

**流程配置**:
```
Phase 1: TCMSP 成分筛选 → OB≥30%, DL≥0.18
Phase 2: SwissTargetPrediction 靶点预测
Phase 3: GeneCards + OMIM + TTD → 2443 个 HFpEF 靶点
Phase 4: Venn → 172 个重叠靶点
Phase 5: STRING PPI → Cytoscape v3.10.3 可视化 → Degree 排名 Top 10 (TNF, GAPDH, AKT1...)
Phase 6: DAVID → GO/KEGG 富集
Phase 7: AutoDock Vina → 5 个关键化合物对接 AKT1 (PDB: 4EJN)
```

**关键参数**:
- 分子对接 Binding Energy < -7 kcal/mol 视为强结合
- Top 5 化合物: naringenin, pectolinarigenin, kaempferol, luteolin, quercetin
- 核心结论: MD 通过 PI3K/AKT 信号通路治疗 HFpEF

---

## Case 2: 参芪刺五颗粒 (SQCT) 治疗急性高山病

**文献**: Li et al. (2026) — Mechanism of Shenqi Citian Granules in the treatment of acute mountain sickness based on proteomics

**药物信息**: 参芪刺五颗粒 (SQCT)，复方
**疾病**: Acute Mountain Sickness (AMS)

**流程配置**:
```
Phase 1: PubChem → 获取 SMILES
Phase 2: SwissTargetPrediction (Probability>0)
Phase 3: GeneCards + OMIM → AMS 靶点
Phase 4: 交集分析 → 药物-疾病共同靶点 (含 HIF-1α, IL-6)
Phase 5: STRING v11.5 PPI → Cytoscape 构建 D-C-T-D 网络
Phase 6: GO + KEGG → HIF-1, TNF, NF-κB, Toll-like receptor 通路
```

**关键参数**:
- 网络类型: drug-component-target-disease (D-C-T-D), 四层网络
- 整合了蛋白质组学与网络药理学
- 核心结论: SQCT 通过 HIF-1/TNF/NF-κB 信号通路治疗 AMS

---

## Case 3: 鳖甲煎丸 (BJJP) 治疗肝癌

**文献**: Liu et al. (2026) — Bie-Jia-Jian Pill Inhibiting tumor glycolysis and promoting CD8+ cell-mediated anti-tumor immunity

**药物信息**: 鳖甲煎丸 (BJJP)，复方
**疾病**: Hepatocellular Carcinoma (HCC)

**流程配置**:
```
Phase 1: TCMSP (OB≥30%, DL≥0.18) + BATMAN-TCM (Score≥20, P≤0.05)
Phase 2: Venn → bioinformatics.com.cn → 450 个共同靶点
Phase 3: Cytoscape → drug-component-target-disease 网络
Phase 4: STRING PPI → Cytoscape 筛选核心靶点
Phase 5: Metascape → GO (BP/MF/CC) + KEGG
Phase 6: SwissDock → 分子对接 (HIF-1α, PI3K, 糖酵解酶)
```

**关键参数**:
- 450 个共同靶点
- 核心靶点: HIF-1α, PI3K
- 核心通路: Inflammatory response, hypoxia metabolism, PI3K-AKT, HIF-1 signaling
- 多组学整合: 与蛋白质组学、转录组学高度一致

---

## Case 4: 补阳还五汤 (BYHW) 治疗缺血性脑卒中

**文献**: Zhang et al. (2026) — From multi-omics discovery to experimental validation: GPC4 mediates the anti-neuroinflammatory effects of BYHW

**药物信息**: 补阳还五汤 (BYHW)，经典名方
**疾病**: Ischemic Stroke (IS)

**流程配置**:
```
Phase 1: HPLC → 178 个化学成分
Phase 2: PubChem SMILES → SwissADME + Lipinski 五规则筛选 → 19 个关键成分
Phase 3: SwissTargetPrediction (Probability>0.1) → 390 个靶点
Phase 4: GeneCards + OMIM + DisGeNET → 2492 个 IS 靶点
Phase 5: Venn → 159 个重叠靶点
Phase 6: STRING PPI → Cytoscape → 拓扑筛选
        (Closeness>0.028, Betweenness>8.828, Degree>19.172) → 29 个核心靶点
Phase 7: Metascape → GO + KEGG
Phase 8: AutoDock Vina → 8 个主要成分对接 GPC4
Phase 9: GROMACS (AMBER99SB-ILDN, TIP3P, 100ns, MM-PBSA)
```

**关键参数**:
- PPI 拓扑筛选阈值: Closeness>0.028, Betweenness>8.828, Degree>19.172
- 分子对接 Binding Energy < -5.0 kcal/mol 视为有效结合
- 8 个活性成分: calycosin, calycosin-7-glucoside, formononetin, ononin, paeoniflorin, ferulic acid, gallic acid, hydroxysafflor yellow A
- MD 模拟 100ns, MM-PBSA 计算结合自由能
- 核心结论: BYHW 通过 GPC4/TLR4/NF-κB 信号轴减轻神经炎症

---

## Case 5: 石菖蒲-远志药对 (APHP) 治疗卒中后抑郁

**文献**: Zhao et al. (2026) — Exploring the intervention mechanism of Acori Tatarinowii Rhizoma-Polygalae Radix herb pair on post-stroke depression

**药物信息**: 石菖蒲-远志药对 (APHP)，2 味中药药对
**疾病**: Post-Stroke Depression (PSD)

**流程配置**:
```
Phase 1: UPLC-Q-TOF/MS → 48 个化学成分鉴定
Phase 2: PubChem SMILES → Swiss Target Prediction → 675 个靶点
Phase 3: GeneCards + DrugBank + OMIM → PSD 靶点
Phase 4: Venny 2.1 → Venn → 549 个共同靶点
Phase 5: STRING PPI → Cytoscape 3.10.0 → BCL2, CASP3, STAT1, AKT1...
Phase 6: DAVID → KEGG 富集 (PI3K-AKT, Neuroactive ligand-receptor interaction)
Phase 7: AutoDock Tools 1.5.7 → PyMOL 2.5.2 可视化
```

**关键参数**:
- 最关键的候选成分: kaempferol (对接 PI3K, AKT, NF-κB, CCL4, IL-1β) 和 α-Asarone (主要对接 PI3K)
- 分子对接结合能 < -5.0 kcal/mol
- 整合了转录组学和代谢组学进行联合分析
- 核心结论: APHP 通过 PI3K/AKT/NF-κB 通路和咖啡因代谢通路改善 PSD

---

## Case 6: 六味药食同源植物抗结直肠癌

**文献**: ijms-26-00930 (2025) — Molecular mechanisms of six medicinal food homologous plants against colorectal cancer via network pharmacology and bioinformatics

**药物信息**: 黄芪、灵芝、山药、姜黄、甘草、葛根 (6 味药食同源植物)
**疾病**: Colorectal Cancer (CRC)

**流程配置**:
```
Phase 1: TCMSP → 303 个化合物, 453 个靶点
Phase 2: GeneCards + OMIM + TTD → 11,593 个 CRC 靶点
Phase 3: GEO GSE41258 → limma 差异分析 → 1672 个 DEGs (|logFC|≥0.585, p<0.05)
Phase 4: WGCNA (R包, soft threshold=7) → 3 个相关模块 (brown, blue, pink)
Phase 5: Venn → 49 个潜在治疗靶点
Phase 6: STRING PPI → Cytoscape 可视化
Phase 7: GO + KEGG → DAVID 富集
Phase 8: 3 种机器学习: LASSO + SVM-RFE + Random Forest → 4 个核心基因
        (CA1, CCND1, CXCL2, EIF6)
Phase 9: CIBERSORT → 免疫浸润分析 (M0 巨噬细胞, 肥大细胞)
Phase 10: 分子对接验证
```

**关键参数**:
- 差异基因阈值: |logFC|≥0.585, p<0.05 (limma 包)
- WGCNA 软阈值 power=7 (scale-free R² 评估)
- 核心基因 4 个: CA1, CCND1, CXCL2, EIF6
- 机器学习交叉验证确保结果稳健
- 核心结论: 药物通过调节 M0 巨噬细胞极化和肿瘤免疫微环境抗 CRC

---

## 案例速查表

| 方向 | 案例 | 关键差异 |
|------|------|---------|
| 单味药+网络+分子对接 | Case 1 | 经典流程, 最常用 |
| 复方+蛋白组+网药 | Case 2 | 蛋白组学交叉验证 |
| 复方+多组学+网药 | Case 3 | 多组学一致性分析 |
| 名方+多组学+MD模拟 | Case 4 | 最全面, 含 MD 模拟 |
| 药对+UPLC+多组学 | Case 5 | 药对特定, 质谱鉴定 |
| 多植物+WGCNA+ML+免疫 | Case 6 | WGCNA + 机器学习 + 免疫 |
