# 英克司兰 FAERS 多表上下文分析（2026Q3）

## 数据源
- DEMO/DRUG/REAC：信号；THER：TTO/疗程；OUTC：严重结局；RPSR：报告人；INDI：适应症

## 结果（按报告数 Top 15）

| PT | n | PRR | 死亡 | 致死/危及生命 | 住院 | 严重任一 | 医务报告 | 消费者报告 | 主要适应症 | Signal Score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| arthralgia | 20 | 4.10 | 0 | 0 | 0 | 4 | 0 | 2 | blood cholesterol increased | 27.1 |
| pain in extremity | 17 | 5.82 | 0 | 0 | 2 | 3 | 0 | 1 | product used for unknown indication | 36.5 |
| malaise | 16 | 4.20 | 1 | 1 | 4 | 5 | 0 | 0 | blood cholesterol increased | 51.7 |
| headache | 14 | 2.17 | 1 | 1 | 2 | 5 | 0 | 1 | hyperlipidaemia | 25.5 |
| diarrhoea | 14 | 1.72 | 0 | 0 | 2 | 3 | 1 | 2 | product used for unknown indication | 10.1 |
| muscle spasms | 13 | 6.08 | 0 | 0 | 1 | 3 | 0 | 1 | ill-defined disorder | 34.8 |
| fatigue | 13 | 1.57 | 0 | 0 | 1 | 3 | 1 | 1 | hyperlipidaemia | 9.0 |
| myalgia | 12 | 6.87 | 0 | 0 | 2 | 2 | 1 | 1 | hyperlipidaemia | 38.2 |
| insomnia | 11 | 4.39 | 0 | 0 | 1 | 4 | 0 | 0 | blood cholesterol increased | 23.7 |
| dizziness | 11 | 1.90 | 0 | 1 | 1 | 4 | 0 | 0 | type iia hyperlipidaemia | 16.4 |
| cough | 10 | 2.59 | 0 | 0 | 1 | 2 | 0 | 0 | hyperlipidaemia | 13.5 |
| oropharyngeal pain | 9 | 7.30 | 1 | 0 | 1 | 3 | 0 | 0 | blood cholesterol increased | 73.0 |
| injection site pain | 9 | 4.90 | 0 | 0 | 1 | 3 | 0 | 0 | hyperlipidaemia | 24.5 |
| gait disturbance | 8 | 4.67 | 0 | 0 | 0 | 2 | 0 | 0 | blood cholesterol increased | 22.3 |
| rash | 8 | 1.68 | 0 | 0 | 2 | 2 | 1 | 0 | hyperlipidaemia | 8.0 |

Signal Score = PRR × 严重度权重(死亡10/危及生命8/住院或残疾5/其他严重3/无1) × log10(n+1)。
INDI 用于适应症混杂控制与活性对照选择；RPSR 用于 HCP-only 敏感性分析。
