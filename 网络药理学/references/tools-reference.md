# 网络药理学工具数据库速查表

## 化合物数据库

| 工具/数据库 | URL | 用途 | 筛选参数 | 文献使用频率 |
|------------|-----|------|---------|-------------|
| **TCMSP** | https://old.tcmspe.com/tcmsp.php | 中药活性成分及靶点查询 | OB≥30%, DL≥0.18 | ⭐⭐⭐⭐⭐ |
| **BATMAN-TCM** | http://bionet.ncpsb.org.cn/batman-tcm/ | 中药成分-靶点预测 | Score≥20, P≤0.05 | ⭐⭐ |
| **PubChem** | https://pubchem.ncbi.nlm.nih.gov/ | 化合物结构、SMILES | - | ⭐⭐⭐⭐ |
| **HERB** | http://herb.ac.cn/ | 本草组鉴数据库 | - | ⭐ |
| **ETCM** | http://www.tcmip.cn/ETCM/ | 中药系统药理学 | - | ⭐ |
| **TCM@Taiwan** | https://tcm.cmu.edu.tw/ | 台湾中药资料库 | - | ⭐ |

## ADME 预测

| 工具 | URL | 用途 | 筛选标准 |
|-----|-----|------|---------|
| **SwissADME** | http://www.swissadme.ch/ | 药代动力学预测 | Lipinski 五规则: MW≤500, MLOGP≤4.15, HBA≤10, HBD≤5 |
| **ADMETlab** | https://admetmesh.scbdd.com/ | ADMET 综合预测 | - |

## 靶点预测

| 工具 | URL | 输入格式 | 输出筛选 |
|-----|-----|---------|---------|
| **SwissTargetPrediction** | http://www.swisstargetprediction.ch/ | SMILES | Probability > 0 (或 ≥0.1) |
| **PharmMapper** | http://www.lilab-ecust.cn/pharmmapper/ | 化合物 SDF/结构 | Fit Score 排名 |
| **STITCH** | http://stitch.embl.de/ | 化合物/靶点名称 | confidence score |

## 疾病靶点数据库

| 数据库 | URL | 评分字段 | 过滤建议 |
|--------|-----|---------|---------|
| **GeneCards** | https://www.genecards.org/ | Relevance Score | 取 > 中位数 或 Top 10% |
| **OMIM** | https://omim.org/ | - | 直接检索 |
| **DisGeNET** | https://www.disgenet.org/ | GDA Score | Score ≥ 0.1 |
| **TTD** | https://db.idrblab.net/ttd/ | - | 治疗性靶点 |
| **DrugBank** | https://go.drugbank.com/ | - | 已知药物靶点 |
| **BurgBank** | - | - | 检索卒中/精神类疾病 |

## PPI 网络与可视化

| 工具 | URL | 版本 | 关键参数 |
|-----|-----|------|---------|
| **STRING** | https://cn.string-db.org/ | v11.5 / v12.0 | species: Homo sapiens, confidence>0.4 |
| **Cytoscape** | https://cytoscape.org/ | 3.10.0 / 3.10.3 | NetworkAnalyzer 插件 |
| **cytoHubba** | Cytoscape App Store 安装 | - | 算法: MCC, Degree, Betweenness |
| **MCODE** | Cytoscape App Store 安装 | - | 模块聚类 |

## 富集分析

| 工具 | URL | 分析内容 | 特点 |
|-----|-----|---------|------|
| **DAVID** | https://david.ncifcrf.gov/ | GO (BP/CC/MF) + KEGG | 经典工具，数据库版本需注明 |
| **Metascape** | https://metascape.org/ | GO, KEGG, Reactome | 一站式，可视化友好 |
| **clusterProfiler (R)** | Bioconductor 包 | GO, KEGG, GSEA | 可定制性强，发表级图表 |

## 分子对接

| 工具 | 开源/商业 | 评分标准 | 可视化 |
|-----|-----------|---------|--------|
| **AutoDock Vina** | 开源 (免费) | Binding Energy < -5 (较好) / -7 (优秀) kcal/mol | PyMOL / Discovery Studio |
| **MOE** | 商业 | S Score | MOE 内置 |
| **SwissDock** | 在线服务 (免费) | Full Fitness | SwissDock 网页 |
| **Discovery Studio** | 商业 | CDOCKER Energy | Discovery Studio |
| **PyMOL** | 开源/商业 | - | 分子可视化 |

## 分子动力学

| 工具 | 开源/商业 | 推荐力场 | 水模型 | 核心分析 |
|-----|-----------|---------|--------|---------|
| **GROMACS** | 开源 (免费) | AMBER99SB-ILDN / CHARMM36 | TIP3P / SPC/E | RMSD, RMSF, Rg, H-bond, MM-PBSA |
| **AMBER** | 商业 | ff14SB / ff19SB | TIP3P, OPC | MM-GBSA, MM-PBSA |
| **NAMD** | 免费学术 | CHARMM | TIP3P | SMD, ABF |

## 组学分析

| 类型 | 工具 | 用途 |
|------|------|------|
| **转录组** | DESeq2 (R) / limma (R) | 差异表达基因分析 |
| **蛋白质组** | MaxQuant / iProteome | 蛋白质鉴定与定量 |
| **代谢组** | XCMS / MZmine / Compound Discoverer | 代谢物鉴定与定量 |
| **微生物组** | mothur / QIIME2 | 16S rRNA 序列分析 |
| **单细胞** | Scanpy (Python) / Seurat (R) | 单细胞转录组分析 |
| **共表达** | WGCNA (R) | 加权基因共表达网络 |
| **免疫浸润** | CIBERSORT / ESTIMATE / xCell | 肿瘤免疫微环境分析 |

## 机器学习

| 算法 | R 包 | Python 库 | 用途 |
|------|------|----------|------|
| **LASSO 回归** | glmnet | scikit-learn (LassoCV) | 特征筛选 |
| **SVM-RFE** | e1071 + caret | scikit-learn (RFECV+SVC) | 特征筛选 |
| **Random Forest** | randomForest | scikit-learn (RandomForestClassifier) | 特征重要性 |

## 在线作图平台

| 工具 | URL | 图表类型 |
|------|-----|---------|
| **bioinformatics.com.cn** | https://www.bioinformatics.com.cn/ | Venn, 热图, 气泡图, 火山图 |
| **Venny 2.1** | https://bioinfogp.cnb.csic.es/tools/venny/ | 韦恩图 |
| **SRplot** | https://www.bioinformatics.com.cn/srplot | 在线富集分析可视化 |
| **ImageGP** | https://www.bic.ac.cn/ImageGP/ | PCA, 热图, 火山图 |
