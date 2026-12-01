# 英克司兰 FAERS 信号挖掘方案（PT 标准化 + SOC 映射版）

> 目的：把现有 Python 管线的缺口（**未做 PT 标准化、未做 SOC 映射、去重仅按 caseid**）补齐。
> 方法来源：从 `WangLabCSU/faers`（R 包）与 `ltscomputingllc/faersdbstats`（Shell + PostgreSQL）提取，已 clone 到
> `C:\Users\yang\AppData\Local\Temp\opencode\faers_candidates\` 审查。
> 目标药：英克司兰（inclisiran / Leqvio）；数据：FAERS ASCII 季度包 7 表（DEMO/DRUG/REAC/OUTC/THER/RPSR/INDI）。

## 一、现状与缺口

| 环节 | 现有 Python 管线 | 缺口 |
|---|---|---|
| 药物识别 | `drugname.lower()` + `inclisiran\|leqvio` 正则 | 未映射 RxNorm/OMOP `drug_id`；品牌名/浓度写法易漏 |
| PT 处理 | `pt.strip().lower()` | 未做 MedDRA 标准 PT 归并（LLT→PT） |
| SOC | 无 | REAC 表本身无 SOC 字段，无法做 SOC 级信号 |
| 去重 | 按 `caseid`（缺失回退 `primaryid`） | 未按人口学键 + 药名/PT 组合去重 |
| 信号 | ROR/PRR/χ²(Yates)，0.5 校正 | 未采用 OMOP 标准概念层面的统计 |

## 二、方法一：WangLabCSU/faers（R 包，MedDRA 官方层级）

**核心能力**：`faers_standardize()` 用 MedDRA 词典把原始 PT 标准化，并挂上完整层级；`faers_phv_scan(.events="soc_name")` 直接做 SOC 级信号扫描。

### 2.1 标准流程（仓库 Quick Start 原文提取）

```r
library(faers)

# 1) 下载 + 解析（可指定年份和季度）
data <- faers(2023, c("q1", "q2"), dir = "./faers_data")

# 2) 标准化：必须提供解压后的 MedDRA 词典目录（该包示例为 26.1 版）
data_stand <- faers_standardize(data, meddra_path = "path/to/MedDRA")

# 3) 去重：必须在标准化之后做
data_dedup <- faers_dedup(data_stand)

# 4) 信号检测：目标药 vs 全库
results <- faers_phv_signal(
  faers_filter(data_dedup, .fn = ~ drugname == "inclisiran"),
  .full = data_dedup
)

