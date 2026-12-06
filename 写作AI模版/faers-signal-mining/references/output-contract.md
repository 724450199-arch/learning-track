# 出口契约：results_faers.json

> 这是挖掘与写作之间**唯一**的交接物。写作引擎只读这个文件，不读 xlsx，也不读脚本输出。
> 生成者：`scripts/export_results.py`；消费者：`写作AI模版/writing_engine/engine.py`。

## 一、顶层结构

```json
{
  "_instructions": ["..."],
  "meta":    { "title": "...", "author": "...", "date": "...", "drug": "...",
               "condition": "...", "data_source": "...", "period": "..." },
  "numbers": { "...": 0, "pt": { "...": {} }, "soc": { "...": {} } },
  "tables":  [ { "path": "...", "caption": "...", "max_rows": 40 } ],
  "figures": [ { "path": "...", "caption": "..." } ]
}
```

`sections_dir` 不在此文件内：出稿时由写作步骤指定，避免把版面路径写死在数据文件里。

## 二、meta

| 字段 | 类型 | 说明 | 来源 |
|---|---|---|---|
| title | str | 默认标题，可改 | `--drug` / `--tag` |
| author | str | 占位，投稿前必须替换 | `--author` |
| date | str | 生成日期 | 系统时间 |
| drug | str | 英文药名 | `--drug`（英文名） |
| condition | str | 适应症 | `--condition` |
| data_source | str | 数据来源表述 | 固定为 FAERS + 区间 |
| period | str | 季度区间 | `--tag` |

## 三、numbers

**规则：正文出现的每个数值都必须在这里**，否则 `validate.py` 报 `number not found in results`。反之，这里有的数值正文可以不用。

### 3.1 标量

| 键 | 含义 | 来源 |
|---|---|---|
| period_quarters | 季度数 | `--tag` 解析 |
| reports_drug | 目标药报告数 | cohort |
| reports_comparator | 对照（其他药）报告数 | report − drug |
| reports_total | 全库报告数 | report |
| pt_reported | 进入 PT 表的 PT 数（a ≥ min-a） | pt_signals |
| ror_signals_pt | ROR 信号 PT 数 | pt_signals |
| prr_signals_pt | PRR 信号 PT 数 | pt_signals |
| bcpnn_signals_pt | BCPNN 信号 PT 数 | pt_signals |
| composite_signals_pt | ROR∧BCPNN 信号数 | pt_signals |
| strong_signals_pt | 强信号数（a≥10、ROR≥2、q<0.05） | pt_signals |
| soc_total | SOC 数 | soc_signals |
| soc_ror_signals | SOC 层 ROR 信号数 | soc_signals |
| soc_bcpnn_signals | SOC 层 BCPNN 信号数 | soc_signals |
| serious_reports / serious_pct | 严重报告数与占比 | demographics |
| age_known / age_median / age_q1 / age_q3 | 年龄可算数与分位数 | demographics |
| drug_records | 药物记录条数（report × drug_seq） | tto |
| tto_calculable | 可算 TTO 条数 | tto |
| tto_median_days / tto_q1_days / tto_q3_days / tto_max_days | TTO 分位数 | tto |
| duration_records | 有疗程记录的条数 | tto |
| rpsr_reports | 有报告人类型记录的报告数 | case_context |
| indication_recorded / indication_missing | INDI 有无记录的报告数 | case_context |
| unique_pt_faers | 全库 PT 数 | soc coverage |
| pt_matched_by_name / pt_matched_by_llt / pt_unmatched | SOC 映射覆盖 | soc coverage |
| female / male / sex_unknown / sex_missing（+ `_pct`） | 性别构成 | demographics |
| country_<slug>（+ `_pct`） | 前 6 位国家 | demographics |
| reports_<year> | 各年报告数 | demographics |
| serious_pct_<year> | 各年严重占比 | demographics |
| death / life_threatening / hospitalisation / disability / congenital / intervention / other_serious（+ `_pct`） | 严重结局类型 | demographics |

数值为 `null` 表示**不可计算**（如 TTO 全缺失）。正文必须写 `[TBD]`，不得补值。

### 3.2 `numbers.pt`（嵌套）

键名 = PT 名称的 snake_case（小写、非字母数字转下划线）。取 a 最大的 15 个。

```json
"pt": {
  "injection_site_pain": {
    "a": 600, "ror": 4.83, "ci_low": 4.45, "ci_high": 5.25,
    "prr": 4.56, "ic025": 3.91, "tto_median": 92
  }
}
```

`tto_median` 仅在该 PT 有可算 TTO 时存在。

### 3.3 `numbers.soc`（嵌套）

键名 = SOC 名称 snake_case。取 a 最大的 10 个。

```json
"soc": {
  "musculoskeletal": { "a": 2304, "ror": 3.87, "ci_low": 3.69, "ci_high": 4.06, "prr": 3.09 }
}
```

### 3.4 `numbers.deaths_by_pt`

只包含死亡数 > 0 的 PT：

```json
"deaths_by_pt": { "dyspnoea": 11, "fatigue": 6 }
```

## 四、tables

固定两张，英文表头，供英文稿直接插入：

| 文件 | 列 | 排序 |
|---|---|---|
| `tables/table1_pt_signals.csv` | PT, reports, ROR, ROR_CI_low, ROR_CI_high, PRR, IC025, q_FDR | a 降序，取 15 |
| `tables/table2_soc_signals.csv` | SOC, reports, 同上 | a 降序，全部 |

`max_rows` 由写作引擎用于截断。

## 五、figures

| 文件 | 内容 |
|---|---|
| `figures/fig1_pt_ror.png` | Top 15 PT 森林图（对数轴，参照线 = 1） |
| `figures/fig2_soc_ror.png` | Top 15 SOC 森林图 |
| `figures/fig3_tto.png` | TTO 分布（标注中位） |
| `figures/fig4_reports_by_year.png` | 按报告年份的报告数 |

缺图时 `figures` 数组自动少一项，写作引擎的 G3 门会暴露。

## 六、自检（`run_pipeline.py` 自动执行）

必须同时满足：

1. 11 个必需产物齐全（`phase0_probe.json` … `results_faers.json`）
2. 各阶段的报告数互相对齐：cohort = PT 阶段 = 人口学阶段
3. `reports_total = reports_drug + reports_comparator`
4. `tto_calculable ≤ drug_records`
5. `numbers.reports_drug` 与 cohort 一致
6. `numbers.pt` / `numbers.soc` 非空
7. `tables` 恰好 2 项，`figures` ≥ 3 项
8. JSON 中不含 `nan` / `NaN` / `inf`

输出写入 `pipeline_report.md`。任一 FAIL 时脚本以退出码 1 结束，**不得把 FAIL 的产物交给写作步骤**。

## 七、扩展契约

新增指标时：

1. 先在对应阶段的 JSON 里产出（如 `signal.py` → `pt_signals.json`）
2. 在 `export_results.py` 的 `numbers` 里登记
3. 更新本文件的字段表
4. 重跑 `run_pipeline.py`，确认自检 PASS

不要直接在 `results_faers.json` 里手写数字——下次重跑会被覆盖，而且失去可追溯性。
