# PT 专项分析：arthralgia（2026Q3）

## 1. 单 PT 信号（四格表，报告级去重）
- 英克司兰报告 143 份；其他药物报告 61710 份
- a/b/c/d = 20/123/2100/59610；ROR=4.616 (95%CI 2.872–7.419)；PRR=4.110；χ²(Yates)=45.13

## 2. 剂量分层

| 剂量组(mg) | a | b | ROR (95%CI) | PRR |
|---|---:|---:|---|---:|
| 1.0 | 1 | 2 | 14.19 (1.29–156.59) | 9.80 |
| 1.5 | 0 | 3 | 4.05 (0.21–78.52) | 3.67 |
| 1.5777 | 0 | 1 | 9.46 (0.39–232.29) | 7.34 |
| 2.0 | 0 | 1 | 9.46 (0.39–232.29) | 7.34 |
| 2.84 | 0 | 1 | 9.46 (0.39–232.29) | 7.34 |
| 284.0 | 14 | 56 | 7.10 (3.94–12.77) | 5.88 |
| 300.0 | 1 | 7 | 4.06 (0.50–32.98) | 3.67 |
- Cochran-Armitage 趋势检验：Z=0.565，p=0.5719

## 3. 疗程 / 发生时间（TTO）

- 状态：NOT AVAILABLE in FAERS ASCII
- 说明：DRUG*.txt has dose fields but no therapy start date; DEMO*.txt has only event_dt.
- 方法：TTO = event_dt - earliest start_dt (per drug_seq) + 1; only exact dates known to the day; discard event before first dose; report median days + counts of missing reasons.
- 解读：FAERS 原始 ASCII 无给药开始日期，无法从本数据直接算疗程/TTO；如拿到 E2B/OpenFDA 治疗线数据，本脚本已内置首次给药日记为第 1 天的算法。

> 信号为报告比例失衡，不是发生率或因果关系。
