# 黄葵胶囊治疗糖尿病肾病的网络药理学机制研究（示例骨架）

> 日期：2026-12-05｜药物：黄葵胶囊（黄蜀葵花醇提物）｜疾病：糖尿病肾病  
> 模式：TCM_formula_single_herb｜范围：主分析 DN；CKD/CGN 作补充（方案默认）  
> 说明：示例占位：所有数值/靶点/通路均为 TBD，不是真实分析结果

---

## 摘要
**目的**：基于网络药理学（含分子动力学与多组学整合）探讨 黄葵胶囊（黄蜀葵花醇提物） 治疗 糖尿病肾病 的潜在作用机制。  
**方法**：按阶段 0–9 执行成分筛选、靶点预测、疾病靶点收集、交集与 PPI、富集分析、分子对接、分子动力学模拟、多组学整合。  
**结果**：活性成分 【待补】 个；药物靶点 【待补】 个；疾病靶点 【待补】 个；交集靶点 【待补】 个；PPI 节点 【待补】 / 边 【待补】。核心靶点与关键通路见正文。  
**结论**：TBD：请在真实分析完成后填写，不得使用占位值发表。

**关键词**：黄葵胶囊（黄蜀葵花醇提物）；糖尿病肾病；网络药理学；分子对接；分子动力学；多组学

---

## 1. 引言
糖尿病肾病 的临床负担与未满足需求：【待补】。  
黄葵胶囊（黄蜀葵花醇提物） 的临床应用与已报道药理作用：【待补】。  
本研究目的：通过网络药理学系统预测其潜在活性成分、核心靶点与通路，并用对接/MD/多组学提供计算层面的支持，为后续实验验证提供线索。

## 2. 材料与方法

### 2.1 数据来源与版本
| 数据库/工具 | URL | 版本/说明 | 查询日期 |
|---|---|---|---|
| TCMSP | https://old.tcmspe.com/tcmsp.php | old site | 【待补】 |
| SwissADME | http://www.swissadme.ch/ | 【待补】 | 【待补】 |
| SwissTargetPrediction | http://www.swisstargetprediction.ch/ | 【待补】 | 【待补】 |
| GeneCards | https://www.genecards.org/ | 【待补】 | 【待补】 |
| OMIM | https://omim.org/ | 【待补】 | 【待补】 |
| DisGeNET | https://www.disgenet.org/ | 【待补】 | 【待补】 |
| STRING | https://string-db.org/ | v12.0 | 【待补】 |
| Metascape_or_clusterProfiler | 【待补】 | 【待补】 | 【待补】 |
| PDB_or_AlphaFold | 【待补】 | 【待补】 | 【待补】 |
| GEO | https://www.ncbi.nlm.nih.gov/geo/ | 【待补】 | 【待补】 |

### 2.2 活性成分筛选（阶段 0–1）
- 成分来源：TCMSP / 文献 UPLC-MS / 对照品（以实际记录为准）。
- 筛选：OB≥30%、DL≥0.18（必要时放宽并注明）；SwissADME Lipinski；口服制剂补充 GI absorption 评估。
- 口服苷/苷元平行：A 全成分 = Hyperoside, Isoquercitrin, Rutin, Quercetin, Myricetin, Hibifolin, TBD；B 暴露成分 = Quercetin (aglycone), Myricetin (aglycone), TBD。
- 备注：口服中成药：输出 A 全成分 + B 高置信暴露成分；苷与苷元平行分析

### 2.3 药物靶点预测（阶段 2）
- 方法：SwissTargetPrediction (SMILES input, Probability>0; sensitivity at >=0.1)
- 结果：药物靶点 【待补】 个。

### 2.4 疾病靶点收集（阶段 3）
- 检索词：diabetic nephropathy, chronic kidney disease, proteinuria
- 合并去重后疾病靶点：【待补】 个。

### 2.5 交集与 PPI（阶段 4–5）
- 交集靶点：【待补】 个；基因：TBD
- STRING 置信度：0.4 (default, sensitivity 0.7)；节点 【待补】，边 【待补】。

**表 1. PPI 核心靶点（Top）**
| 基因 | Degree | Betweenness | Closeness |
|---|---|---|---|
| 【待补】 | 【待补】 | 【待补】 | 【待补】 |

### 2.6 GO/KEGG 富集（阶段 6）
- GO-BP：TBD
- GO-CC：TBD
- GO-MF：TBD

**表 2. KEGG 通路（Top）**
| 通路 | P.adjust | 基因 |
|---|---|---|
| 【待补】 | 【待补】 | 【待补】 |

### 2.7 分子对接（阶段 7）
- 软件：AutoDock Vina 1.2.x；参数：{'exhaustiveness': '16-32', 'num_modes': '9-20', 'seed': 'fixed'}
- 备注：Flavonoid glycosides reported separately; binding score is not IC50.

**表 3. 分子对接结果（Top）**
| 靶点 | PDB | 配体 | 结合能(kcal/mol) | 关键残基 |
|---|---|---|---|---|
| 【待补】 | 【待补】 | 【待补】 | 【待补】 | 【待补】 |

### 2.8 分子动力学模拟（阶段 8）
- 体系：TBD (3-5 complexes, aglycones prioritized)
- 力场/水模型：AMBER99SB-ILDN + GAFF2 (AM1-BCC/RESP) + TIP3P
- 时长/重复：100 ns × 3
- 指标：RMSD, RMSF, Rg, H-bond occupancy, MM-PBSA (last 20 ns)

### 2.9 多组学整合（阶段 9）
- 转录组：GSE96804 (DN glomeruli)；阈值 |log2FC|>1 & adj.P<0.05；DEG 数 【待补】
- WGCNA：【待补】
- 机器学习：LASSO, SVM-RFE, Random Forest；核心基因 TBD
- 免疫浸润：CIBERSORT/ssGSEA；结果 【待补】
- 单细胞定位：GSE131882 / KPMP；结果 【待补】

## 3. 结果
### 3.1 活性成分与靶点
（此处插入成分表/靶点表；数据文件：example/compounds.csv）

### 3.2 交集靶点与 PPI 网络
（此处插入韦恩图、PPI 网络图；交集表：example/targets_intersection.csv）

### 3.3 富集分析
（此处插入 GO/KEGG 气泡图与条形图；富集表：example/enrichment.csv）

### 3.4 分子对接
（此处插入结合能热图/2D-3D 相互作用图；对接表：example/docking.csv）

### 3.5 分子动力学
（此处插入 RMSD/RMSF/Rg/氢键/MM-PBSA 图）  
结果摘要：【待补】

### 3.6 多组学整合
（此处插入火山图、WGCNA 模块-性状热图、ROC、免疫浸润图、单细胞 UMAP/小提琴图）

## 4. 讨论
- 核心发现：TBD：请在真实分析完成后填写，不得使用占位值发表。
- 机制解释（与文献对照）：【待补】
- 与已报道药理作用的一致性/差异：【待补】
- 临床转化意义：【待补】

## 5. 局限性
- 数据库覆盖与假阳性（TCMSP/SwissTargetPrediction）
- 体外成分表不等于体内暴露（口服苷类需苷/苷元平行）
- 对接/MD 为计算预测，不等同抑制活性；黄酮苷打分可靠性需单独讨论
- 公共组学样本量与批次效应
- 所有结论需湿实验验证

## 6. 结论
TBD：请在真实分析完成后填写，不得使用占位值发表。

## 数据与代码可得性
- 原始数据：`raw/`（【待补】）
- 处理后数据：`data/`（【待补】）
- 脚本：`scripts/`（【待补】）

## 参考文献
1. 【待补】
