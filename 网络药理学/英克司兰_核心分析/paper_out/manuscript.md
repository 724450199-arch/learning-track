# 英克司兰的生物学适配网络药理学分析：从 GalNAc-siRNA 实体到胆固醇代谢网络

*作者署名待定*  
2026-12-04

## 摘要

**目的** 构建适用于核酸类药物的生物学适配网络药理学流程，并以英克司兰为例，从药物实体、靶点网络到结构层面系统验证其作用链条。

**方法** 确认英克司兰的 GalNAc-siRNA 结构与已知靶点 PCSK9；以 Open Targets（每种疾病取前 200 位）联合 DisGeNET 获取疾病靶点；以 PCSK9 及其 STRING 一阶互作蛋白（置信度 >0.7）构成药物侧靶点并取交集。用 STRING 构建蛋白质-蛋白质相互作用（PPI）网络，以连接度、介数中心性、接近中心性筛选枢纽靶点；以 g:Profiler 完成 GO 与 KEGG 富集分析（P<0.05）。采用序列比对与双链热力学计算验证反义链与 PCSK9 mRNA 的互补性，并以 AutoDock Vina 对 GalNAc 与 ASGPR 碳水化合物识别域（CRD）进行分子对接。

**结果** 获得疾病靶点 2045 个、药物侧靶点 29 个、交集靶点 23 个；PPI 网络含 23 个节点、145 条边，枢纽靶点为 PCSK9（连接度 22）、LDLR（20）与 APOE（20）。富集分析共获 270 条显著条目，KEGG 以胆固醇代谢最显著（P = 4.16e-21，命中 12/20）。反义链 21 nt 核心与 PCSK9 mRNA 3' UTR 3531～3551 位完全互补（ΔG = -33.6 kcal/mol，Tm 62.3 ℃，GC 含量 38.1%）；GalNAc 与 ASGPR CRD 的最佳结合能为 -5.832 kcal/mol，与晶体 GAL 位点相距 2.93 Å，形成 13 个氢键。

**结论** 生物学适配流程可在核酸类药物上完整复现“实体—靶点—网络—结构”证据链，结果高度聚焦胆固醇代谢。全部结论来自公共数据库与计算模拟，尚需细胞与动物实验验证。

**关键词** 英克司兰；小干扰 RNA；网络药理学；分子对接；胆固醇代谢；PCSK9

parbigskip
noindent**Abstract**

**OBJECTIVE** To establish a biologically adapted network pharmacology workflow for nucleic-acid therapeutics and to validate it with inclisiran, tracing the evidence chain from drug entity through target network to structure.

**METHODS** The GalNAc-conjugated siRNA structure of inclisiran and its established target PCSK9 were confirmed. Disease targets were retrieved from Open Targets (top 200 per disease) and DisGeNET; drug-side targets comprised PCSK9 and its high-confidence first-order interactors in STRING (confidence >0.7); the two sets were intersected. A protein-protein interaction (PPI) network was built in STRING, and hubs were ranked by degree, betweenness and closeness. GO and KEGG enrichment were performed with g:Profiler (P<0.05). Sequence alignment and nearest-neighbour thermodynamics assessed complementarity between the antisense strand and PCSK9 mRNA. GalNAc was docked into the carbohydrate recognition domain (CRD) of ASGPR with AutoDock Vina.

**RESULTS** A total of 2045 disease targets, 29 drug-side targets and 23 intersecting targets were obtained. The PPI network contained 23 nodes and 145 edges, with PCSK9 (degree 22), LDLR (20) and APOE (20) as hubs. Enrichment yielded 270 significant terms; KEGG cholesterol metabolism was the most significant (P = 4.16e-21, 12/20). The 21-nt core of the antisense strand was fully complementary to positions 3531-3551 in the 3'-UTR of PCSK9 mRNA (Delta G = -33.6 kcal/mol; Tm 62.3 °C; GC content 38.1%). GalNAc bound the ASGPR CRD with a best affinity of -5.832 kcal/mol, 2.93 Å from the crystallographic GAL site, forming 13 hydrogen bonds.

