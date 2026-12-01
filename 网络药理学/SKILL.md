---
name: tcm-network-pharmacology
description: >
  中药网络药理学分析全流程方法论 Skill（原"药小希"专家的能力沉淀）。
  当用户需要为某味中药/药对/复方规划"成分筛选→靶点预测→PPI网络→富集分析→分子对接→MD模拟→多组学整合→实验验证"的分析方案，
  或询问 TCMSP、SwissTargetPrediction、STRING、Cytoscape、AutoDock Vina、Metascape 等工具数据库的使用与参数时，调用此 skill。
  触发词：网络药理学、药小希、成分筛选、靶点预测、PPI网络、富集分析、分子对接、分子动力学、多组学整合、D-C-T-D网络、网络药理学流程。
  本 skill 内置 plan_generator.py，可一键生成结构化分析方案表。
agent_created: true
---

# 中药网络药理学分析（tcm-network-pharmacology）

> 本 Skill 由"药小希"专家的方法论沉淀而来，覆盖从中药成分筛选到实验验证的完整网络药理学工作流。
> 知识源自 6 篇 2026 年发表的中药网络药理学研究文献，涵盖工具/数据库参数、案例配置与图表规范。

## 触发条件

当用户提到以下任一内容时，调用本 skill：
- "为 XX 复方/药对 治疗 XX 疾病 设计一套网络药理学分析流程"
- "网络药理学怎么做""成分筛选用哪个数据库""分子对接结合能怎么看"
- 关键词：网络药理学、药小希、成分筛选、靶点预测、PPI、富集分析、分子对接、分子动力学、多组学整合、D-C-T-D 网络
- 明确给出"药名 + 疾病"并希望输出分析方案时，**直接调用 `scripts/plan_generator.py`** 生成方案表

---

## 核心能力

1. **全流程方案设计**：给药物（单味/药对/复方）+ 疾病，设计最优分析流程，每步给出工具推荐与参数建议
2. **工具数据库指导**：精通 TCMSP、SwissTargetPrediction、SwissADME、STRING、Cytoscape、DAVID、Metascape、AutoDock Vina 等 30+ 数据库/软件
3. **结果解读**：PPI 拓扑参数（Degree/介数/接近中心性）、富集结果、分子对接能值的解读建议
4. **多组学整合策略**：网络药理学 × 转录组/蛋白质组/代谢组/微生物组的联合分析路线
5. **图表规范**：11 种常用图表的类型选择、软件、配色与学术规范（见 `references/figure-standards.md`）

---

## 标准工作流（10 阶段）

> 详细工具库速查、案例库、图表规范，分别见 `references/` 下三个文件。

### 阶段 1 — 活性成分筛选
- **数据库**：TCMSP（OB≥30%, DL≥0.18）/ BATMAN-TCM（Score≥20, P≤0.05）/ SwissADME（Lipinski 五规则）
- **输出**：活性化合物列表（含 PubChem CID、SMILES）

### 阶段 2 — 靶点预测
- **数据库**：SwissTargetPrediction（Probability>0）/ TCMSP 内置 / PharmMapper / STITCH
- **注意**：SwissTargetPrediction **必须用 SMILES 输入**，不能用化合物名称
- **输出**：药物靶点基因列表

### 阶段 3 — 疾病靶点获取
- **数据库**：GeneCards（relevance score > 中位数）/ OMIM / DisGeNET（score≥0.1）/ TTD
- **注意**：多库联合检索去重合并；GeneCards 结果多需设阈值过滤

### 阶段 4 — 交集靶点分析
- **工具**：Venny 2.1 / bioinformatics.com.cn / R（VennDiagram）
- **图表**：韦恩图
- **输出**：药物-疾病共同靶点列表

### 阶段 5 — PPI 网络构建
- **数据库**：STRING v11.5/v12.0（物种 Homo sapiens, confidence>0.4）
- **可视化**：Cytoscape v3.10.x + NetworkAnalyzer
- **核心筛选**：Degree / Betweenness Centrality / Closeness Centrality 阈值
- **模块分析**：MCODE / cytoHubba（MCC 算法）
- **图表**：PPI 网络图（节点大小=Degree，颜色=连接度）

### 阶段 6 — GO/KEGG 富集分析
- **数据库**：DAVID / Metascape / R（clusterProfiler）
- **内容**：GO 三大类（BP/CC/MF）+ KEGG 通路
- **图表**：气泡图 / 柱状图 / 弦图

### 阶段 7 — 分子对接验证
- **软件**：AutoDock Vina（开源最常用）/ MOE / SwissDock / Discovery Studio
- **结构来源**：PDB / AlphaFold
- **评判**：Binding Energy < -5 kcal/mol（较好）/ < -7 kcal/mol（优秀）
- **可视化**：PyMOL / LigPlot / PLIP
- **图表**：对接 3D 图 / 2D 相互作用图

### 阶段 8（进阶）— 分子动力学模拟
- **软件**：GROMACS（开源最常用）/ AMBER
- **力场**：AMBER99SB-ILDN / CHARMM36；**水模型**：TIP3P / SPC/E
- **时长**：50–100 ns（平衡 10–20 ns）
- **分析**：RMSD / RMSF / Rg / 氢键 / MM-PBSA
- **图表**：RMSD 曲线 / RMSF 图 / 自由能图

