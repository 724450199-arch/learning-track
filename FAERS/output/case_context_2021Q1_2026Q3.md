# 英克司兰 FAERS 病例上下文（2021Q1_2026Q3）

## 数据源
- DEMO/DRUG/REAC：信号；OUTC：严重结局；RPSR：报告人；INDI：适应症
- RPSR 覆盖：199/8457 份英克司兰报告有报告人类型记录（HP=医务，CSM=消费者）

## 主要适应症（Top 15）

| 适应症 | 报告数 |
|---|---:|
| product used for unknown indication | 5396 |
| hypercholesterolaemia | 786 |
| hyperlipidaemia | 762 |
| arteriosclerosis | 615 |
| low density lipoprotein increased | 575 |
| type iia hyperlipidaemia | 469 |
| blood cholesterol increased | 278 |
| dyslipidaemia | 170 |
| hypertension | 151 |
| coronary artery disease | 123 |
| low density lipoprotein | 117 |
| low density lipoprotein decreased | 90 |
| diabetes mellitus | 65 |
| cardiovascular disorder | 63 |
| blood cholesterol | 52 |

## 按 PT 的上下文（Top 15，按 Signal Score）

| PT | n | PRR | 死亡 | 危及生命 | 住院 | 严重任一 | 医务 | 消费者 | 主要适应症 | Score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| low density lipoprotein increased | 529 | 226.94 | 3 | 11 | 13 | 162 | 0 | 0 | product used for unknown indication | 1854.7 |
| myalgia | 707 | 12.72 | 0 | 18 | 36 | 326 | 2 | 24 | product used for unknown indication | 108.7 |
| arthralgia | 909 | 4.97 | 2 | 11 | 33 | 350 | 6 | 52 | product used for unknown indication | 44.1 |
| pain in extremity | 511 | 5.17 | 0 | 8 | 50 | 233 | 2 | 18 | product used for unknown indication | 42.0 |
| injection site pain | 600 | 4.56 | 1 | 2 | 32 | 186 | 1 | 5 | product used for unknown indication | 38.0 |
| muscle spasms | 269 | 4.36 | 0 | 13 | 27 | 118 | 0 | 9 | product used for unknown indication | 31.8 |
| cough | 248 | 2.05 | 0 | 2 | 22 | 135 | 1 | 8 | product used for unknown indication | 14.7 |
| dyspnoea | 375 | 1.81 | 11 | 24 | 71 | 205 | 2 | 10 | product used for unknown indication | 14.0 |
| pain | 424 | 1.55 | 1 | 7 | 39 | 199 | 3 | 13 | product used for unknown indication | 12.2 |
| rash | 299 | 1.64 | 0 | 2 | 20 | 75 | 3 | 4 | product used for unknown indication | 12.2 |
| diarrhoea | 392 | 1.47 | 1 | 8 | 38 | 165 | 3 | 12 | product used for unknown indication | 11.4 |
| headache | 330 | 1.47 | 4 | 7 | 31 | 172 | 2 | 14 | product used for unknown indication | 11.1 |
| fatigue | 440 | 1.37 | 6 | 10 | 47 | 208 | 3 | 23 | product used for unknown indication | 10.8 |
| dizziness | 251 | 1.43 | 2 | 10 | 41 | 147 | 0 | 7 | product used for unknown indication | 10.3 |
| drug ineffective | 442 | 0.84 | 1 | 10 | 29 | 147 | 0 | 1 | product used for unknown indication | 6.7 |

> 同一病例可含多个 PT，各列不可相加为唯一病例数。