**CONCLUSIONS** The biologically adapted workflow reproduces the full entity-target-network-structure chain for a nucleic-acid drug, with results converging on cholesterol metabolism. All findings derive from public databases and computational simulation and require experimental validation.

**KEYWORDS** inclisiran; small interfering RNA; network pharmacology; molecular docking; cholesterol metabolism; PCSK9

## 引言

低密度脂蛋白胆固醇（LDL-C）升高是动脉粥样硬化性心血管疾病的主要可控危险因素[1]。他汀类药物为一线降脂方案，但部分患者在他汀不耐受或最大耐受剂量下仍不能达标，存在明确的残余风险[2]。前蛋白转化酶枯草溶菌素 9（PCSK9）通过促进肝细胞表面低密度脂蛋白受体（LDLR）降解而升高 LDL-C，已成为继他汀之后的重要干预靶点[3]。

英克司兰是一种 GalNAc 偶联的小干扰 RNA（siRNA）。其反义链进入 RNA 诱导沉默复合物后催化切割 PCSK9 信使 RNA，减少 PCSK9 合成，进而增加 LDLR 再循环与肝脏 LDL 摄取。由于 GalNAc 配体与肝细胞去唾液酸糖蛋白受体（ASGPR）结合实现肝靶向[4]，该药维持期每年仅需皮下注射 2 次[5,6]。这种“核酸序列 + 糖配体 + 化学修饰”的结构，使其分子识别机制与经典小分子截然不同。

网络药理学已被广泛用于阐释多成分、多靶点药物的作用网络[7,8]，但其标准流程建立在中草药与小分子化合物之上：成分筛选依赖口服生物利用度与类药性规则，靶点预测依赖配体结构相似性，相互作用验证依赖小分子对接。将这一流程直接套用于核酸类药物，会在药物实体定义、靶点预测与结合验证三个环节产生系统性错配，导致此类药物的网络层面证据长期缺位。

本研究因此构建一套面向核酸类药物的生物学适配流程，并以英克司兰为验证对象，回答两个问题：其一，在不套用小分子假设的前提下，能否得到完整且可复现的靶点—网络证据链；其二，该证据链是否在结构层面得到独立支持。本研究为计算性整合分析，所报告的全部关联均需实验验证，不主张因果结论。

## 研究背景

核酸类药物的计算研究目前多集中在序列设计、化学修饰优化与临床试验终点，较少将其靶点、蛋白互作与通路富集整合为可复现的网络证据。已有的 siRNA 生物信息学工作多关注脱靶效应预测与杂交热力学，与网络药理学所关心的“靶点在疾病网络中的位置”属于不同层面，两者尚未形成连贯的分析链条。

在小分子与中药领域，网络药理学已形成相对固定的技术路线：成分数据库检索、口服生物利用度与类药性筛选、靶点预测、交集分析、PPI 网络与富集分析、分子对接验证。该路线在心血管药物研究中也已有应用，但其前提假设——药物以游离小分子形式经口服吸收并直接结合蛋白靶点——对核酸类药物并不成立。

因此，现有研究存在两处不足：一是缺少针对核酸类药物的流程适配规范，二是缺少将网络层面证据与结构层面证据在同一药物上串联的实例。本研究以英克司兰为例，尝试在同一分析框架内同时给出网络证据与结构证据，并明确二者的证据等级差异。

## 资料与方法

### 药物实体确认

英克司兰（LEQVIO）由三部分组成：21 nt 正义链与 23 nt 反义链构成的 siRNA 双链、经 L96 连接子偶联于正义链 3' 端的三价 GalNAc 配体，以及 2'-F、2'-OMe、少量 2'-脱氧与硫代磷酸骨架构成的化学修饰。与中药及小分子不同，其药物侧不存在可枚举的“成分群”，故本研究不进行口服生物利用度与类药性筛选。

