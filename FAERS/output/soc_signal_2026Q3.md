# 英克司兰 FAERS SOC 级信号（MedDRA 主要 SOC，2026Q3）

## 数据来源与方法
- 原始 PT → MedDRA 标准 PT → 主要 SOC：`mdhier.asc` 中 `primary_soc_fg='Y'`，每个 PT 取一条（多主要 SOC 的取第一条，共 14363 个 PT 受影响）
- 优先用标准 PT 名称匹配，未命中再用 LLT 名称匹配；未匹配 PT 单列报告，不静默丢弃
- 四格表按报告去重（caseid，缺失回退 primaryid），a/b/c/d 与 PT 级口径一致
- ROR/PRR 95%CI 用 Altman 公式；p 值来自 Yates χ²(1df)；q 值为 Benjamini–Hochberg FDR 校正

## 映射覆盖率

- unique_PT_in_FAERS：8070
- matched_by_PT_name：7795
- matched_by_LLT_name：34
- unmatched：241

## SOC 级信号（按报告数 a 排序）

| SOC | a | b | c | d | ROR (95%CI) | PRR | χ² | p | q(FDR) | ROR信号 | PRR信号 |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|:---:|:---:|
| General disorders and administration site conditions | 69 | 74 | 22611 | 39009 | 1.61 (1.16–2.23) | 1.31 | 7.7 | 0.00549 | 0.037 | ✔ |  |
| Musculoskeletal and connective tissue disorders | 54 | 89 | 7887 | 53733 | 4.13 (2.95–5.80) | 2.95 | 77.1 | 1.6e-18 | 4.31e-17 | ✔ | ✔ |
| Nervous system disorders | 44 | 99 | 13222 | 48398 | 1.63 (1.14–2.32) | 1.43 | 6.8 | 0.00915 | 0.0494 | ✔ |  |
| Gastrointestinal disorders | 33 | 110 | 14413 | 47207 | 0.98 (0.67–1.45) | 0.99 | 0.0 | 0.992 | 0.992 |  |  |
| Investigations | 30 | 113 | 10896 | 50724 | 1.24 (0.83–1.85) | 1.19 | 0.9 | 0.356 | 0.802 |  |  |
| Respiratory, thoracic and mediastinal disorders | 30 | 113 | 9086 | 52534 | 1.54 (1.03–2.30) | 1.42 | 3.9 | 0.0476 | 0.143 | ✔ |  |
| Skin and subcutaneous tissue disorders | 24 | 119 | 9868 | 51752 | 1.06 (0.68–1.64) | 1.05 | 0.0 | 0.892 | 0.992 |  |  |
| Injury, poisoning and procedural complications | 21 | 122 | 18732 | 42888 | 0.39 (0.25–0.63) | 0.48 | 15.9 | 6.58e-05 | 0.000889 |  |  |
| Psychiatric disorders | 19 | 124 | 7168 | 54452 | 1.16 (0.72–1.89) | 1.14 | 0.2 | 0.627 | 0.941 |  |  |
| Infections and infestations | 19 | 124 | 9565 | 52055 | 0.83 (0.51–1.35) | 0.86 | 0.4 | 0.534 | 0.901 |  |  |
| Vascular disorders | 18 | 125 | 4915 | 56705 | 1.66 (1.01–2.73) | 1.58 | 3.5 | 0.0605 | 0.163 | ✔ |  |
| Metabolism and nutrition disorders | 14 | 129 | 6203 | 55417 | 0.97 (0.56–1.68) | 0.97 | 0.0 | 0.977 | 0.992 |  |  |
| Cardiac disorders | 14 | 129 | 4709 | 56911 | 1.31 (0.75–2.28) | 1.28 | 0.7 | 0.419 | 0.808 |  |  |
| Renal and urinary disorders | 8 | 135 | 3683 | 57937 | 0.93 (0.46–1.90) | 0.94 | 0.0 | 0.987 | 0.992 |  |  |
| Eye disorders | 5 | 138 | 3489 | 58131 | 0.60 (0.25–1.47) | 0.62 | 0.9 | 0.348 | 0.802 |  |  |
| Hepatobiliary disorders | 5 | 138 | 3311 | 58309 | 0.64 (0.26–1.56) | 0.65 | 0.7 | 0.419 | 0.808 |  |  |
| Blood and lymphatic system disorders | 4 | 139 | 5158 | 56462 | 0.32 (0.12–0.85) | 0.33 | 5.1 | 0.0242 | 0.0933 |  |  |
| Reproductive system and breast disorders | 4 | 139 | 2050 | 59570 | 0.84 (0.31–2.26) | 0.84 | 0.0 | 0.905 | 0.992 |  |  |
| Neoplasms benign, malignant and unspecified (incl cysts and polyps) | 4 | 139 | 2663 | 58957 | 0.64 (0.24–1.72) | 0.65 | 0.5 | 0.49 | 0.883 |  |  |
| Social circumstances | 2 | 141 | 954 | 60666 | 0.90 (0.22–3.65) | 0.90 | 0.0 | 0.846 | 0.992 |  |  |
| Endocrine disorders | 2 | 141 | 780 | 60840 | 1.11 (0.27–4.48) | 1.10 | 0.1 | 0.816 | 0.992 |  |  |
| Ear and labyrinth disorders | 1 | 142 | 975 | 60645 | 0.44 (0.06–3.13) | 0.44 | 0.3 | 0.61 | 0.941 |  |  |
| Immune system disorders | 1 | 142 | 3093 | 58527 | 0.13 (0.02–0.95) | 0.14 | 4.7 | 0.0297 | 0.1 |  |  |
| Product issues | 1 | 142 | 5195 | 56425 | 0.08 (0.01–0.55) | 0.08 | 10.1 | 0.00149 | 0.0134 |  |  |
| Pregnancy, puerperium and perinatal conditions | 1 | 142 | 657 | 60963 | 0.65 (0.09–4.68) | 0.66 | 0.0 | 0.985 | 0.992 |  |  |
| Congenital, familial and genetic disorders | 0 | 143 | 520 | 61100 | 0.41 (0.03–6.58) | 0.41 | 0.0 | 0.845 | 0.992 |  |  |
| Surgical and medical procedures | 0 | 143 | 3005 | 58615 | 0.07 (0.00–1.09) | 0.07 | 5.4 | 0.0198 | 0.0892 |  |  |

- 英克司兰报告 143 份；其他药物报告 61620 份

> 报告比例失衡不等于发生率或因果关系；多重 SOC 归属已按主要 SOC 归并。
