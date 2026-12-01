# 网络药理学图表规范

本文件汇总了 11 种网络药理学常用图表的制作要求、软件选择和学术规范。

---

## 1. 韦恩图 (Venn Diagram)

| 项目 | 说明 |
|------|------|
| **用途** | 展示药物靶点与疾病靶点的交集，或不同组学数据的共同/特异靶点 |
| **推荐软件** | Venny 2.1 (在线) / bioinformatics.com.cn / R (VennDiagram / ggvenn) |
| **颜色** | 柔和对比色 (推荐: #E41A1C, #377EB8, #4DAF4A, #984EA3) |
| **标注** | 每个区域标注数字，外围标注集合名称 |
| **分辨率** | ≥300 dpi |
| **发表示例** | Cao 2026 Fig.4A, Liu 2026 Fig.8A, Zhao 2026 Fig.6A |

## 2. PPI 网络图 (Protein-Protein Interaction Network)

| 项目 | 说明 |
|------|------|
| **用途** | 展示蛋白间的相互作用关系，识别核心靶点 |
| **推荐软件** | Cytoscape + STRING 数据导入 |
| **节点设计** | 大小 = Degree 值 (越大越核心)；
  颜色 = Degree 渐变 (从浅到深/从蓝到红) |
| **边设计** | 粗细 = 结合强度 / confidence score |
| **布局算法** | Force-directed layout (Cytoscape: force-directed 或 yFiles Organic) |
| **核心标注** | Top 10 核心靶点标注基因名 |
| **发表示例** | Cao 2026 Fig.4B, Liu 2026 Fig.8C, Zhao 2026 Fig.6B |

## 3. 药物-成分-靶点-疾病网络 (D-C-T-D Network)

| 项目 | 说明 |
|------|------|
| **用途** | 多层级网络展示药物→成分→靶点→疾病的调控关系 |
| **软件** | Cytoscape |
| **层级设计** | 4 层布局: 药物 (Top) → 成分 → 靶点 → 疾病 (Bottom) |
| **节点颜色** | 每层用不同颜色区分 (如药物=红, 成分=橙, 靶点=蓝, 疾病=绿) |
| **节点大小** | Degree 越大节点越大 |
| **边** | 表示"作用于"或"相关于"的关系 |
| **发表示例** | Cao 2026 Fig.4C, Liu 2026 Fig.8B, Zhao 2026 Fig.6C |

## 4. GO 富集柱状图 / 条形图

| 项目 | 说明 |
|------|------|
| **用途** | 展示 GO 三大类 (BP, CC, MF) 富集结果 |
| **推荐软件** | DAVID (在线) / R (ggplot2 / clusterProfiler) |
| **横轴** | -log10(P-value) 或 Enrichment Score 或 Gene count |
| **纵轴** | GO term 名称 |
| **颜色** | BP=#E41A1C / CC=#377EB8 / MF=#4DAF4A |
| **排序** | 按 P-value 或 Gene count 降序 |
| **发表示例** | Cao 2026 Fig.4D, Liu 2026 Fig.8D |

## 5. KEGG 通路富集气泡图

| 项目 | 说明 |
|------|------|
| **用途** | 展示 KEGG 通路富集结果 |
| **推荐软件** | Metascape / DAVID / R (ggplot2 / clusterProfiler) |
| **X 轴** | GeneRatio 或 Count |
| **Y 轴** | Pathway 名称 |
| **气泡大小** | 富集基因数量 (Count) |
| **气泡颜色** | -log10(P-value) 或 P-value (红/蓝渐变) |
| **Top N** | 显示 Top 15-20 条通路 |
| **发表示例** | Cao 2026 Fig.4E, Liu 2026 Fig.8E, Zhao 2026 Fig.6D |

## 6. 分子对接 3D 图

| 项目 | 说明 |
|------|------|
| **用途** | 展示化合物与靶点蛋白的结合模式 |
| **推荐软件** | PyMOL / Discovery Studio / ChimeraX |
| **显示内容** | 蛋白结构 (cartoon/surface 表示), 化合物 (stick 表示) |
| **关键标注** | 氢键 (虚线), 结合位点残基 (label), Binding Energy |
| **配色** | 蛋白=灰色/青色, 配体=绿色/品红, 氢键=黄色虚线 |
| **多图组织** | 小分子按 Binding Energy 排序排列 |
| **发表示例** | Cao 2026 Fig.5, Zhang 2026 Fig.6A-H |

## 7. 分子对接 2D 相互作用图

| 项目 | 说明 |
|------|------|
| **用途** | 详细展示化合物-蛋白的分子间相互作用 |
| **推荐软件** | LigPlot / PLIP / Discovery Studio |
| **显示内容** | 氢键 (绿色虚线), 疏水接触 (红色突刺), π-π 堆积 |
| **标注** | 残基名称+编号, 键长 (Å) |
| **发表示例** | Zhang 2026 Fig.6A-H (结合 3D 图和 2D 相互作用分析) |

## 8. 热图 (Heatmap)

| 项目 | 说明 |
|------|------|
| **用途** | 展示基因/蛋白/代谢物的差异表达谱 |
| **推荐软件** | R (pheatmap / ComplexHeatmap) / TBtools |
| **颜色方案** | 红绿渐变 (上调用红, 下调用绿) 或 蓝白红 |
| **行** | 基因/蛋白/代谢物 |
| **列** | 样本分组 |
| **聚类** | 行/列均进行层次聚类 (Euclidean distance) |
| **发表示例** | ijms-26-00930 Fig.2b |

## 9. 火山图 (Volcano Plot)

| 项目 | 说明 |
|------|------|
| **用途** | 展示差异表达分析结果 (fold change vs p-value) |
| **推荐软件** | R (ggplot2 / EnhancedVolcano) |
| **X 轴** | log2(Fold Change) |
| **Y 轴** | -log10(P-value) |
| **颜色** | 上调=红, 下调=蓝, 不显著=灰 |
| **阈值线** | 虚线标注 FC 和 P-value 的筛选阈值 |
| **标注** | Top 差异基因名称 |
| **发表示例** | ijms-26-00930 Fig.2c, Zhang 2026 Fig.3A-B |

## 10. 免疫浸润分析图

| 项目 | 说明 |
|------|------|
| **用途** | 展示肿瘤微环境中各免疫细胞类型的比例 |
| **推荐软件** | CIBERSORT / R (ggplot2 / ComplexHeatmap) |
| **堆叠柱状图** | 每列=一个样本, 颜色=不同免疫细胞类型 |
| **相关性热图** | 展示核心基因与免疫细胞丰度的相关性 |
| **发表示例** | ijms-26-00930 CIBERSORT 结果图 |

## 11. 分子动力学 (MD) 模拟图

| 项目 | 说明 |
|------|------|
| **RMSD 图** | 评估体系稳定性, X 轴=时间(ns), Y 轴=RMSD(nm) |
| **RMSF 图** | 评估残基柔性, X 轴=残基编号, Y 轴=RMSF(nm) |
| **Rg 图** | 评估蛋白紧凑性, X 轴=时间(ns), Y 轴=Rg(nm) |
| **MM-PBSA 图** | 结合自由能分解, 分项展示 (vdW, Electrostatic, GB, SA) |
| **互作频率** | 展示模拟期间关键氢键/疏水接触的占有率 |
| **推荐软件** | GROMACS + Grace (xvg→png) / VMD / PyMOL |
| **发表示例** | Zhang 2026 Fig.6I-M (MM-PBSA 结果) |

---

## 图表配色通用规范

- **中国股票涨跌配色** (如涉及): 涨=红, 跌=绿
- **富集分析**: 红色系表示高显著性, 蓝色系表示低显著性
- **热图**: 红色=高表达, 蓝色=低表达 (默认), 或绿色=低表达, 红色=高表达
- **通路图**: 按功能模块配色, 同一通路用统一色系
- **多组比较**: 对照组=灰色, 药物组=蓝色/绿色, 阳性对照组=红色
- **Cytoscape 网络**: 建议使用 Brewer 调色板 (Set1/Set2/Paired)

## 论文发表要求

- 分辨率 ≥ 300 dpi
- 字体大小 ≥ 8 pt
- 图像格式: TIFF (推荐) 或 EPS/PDF (矢量图)
- 颜色模式: CMYK (部分期刊要求)
- 图例清晰, 标注使用期刊要求的缩写