### 靶点获取

药物侧靶点直接确认为 PCSK9，并补充 PCSK9 在 STRING 数据库中置信度 >0.7 的一阶互作蛋白[9]，合并去重后构成药物侧靶点集。疾病侧以高胆固醇血症、家族性高胆固醇血症、动脉粥样硬化与冠状动脉疾病为疾病端，Open Targets 每种疾病取前 200 位靶点[10]，并以 DisGeNET 基因集补充[11]，合并去重后构成疾病靶点集。两侧取交集得到共同靶点。

### 网络构建与拓扑分析

交集靶点导入 STRING 构建 PPI 网络，物种限定为 Homo sapiens，最低置信度设为 0.4[9]。以 Cytoscape 的 CytoNCA 插件计算连接度、介数中心性与接近中心性[12,13]，按连接度排序识别枢纽靶点。

### 富集分析

以 g:Profiler 对交集靶点开展 GO（生物过程、细胞组分、分子功能）与 KEGG 通路富集[14]，显著性阈值取 P<0.05，报告条目来源、命中基因数与输入基因数。

### 序列互补与杂交热力学

从 NCBI RefSeq 获取 PCSK9 mRNA 序列（NM_174936.4，3637 nt）[15]。将英克司兰反义链的 21 nt 互补核心与 mRNA 全长做序列比对，定位靶位点；以最近邻模型计算双链自由能（ΔG）、熔解温度（Tm）与 GC 含量[16]。

### 分子对接

选取 ASGPR 碳水化合物识别域晶体结构（PDB 5JPV，A 链）作为受体，GalNAc（配体代码 NGA）作为配体。对接盒以晶体中 GAL 位点为中心，尺寸 22 Å × 22 Å × 22 Å；采用 AutoDock Vina 1.2.5 执行对接[17]，exhaustiveness 设为 16，输出 9 个构象，随机种子固定为 42。以最佳构象的结合能评价结合潜力，并统计 4 Å 内的接触残基与氢键数目，同时计算最佳构象与晶体 GAL 位点的空间偏差。

### 统计与软件

序列处理、网络拓扑与对接结果汇总使用 Python 完成，富集分析由 g:Profiler 在线服务返回。全部阈值、版本与随机种子在分析前设定并完整报告，以保证结果可复现。

## 结果

### 药物侧与疾病侧靶点

疾病侧合并 Open Targets 与 DisGeNET 后共获得靶点 2045 个，药物侧（PCSK9 及其高置信度一阶互作蛋白）共 29 个，两者交集 23 个（图 1）。交集靶点覆盖 PCSK9、LDLR、APOE、APOB、HMGCR、CETP、NPC1L1、SORT1、SREBF2 与 ANGPTL3 等，集中于胆固醇合成、摄取、转运与清除环节。

### PPI 网络与拓扑特征

交集靶点构建的 PPI 网络包含 23 个节点、145 条边。按连接度排序的前 10 位靶点见表 1。其中 PCSK9 连接度最高（22），LDLR 与 APOE 均为 20，APOB 为 19，CETP 与 HMGCR 均为 18，APOA1 为 16。PCSK9、LDLR、APOE、APOB、CETP、HMGCR 与 APOA1 的接近中心性均不低于 0.78，共同构成网络的核心层（图 2）。

### 功能富集

GO 与 KEGG 富集共得到 270 条显著条目（P<0.05）。KEGG 通路以胆固醇代谢最为显著（P = 4.16e-21，命中 12/20），其后为脂肪消化与吸收（P = 1.55e-4，4/20）。GO 生物过程以胆固醇代谢过程（P = 6.45e-20，13/23）、胆固醇稳态（P = 7.14e-20，12/23）与固醇稳态居前（表 2）。富集条目来源集中于脂质代谢与转运（图 3）。药物-靶点-通路网络显示，上述枢纽靶点与胆固醇代谢、脂肪消化吸收及胆汁分泌等条目直接相连（图 4）。

