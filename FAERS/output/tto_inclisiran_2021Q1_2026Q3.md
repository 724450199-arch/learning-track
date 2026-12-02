# 英克司兰 FAERS 疗程 / 发生时间（TTO）分析（2021Q1_2026Q3）

## 数据来源与方法
- 开始日期来自 THER 的 START_DT，通过 primaryid + dsg_drug_seq 关联 DRUG
- 事件日期来自 DEMO 的 EVENT_DT；TTO = EVENT_DT − 最早 START_DT + 1（首剂=第 1 天）
- 仅使用精确到日且合理的日期；事件早于首次给药的剔除；不完整日期记为缺失
- 剔除早于 2020-01-01 的日期（英克司兰 2020 年才获批，更早日期视为录入错误）
- 疗程 = THER 的 DUR × DUR_COD 换算为天

## 总体结果

- 英克司兰药物记录：10016 条；可计算 TTO：1324 条
- TTO 中位数 **70.0 天**（IQR 15.0–141.0，范围 2.0–1166.0）
- 有疗程记录 1171 条；疗程中位数 **2.0 天**
- 缺失原因：{'event_date_not_exact': 5220, 'start_date_missing_or_partial': 2027, 'event_before_first_dose': 1407, 'ok': 1324, 'date_before_approval': 38}

## 按 PT（Top 15）

| PT | 可算 TTO 条数 | 中位天数 | IQR |
|---|---:|---:|---|
| arthralgia | 173 | 34.0 | 6.0–115.0 |
| myalgia | 119 | 50.0 | 8.0–93.0 |
| injection site pain | 71 | 92.0 | 13.0–133.0 |
| low density lipoprotein increased | 61 | 99.0 | 62.0–244.0 |
| pain in extremity | 97 | 34.0 | 6.0–92.0 |
| drug ineffective | 60 | 91.5 | 57.0–205.0 |
| fatigue | 70 | 19.5 | 6.0–91.8 |
| pain | 63 | 31.0 | 5.0–93.0 |
| diarrhoea | 79 | 39.0 | 6.0–95.5 |
| dyspnoea | 55 | 35.0 | 6.0–87.5 |
| headache | 38 | 11.0 | 4.2–90.5 |
| rash | 52 | 91.0 | 10.8–213.2 |
| muscle spasms | 45 | 23.0 | 5.0–93.0 |
| dizziness | 51 | 34.0 | 7.0–100.0 |
| cough | 52 | 35.5 | 5.2–97.5 |

> TTO 为日期差，不等于真实潜伏期；大量日期缺失或不精确是 FAERS 的已知局限。
