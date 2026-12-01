# 英克司兰 FAERS 疗程 / 发生时间（TTO）分析（2026Q3）

## 数据来源与方法
- 开始日期来自 THER26Q3.TXT 的 START_DT，通过 primaryid + dsg_drug_seq 关联 DRUG 表
- 事件日期来自 DEMO 的 EVENT_DT；TTO = EVENT_DT − 最早 START_DT + 1（首次给药日记为第 1 天）
- 仅使用**精确到日且合理**的日期（1900–2100）；事件早于首次给药的剔除；不完整日期(YYYYMM/YYYY)记为缺失并给出原因
- 疗程 = THER 的 DUR × DUR_COD 换算为天（YR/MON/WK/DAY/HR/MIN/SEC）

## 总体结果

- 英克司兰药物记录：143 条；可计算 TTO：27 条
- TTO 中位数 **93.0 天**（IQR 29.5–119.5，范围 2.0–361.0）
- 有疗程(DUR)记录 40 条；疗程中位数 **41.5 天**
- 缺失原因：{'start_date_missing_or_partial': 72, 'ok': 27, 'event_before_first_dose': 26, 'event_date_not_exact': 18}

## 按 PT（Top 15）

| PT | 可算 TTO 条数 | 中位天数 | IQR |
|---|---:|---:|---|
| pain in extremity | 3 | 93.0 | 48.5–223.5 |
| arthralgia | 2 | 48.5 | 26.2–70.8 |
| malaise | 0 | nan | nan–nan |
| headache | 3 | 7.0 | 4.5–31.5 |
| muscle spasms | 2 | 186.0 | 139.5–232.5 |
| diarrhoea | 3 | 29.0 | 16.5–61.0 |
| injection site pain | 2 | 48.0 | 25.5–70.5 |
| myalgia | 1 | 2.0 | 2.0–2.0 |
| dizziness | 1 | 56.0 | 56.0–56.0 |
| fatigue | 3 | 56.0 | 29.5–74.0 |
| insomnia | 0 | nan | nan–nan |
| pain | 2 | 48.0 | 25.5–70.5 |
| cough | 2 | 178.5 | 90.8–266.2 |
| asthenia | 0 | nan | nan–nan |
| rash | 1 | 3.0 | 3.0–3.0 |

> TTO 为报告日期差，不等于真实潜伏期；大量日期缺失或不精确是 FAERS 的已知局限。