### 反义链与 PCSK9 mRNA 的互补性

PCSK9 mRNA（NM_174936.4）全长为 3637 nt。英克司兰反义链长 23 nt，其 21 nt 互补核心与 mRNA 第 3531～3551 位完全互补，靶位点位于 3' 非翻译区（图 5）。双链自由能为 -33.6 kcal/mol，熔解温度 62.3 ℃，GC 含量 38.1%。

### GalNAc 与 ASGPR 的分子对接

对接输出 9 个构象，最佳结合能为 -5.832 kcal/mol（图 6）。最佳构象中心与晶体 GAL 位点相距 2.93 Å，落于 ASGPR 碳水化合物识别域（PDB 5JPV，A 链）的糖结合口袋（图 7）。4 Å 范围内的接触残基包括 GLU252、ASN264、ASP241、GLN239、HIS256、ASP266 与 TRP243，配体与受体之间共形成 13 个氢键。

**表 1. 交集靶点的网络拓扑参数（按连接度排序，前 10 位）**

| 靶点 | 连接度 | 介数中心性 | 接近中心性 |
| --- | --- | --- | --- |
| PCSK9 | 22 | 0.186 | 1.000 |
| LDLR | 20 | 0.057 | 0.917 |
| APOE | 20 | 0.057 | 0.917 |
| APOB | 19 | 0.036 | 0.880 |
| CETP | 18 | 0.024 | 0.846 |
| HMGCR | 18 | 0.024 | 0.846 |
| APOA1 | 16 | 0.035 | 0.786 |
| APOC3 | 15 | 0.006 | 0.759 |
| NPC1L1 | 14 | 0.008 | 0.733 |
| ANGPTL3 | 13 | 0.005 | 0.710 |

**表 2. GO 与 KEGG 富集分析前 10 位条目**

| 来源 | 条目 | 命中基因数 | 输入基因数 | P 值 |
| --- | --- | --- | --- | --- |
| KEGG | Cholesterol metabolism | 12 | 20 | 4.16e-21 |
| GO:BP | cholesterol metabolic process | 13 | 23 | 6.45e-20 |
| GO:BP | cholesterol homeostasis | 12 | 23 | 7.14e-20 |
| GO:BP | sterol homeostasis | 12 | 23 | 8.16e-20 |
| GO:BP | secondary alcohol metabolic process | 13 | 23 | 1.75e-19 |
| GO:BP | sterol metabolic process | 13 | 23 | 1.91e-19 |
| GO:BP | cholesterol transport | 12 | 23 | 1.99e-19 |
| GO:BP | sterol transport | 12 | 23 | 5.72e-19 |
| GO:BP | regulation of plasma lipoprotein particle levels | 11 | 23 | 1.78e-18 |
| GO:BP | lipid homeostasis | 12 | 23 | 1.03e-16 |

![图 1. 药物侧靶点与疾病靶点的交集](E:/learning-track/网络药理学/英克司兰_核心分析/figures/fig1_venn.png)

![图 2. 交集靶点的蛋白质-蛋白质相互作用网络](E:/learning-track/网络药理学/英克司兰_核心分析/figures/fig2_ppi.png)

![图 3. GO 与 KEGG 富集分析结果](E:/learning-track/网络药理学/英克司兰_核心分析/figures/fig3_enrichment.png)

![图 4. 药物-靶点-通路网络](E:/learning-track/网络药理学/英克司兰_核心分析/figures/fig4_dtp.png)

![图 5. 反义链与 PCSK9 mRNA 靶位点的互补配对](E:/learning-track/网络药理学/英克司兰_核心分析/figures/fig8_sirna_hybridization.png)

![图 6. GalNAc 与 ASGPR 对接的构象结合能分布](E:/learning-track/网络药理学/英克司兰_核心分析/figures/fig5_dock_affinity.png)

