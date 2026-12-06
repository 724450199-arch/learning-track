# faers-signal-mining

FAERS 药物警戒信号挖掘的可重复流程。归档副本；**生效版本在**
`C:\Users\yang\.config\opencode\skills\faers-signal-mining\`。

## 解决什么问题

原来换一个药要改三处硬编码（`build_db.py` 的 `DRUG_RE`、`analysis_all.py` 的
`DRUG_WHERE`、`ror_inclisiran.py` 的 `DRUG_PATTERN`），再凭记忆重跑一遍流程。
脚本还在，但"先做什么、卡在哪、哪些数不能这么算"没有写进文件。

现在：一条命令 + 一次人工确认（阶段 0），产出可直接交给写作引擎的
`results_faers.json`。

## 七阶段

| 阶段 | 脚本 | 关键判断 |
|---|---|---|
| 0 名称探测 | `probe_drug.py` | **硬门**：别名是否齐全、是否混入他药、报告数是否 ≥ 100 |
| 1 队列构建 | `make_cohort.py` | `--role` 无默认值，必须显式声明 PS 或 all |
| 2 信号检测 | `signal.py` | ROR + PRR + BCPNN 三法，BH-FDR 校正 |
| 3 SOC 归类 | `soc.py` | MedDRA 主要 SOC，未匹配 PT 单列 |
| 4 临床特征 | `clinical.py` | 人口学、严重结局、TTO、病例上下文 |
| 5 敏感性分析 | 重跑 1–2 | 角色 / 活性对照 / 限定适应症 |
| 6 产物校验 | `figures.py` + `export_results.py` + `run_pipeline.py` | 自检 11 项，全 PASS 才交接 |

## 设计要点

1. **主库只读。** 4 GB 的 `faers_all.duckdb` 从不写入；队列放在
   `<workdir>/cohort.duckdb`，换药不需要重建数据库。
2. **原流程不动。** `E:\learning-track\FAERS\*.py` 保持原样，本目录是独立实现。
3. **阈值单一来源。** 数值在 `references/thresholds.md` 解释，默认值以脚本
   `--help` 为准，避免文档与代码漂移。
4. **出口契约固定。** 写作引擎只读 `results_faers.json`，字段见
   `references/output-contract.md`。
5. **不编数字。** 缺失值为 `null`，正文写 `[TBD]`。

## 用法

```powershell
cd C:\Users\yang\.config\opencode\skills\faers-signal-mining\scripts
$py = "C:\Users\yang\AppData\Local\Temp\opencode\npvenv\Scripts\python.exe"

# 阶段 0：先看名称命中清单
& $py run_pipeline.py --db "E:\learning-track\FAERS\faers_all.duckdb" `
  --drug "semaglutide|ozempic|wegovy" --label 司美格鲁肽 `
  --role PS --tag 2021Q1_2026Q3 --workdir work\semaglutide --probe-only

# 确认检索式后跑完整流程
& $py run_pipeline.py --db "E:\learning-track\FAERS\faers_all.duckdb" `
  --drug "semaglutide|ozempic|wegovy" --label 司美格鲁肽 --drug-en Semaglutide `
  --role PS --tag 2021Q1_2026Q3 --workdir work\semaglutide
```

产物在 `workdir` 下：`phase0_probe.md`、`pt_signals.xlsx`、`soc_signals.xlsx`、
`demographics/tto/case_context`、`figures/`、`results_faers.json`、
`pipeline_report.md`。

## 回归

用英克司兰验证：`--role all` + 原检索式，结果与
`E:\learning-track\FAERS\output\inclisiran_ror_2021Q1_2026Q3.xlsx` 逐 PT 对比。

| 指标 | 参考值 |
|---|---|
| 报告数 | 8457 |
| a≥2 的 PT | 1215 |
| ROR 信号 | 348 |
| PRR 信号 | 269 |
| 强信号 | 157 |

新增的 BCPNN 列不改变上述判定，只作为第三重佐证。

## 文件

```
SKILL.md
references/thresholds.md        阈值、公式、文献依据
references/pitfalls.md          十三个已知坑
references/output-contract.md   results_faers.json 字段规范
scripts/common.py               统计与 IO
scripts/probe_drug.py           阶段 0
scripts/make_cohort.py          阶段 1
scripts/signal.py               阶段 2
scripts/soc.py                  阶段 3
scripts/clinical.py             阶段 4
scripts/figures.py              阶段 6a
scripts/export_results.py       阶段 6b
scripts/run_pipeline.py         编排 + 自检
```