# SOC 级信号（关键：把事件层级换成 soc_name）
soc_results <- faers_phv_scan(data_dedup, .events = "soc_name")
```

### 2.2 标准化后新增字段（`R/meddra.R` 提取）

| 字段 | 含义 |
|---|---|
| `meddra_hierarchy_idx` | 指向内部 MedDRA 层级表的索引 |
| `meddra_hierarchy_from` | 原始字段来源（`indi_pt` / `reac.pt`） |
| `meddra_code`、`meddra_pt` | 标准 PT 编码与名称 |
| 层级字段 | `llt_code/pt_code/hlt_code/hlgt_code/soc_code`，对应 `*_name`、`soc_abbrev`、`soc_whoart_code`、`pt_soc_code` |
| `primary_soc_fg` | `Y` = 主要 SOC（一个 PT 可归多个 SOC，分析时通常只取主要 SOC 避免重复计数） |

- 药名标准化另有 `athena_standardize_drug()`，走 OHDSI Athena 词表。
- 支持 DuckDB 后端，适合大季度数据。
- **硬前提**：用户自带 **MedDRA 26.1 授权词典**（解压目录），无词典则 `faers_standardize()` 无法运行。

## 三、方法二：ltscomputingllc/faersdbstats（OMOP CDM v5，免费词表路线）

**核心能力**：药名映射到 RxNorm 标准概念；MedDRA 概念经 `CONCEPT_ANCESTOR` 映射/层级展开；复合键去重后算 PRR/ROR + 95%CI。

### 3.1 标准化与映射（`reference_and_mapping_data/`、`drug_mapping/` 提取）

| 脚本 | 方法 |
|---|---|
| `map_all_drugname_to_rxnorm.sql` | 把每个唯一 `drugname`（含品牌名、非标准名）映射到 RxNorm 概念；用词根/括号成分/多成分排列等规则做字符串匹配 |
| `standardize_combined_drug_mapping.sql` | 用 `CONCEPT_ANCESTOR` 把非标准 RxNorm 概念 roll-up 到标准 **Ingredient** 或 **Clinical Drug Form**，作为信号统计的药品单位 |
| `create_meddra_snomed_mapping_table.sql` | `cdmv5.CONCEPT`(vocabulary_id='MedDRA') JOIN `concept_ancestor` → SNOMED `Clinical Finding` 后代；按 `min/max_levels_of_separation` 取最近的一个，生成 `meddra_snomed_mapping`，用于适应症/反应术语标准化 |
| `load_*.sql` | 7 张 ASCII 表 → `standard_case_drug` / `standard_case_indication` / `standard_case_outcome` 等 OMOP 风格表 |

> 同一份 OHDSI vocabulary 里 MedDRA 概念本身带 `CONCEPT_ANCESTOR` 层级，可直接抽出 PT→SOC（SOC 的 `concept_class_id='SOC'`），不必依赖授权 MedDRA 文件。

### 3.2 去重（`handle_duplicate_cases/derive_unique_all_case.sql` 提取）

1. 单一插补（single imputation）：同一 case 若某个关键人口学字段缺失、但同 case 另一条有值，用该字段最大值补齐；关键字段 = `age / event_dt / sex / reporter_country`。
2. 生成药品名列表 `drugname_list`（按 primaryid 聚合、大写、排序拼接）和反应 PT 列表 `reac_pt_list`。
3. `row_number() over (partition by event_dt, age, sex, reporter_country, drugname_list, reac_pt_list order by primaryid desc, database desc, fda_dt desc, i_f_code, isr desc)`，取 `row_num = 1` 为唯一病例。
4. LAERS 与 FAERS 统一到同一套逻辑（caseversion 默认 '0' 保证旧数据排在前面）。

### 3.3 信号统计（`standardized_output/derive_standard_drug_outcome_statistics.sql` 提取）

四格表：`A`=药物 P 且结局 R；`B`=药物 P 其他结局；`C`=其他药物且结局 R；`D`=其他药物其他结局。

```
PRR = [A/(A+B)] / [C/(C+D)]
ROR = (A/C) / (B/D)
PRR 95%CI = exp(ln(PRR) ± 1.96 × sqrt(1/A − 1/(A+B) + 1/C − 1/(C+D)))
ROR 95%CI = exp(ln(ROR) ± 1.96 × sqrt(1/A + 1/B + 1/C + 1/D))
```

方差公式来自 Altman《Practical Statistics for Medical Research》(1999) Ch.10.11 p.267；`C=0` 时结果置空，可人工赋高值提示信号。产出表：`standard_drug_outcome_contingency_table` → `standard_drug_outcome_statistics` → `standard_drug_outcome_drilldown`。

## 四、落地到我们管线的改造方案

### 路线 A（有 MedDRA 授权词典）——推荐，层级最完整

1. 直接用 R 包 `faers` 跑 2026Q3：`faers()` → `faers_standardize(..., meddra_path)` → `faers_dedup()`。
2. 导出标准化后的 `reac`（含 `meddra_pt / soc_code / soc_name / primary_soc_fg`）为 CSV。
3. 用 `primary_soc_fg='Y'` 过滤主要 SOC，按 `soc_name` 做 SOC 级 ROR/PRR，按 `meddra_pt` 重跑 PT 级信号，与现有 Python 结果交叉核对。
4. 药名可用 `athena_standardize_drug()` 得到 `drug_id`，替换正则匹配。

### 路线 B（只有 OHDSI vocabulary）——免费可行

1. 从 OHDSI Athena 下载 `CONCEPT.csv`、`CONCEPT_SYNONYM.csv`、`CONCEPT_ANCESTOR.csv`，放到 `FAERS-data-toolkit/Norm/`（目前该目录只有 `readme.txt`）。
2. 修 `faersDrugNormalize.py` / `faersReactionNormalize.py` 的 pandas 2.x 兼容（`error_bad_lines=False` → `on_bad_lines='skip'`），跑出 `drug_id` / `pt_id`。
3. 用 `CONCEPT_ANCESTOR` 从 MedDRA 概念抽 PT→SOC（`concept_class_id='SOC'`），给合并宽表加 `soc_code / soc_name` 列。
4. 重跑 `ror_inclisiran.py`，增加 `--by soc` 输出；`case_context.py` 的严重结局/报告人/适应症按 SOC 再汇总一次。

### 共性改造（无论哪条路线）

- **去重升级**：把 `ror_inclisiran.py` 的 `caseid` 去重升级为 faersdbstats 的复合键去重（人口学键 + 药名列表 + PT 列表 + 最新 primaryid），并做敏感性分析对比两种去重结果。
- **统计口径**：保留现有 χ²(Yates) + 0.5 校正，同时补上 faersdbstats 的 PRR/ROR 95%CI 公式，明确 `C=0` 的处理。
- **版本记录**：记录 MedDRA 版本（26.1）、OHDSI vocabulary 版本、查询日期。

## 五、预期产出

| 产出 | 说明 |
|---|---|
| `drugNorm.csv` / `drugReacNorm.csv` | 标准化药名/PT（含 `drug_id`、`pt_id`） |
| `soc_mapping.csv` | `pt` → `soc_code / soc_name / primary_soc_fg` |
| `inclisiran_soc_signal_2026Q3.xlsx` | SOC 级四格表 + ROR/PRR + 95%CI |
| `inclisiran_ror_2026Q3.xlsx` | PT 级信号（用标准 PT 重算） |
| 方法学说明 | 去重规则、CI 公式、MedDRA/词表版本、局限性 |

## 六、注意事项

1. **MedDRA 是授权词典**：R 包本身免费，但词典需用户自行取得；OHDSI vocabulary 免费但 MedDRA 子词表的使用同样受许可约束，正式发表前确认授权。
2. **一个 PT 可属多个 SOC**：默认按 `primary_soc_fg='Y'` 取主要 SOC，避免重复计数；如做全 SOC 敏感性分析需注明多重归属。
3. **报告比例失衡 ≠ 发生率/因果**：FAERS 有漏报、重复报告、刺激报告等固有偏倚；信号需结合说明书、文献与真实世界数据解释。
4. **版本可重复**：MedDRA/OHDSI 版本、数据季度、去重规则必须写入报告。

---

参考实现（本地审查副本）：
- `C:\Users\yang\AppData\Local\Temp\opencode\faers_candidates\faers`（R 包；`R/meddra.R`、`R/athena.R`、`inst/script/example.R`）
- `C:\Users\yang\AppData\Local\Temp\opencode\faers_candidates\faersdbstats`（SQL；`drug_mapping/`、`reference_and_mapping_data/`、`handle_duplicate_cases/`、`standardized_output/`）