![图 7. GalNAc 在 ASGPR 碳水化合物识别域中的结合口袋](E:/learning-track/网络药理学/英克司兰_核心分析/figures/fig7_dock_pocket.png)

## 讨论

本研究在不套用小分子假设的前提下，为英克司兰建立了一条从药物实体到结构验证的完整证据链。疾病侧与药物侧靶点交集为 23 个，PPI 网络的枢纽节点为 PCSK9、LDLR 与 APOE，功能富集高度集中于胆固醇代谢，结构层面则显示反义链与 PCSK9 mRNA 靶位点完全互补、GalNAc 准确落入 ASGPR 的糖结合口袋。四个层面的结果指向同一方向，且彼此不依赖同一类证据。

网络拓扑与富集结果可以相互印证。PCSK9 在交集网络中连接度最高，并与 LDLR、APOB、APOE 同处核心层，对应“PCSK9 促进 LDLR 降解、肝脏摄取 LDL 减少、血浆 LDL-C 升高”这一主轴[3]；英克司兰减少 PCSK9 合成，理论上解除对该轴的抑制。KEGG 与 GO 两套正交注释体系均将最显著的条目指向胆固醇代谢与胆固醇稳态，说明该信号并非单一数据库的偶然富集。GalNAc–ASGPR 对接结果补充了组织选择性这一层：肝细胞高表达 ASGPR，三价 GalNAc 配体使药物主要分布于肝脏[4]，从而把“作用于哪个靶点”与“在哪个器官起作用”连接起来。

既往 siRNA 计算研究多关注脱靶效应预测与杂交热力学[16]，网络药理学研究则多用于中药与小分子化合物[8]，将两者纳入同一分析框架的报道仍少见。与依赖配体结构相似性推断靶点的做法不同，本研究以已知靶点及其互作组定义药物侧，避免了把核酸序列误当作小分子配体的风险；这也是本研究结果能与经典网络药理学研究直接比较、同时不引入不成立假设的原因。

从方法学角度看，本研究替换了经典流程中三处不适用于核酸药物的环节：以实体确认替代成分筛选，以已知靶点及其互作组替代配体相似性预测，以核酸杂交与糖–凝集素对接替代小分子–蛋白对接。替换之后，交集分析、PPI 拓扑、功能富集与网络可视化等核心产出得以保留，因此该流程可作为核酸类药物网络药理学分析的通用模板，而不限于英克司兰单一品种。

本研究存在若干局限。其一，全部证据来自公共数据库与计算模拟，未开展细胞或动物实验，所报告的关联不能作为因果结论。其二，疾病靶点集合受数据库收录范围与版本更新影响，可能存在假阴性。其三，PPI 网络反映的是数据库记录的物理或功能关联，不代表这些互作在同一肝组织中同时发生。其四，GalNAc 对接为刚性单体模拟，未包含 Ca^{2+}、配位水与三价多价效应，绝对结合能仅具参考价值。其五，siRNA 的脱靶效应以及化学修饰对沉默效率的影响未纳入网络层面分析。

后续工作可在人肝细胞模型中检测 PCSK9 沉默效率与细胞表面 LDLR 丰度，并以表面等离子共振或等温滴定量热法测定三价 GalNAc 与 ASGPR 的亲和力，从而将本文的计算证据推进为功能证据。

## 结论

本研究针对核酸类药物的结构特点，对经典网络药理学流程作了系统适配，并以英克司兰为例完成验证。适配后的流程在不引入小分子假设的前提下，给出了可复现的靶点—网络—结构证据：疾病侧与药物侧交集为 23 个靶点，网络枢纽为 PCSK9、LDLR 与 APOE，富集结果集中于胆固醇代谢；结构层面，反义链与 PCSK9 mRNA 靶位点完全互补，GalNAc 复现了 ASGPR 的天然糖结合模式。