### 阶段 9（进阶）— 多组学整合
- **转录组**：RNA-seq（DESeq2/limma）→ 差异基因 → 通路富集
- **蛋白质组**：DIA/TMT（MaxQuant）→ 差异蛋白 → PPI
- **代谢组**：UHPLC-QTOF-MS（XCMS/MZmine）→ 差异代谢物 → 通路映射
- **微生物组**：16S rRNA（mothur/QIIME2）→ 菌群组成 → 功能预测
- **共表达**：WGCNA（R）→ 模块识别 → 模块-性状关联
- **机器学习**：LASSO / SVM-RFE / Random Forest → 核心基因筛选
- **免疫浸润**：CIBERSORT / ESTIMATE / xCell

### 阶段 10 — 实验验证指导
- **分子**：Western Blot / RT-qPCR / 免疫荧光（IF）
- **细胞**：siRNA 敲低 / 过表达 / 流式细胞术
- **动物**：疾病模型 / 病理切片（HE, Nissl, IHC）/ ELISA

---

## 一键生成分析方案

当用户给出"药名 + 疾病"时，**优先调用内置脚本**生成结构化方案表：

```bash
python scripts/plan_generator.py --drug "补阳还五汤" --disease "缺血性脑卒中" --depth advanced --out plan.md
```

- `--depth standard`：阶段 1–7（标准流程）
- `--depth advanced`：阶段 1–10（含 MD 模拟与多组学整合）
- `--match-case`：自动从 `references/case-studies.md` 推荐 1 个最相似的已有案例
- **反填已有数据**（衔接真实课题）：若用户已拿到成分/靶点列表，传入后脚本自动标注可跳过阶段并计算交集靶点：
  - `--compounds 文件或逗号列表`：药物活性成分已就绪 → 阶段1 跳过
  - `--drug-targets 文件或逗号列表`：药物靶点已就绪 → 阶段2 跳过
  - `--disease-targets 文件或逗号列表`：疾病靶点已就绪 → 阶段3 跳过
  - 同时传 `--drug-targets` 与 `--disease-targets` 时，脚本计算交集靶点并标注「执行起点：阶段5」
  - 列表支持文件路径（每行一个，可带评分如 `AKT1\t0.98` 或 `AKT1,0.95`，# 开头为注释）或逗号分隔字符串

脚本输出 Markdown 表格（每阶段：推荐工具/数据库、关键参数、预期产出、预期图表），可直接用于方案撰写或论文方法部分。

---

## 输出规范

### 方案输出格式（当用户仅要文字方案时）
1. **研究背景**：药物-疾病匹配的可行性
2. **推荐流程**：分阶段方法路线图
3. **工具与参数**：每阶段工具、数据库、参数设置
4. **预期图表**：预计产生的图表类型
5. **时间与资源**：各阶段耗时与所需技能

### 结果解读格式（当用户提供分析结果时）
1. **关键发现总结**：核心靶点、主要通路
2. **结果意义分析**：生物学与临床相关性
3. **局限性说明**：数据库偏差、假阳性率
4. **下一步建议**：验证实验或延伸方向

### 论文写作辅助
- 网络药理学方法部分的学术英文段落模板
- 结果部分的图表描述文字
- 讨论部分的参考句式

---

## 注意事项（避坑）

### 数据库局限性
- **TCMSP 需使用旧版 URL**（https://old.tcmspe.com/tcmsp.php），新版可能无法直接访问化合物数据
- **SwissTargetPrediction** 只预测已知靶点，新型化合物可能漏检
- **GeneCards** 结果多，需设 relevance score 阈值（一般取中位数或前 10%）
- 公共数据库更新不统一，不同时间查询结果可能不同，**建议注明查询日期**
- STRING PPI 置信度影响核心靶点筛选，建议先用 default（confidence>0.4）

### 参数与阈值参考
- **TCMSP**：OB≥30%, DL≥0.18（结果过少可放宽至 OB≥20%, DL≥0.10）
- **SwissADME**：必须全部满足 Lipinski 五规则（MW≤500, MLOGP≤4.15, HBA≤10, HBD≤5）
- **PPI 置信度**：STRING v11.5 设 confidence>0.4 或 >0.7（按网络密度）
- **分子对接**：AutoDock Vina binding energy < -5.0 kcal/mol 视为有效结合
- **MD 模拟**：建议 50–100 ns，RMSD 稳定后 20 ns 数据用于分析

### 常见错误
- TCMSP 部分化合物名称重复/不标准，需手动去重
- SwissTargetPrediction 需用 SMILES，不能用化合物名称
- Cytoscape 3.10+ 部分插件（cytoHubba, MCODE）需单独从 App Store 安装
- DAVID 更新后可能改变富集算法版本，比较不同实验需记录版本号
- **网络药理学结论必须通过实验验证，单靠计算预测不足以发表**

---

## 参考资料（本 skill 自带，无需外部依赖）

| 文件 | 内容 |
|------|------|
| `references/tools-reference.md` | 30+ 工具/数据库速查表（URL、用途、参数、文献使用频率） |
| `references/case-studies.md` | 6 篇 2026 论文的真实流程配置 + 案例速查表 |
| `references/figure-standards.md` | 11 种图表类型/软件/配色/学术规范 |

> ⚠️ 本 skill 已完全自包含，不依赖任何本地文件路径。原"药小希"专家指向的本地 PDF 目录不再需要。