上述结果支持将英克司兰的作用链条概括为“肝细胞 ASGPR 介导摄取—反义链沉默 PCSK9—LDLR 降解减少—血浆 LDL-C 下降”，并为后续实验验证提供了明确的候选节点与检测指标。需要强调的是，本研究为计算性整合分析，全部结论属假设生成性质，因果关系仍待体内外实验确认。

## 参考文献

1. Mach et al. 2019 ESC/EAS Guidelines for the management of dyslipidaemias: lipid modification to reduce cardiovascular risk. Eur Heart J. 2020;41(1):111-188. doi:10.1093/eurheartj/ehz455.
2. Cheeley et al. NLA scientific statement on statin intolerance: a new definition and key considerations for ASCVD risk reduction in the statin intolerant patient. J Clin Lipidol. 2022;16(4):361-375. doi:10.1016/j.jacl.2022.05.068.
3. Maxwell et al. Overexpression of PCSK9 accelerates the degradation of the LDLR in a post-endoplasmic reticulum compartment. Proc Natl Acad Sci U S A. 2005;102(6):2069-74. doi:10.1073/pnas.0409736102.
4. Nair et al. Multivalent N-acetylgalactosamine-conjugated siRNA localizes in hepatocytes and elicits robust RNAi-mediated gene silencing. J Am Chem Soc. 2014;136(49):16958-61. doi:10.1021/ja505986a.
5. Ray et al. Two Phase 3 Trials of Inclisiran in Patients with Elevated LDL Cholesterol. N Engl J Med. 2020;382(16):1507-1519. doi:10.1056/NEJMoa1912387.
6. Raal et al. Inclisiran for the Treatment of Heterozygous Familial Hypercholesterolemia. N Engl J Med. 2020;382(16):1520-1530. doi:10.1056/NEJMoa1913805.
7. Hopkins. Network pharmacology: the next paradigm in drug discovery. Nat Chem Biol. 2008;4(11):682-90. doi:10.1038/nchembio.118.
8. Li et al. Traditional Chinese medicine network pharmacology: theory, methodology and application. Chin J Nat Med. 2013;11(2):110-20. doi:10.1016/S1875-5364(13)60037-0.
9. Szklarczyk et al. The STRING database in 2023: protein-protein association networks and functional enrichment analyses for any sequenced genome of interest. Nucleic Acids Res. 2023;51(D1):D638-D646. doi:10.1093/nar/gkac1000.
10. Ochoa et al. The next-generation Open Targets Platform: reimagined, redesigned, rebuilt. Nucleic Acids Res. 2023;51(D1):D1353-D1359. doi:10.1093/nar/gkac1046.
11. Piñero et al. The DisGeNET knowledge platform for disease genomics: 2019 update. Nucleic Acids Res. 2020;48(D1):D845-D855. doi:10.1093/nar/gkz1021.
12. Shannon et al. Cytoscape: a software environment for integrated models of biomolecular interaction networks. Genome Res. 2003;13(11):2498-504. doi:10.1101/gr.1239303.
13. Tang et al. CytoNCA: a cytoscape plugin for centrality analysis and evaluation of protein interaction networks. Biosystems. 2015;127:67-72. doi:10.1016/j.biosystems.2014.11.005.
14. Raudvere et al. g:Profiler: a web server for functional enrichment analysis and conversions of gene lists (2019 update). Nucleic Acids Res. 2019;47(W1):W191-W198. doi:10.1093/nar/gkz369.
15. O'Leary et al. Reference sequence (RefSeq) database at NCBI: current status, taxonomic expansion, and functional annotation. Nucleic Acids Res. 2016;44(D1):D733-45. doi:10.1093/nar/gkv1189.
16. Lorenz et al. ViennaRNA Package 2.0. Algorithms Mol Biol. 2011;6:26. doi:10.1186/1748-7188-6-26.
17. Eberhardt et al. AutoDock Vina 1.2.0: New Docking Methods, Expanded Force Field, and Python Bindings. J Chem Inf Model. 2021;61(8):3891-3898. doi:10.1021/acs.jcim.1c00203.
