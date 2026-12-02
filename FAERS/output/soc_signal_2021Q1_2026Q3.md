# 英克司兰 FAERS SOC 级信号（MedDRA 主要 SOC，2021Q1_2026Q3）

## 数据来源与方法
- PT → MedDRA 主要 SOC（`primary_soc_fg='Y'`，多主要 SOC 取第一条，共 14363 个 PT 受影响）
- 优先标准 PT 名称匹配，未命中用 LLT 名称兜底；未匹配 PT 单列
- 四格表按报告去重，与 PT 级口径一致；q 值为 BH-FDR

## 映射覆盖率

- unique_PT_in_FAERS：21578
- matched_by_PT_name：20258
- matched_by_LLT_name：174
- unmatched：1146

## SOC 级信号（按 a 排序）

| SOC | a | b | c | d | ROR (95%CI) | PRR | χ² | q(FDR) | ROR信号 | PRR信号 |
|---|---:|---:|---:|---:|---|---:|---:|---:|:---:|:---:|
| General disorders and administration site conditions | 3731 | 4726 | 3060207 | 5338526 | 1.38 (1.32–1.44) | 1.21 | 214.8 | 4.06e-48 | ✔ |  |
| Musculoskeletal and connective tissue disorders | 2304 | 6153 | 741419 | 7657314 | 3.87 (3.69–4.06) | 3.09 | 3551.0 | 0 | ✔ | ✔ |
| Investigations | 1999 | 6458 | 920466 | 7478267 | 2.51 (2.39–2.64) | 2.16 | 1388.8 | 7.86e-303 | ✔ | ✔ |
| Nervous system disorders | 1392 | 7065 | 1211148 | 7187585 | 1.17 (1.10–1.24) | 1.14 | 28.3 | 1.76e-07 | ✔ |  |
| Gastrointestinal disorders | 1144 | 7313 | 1190891 | 7207842 | 0.95 (0.89–1.01) | 0.95 | 2.9 | 0.109 |  |  |
| Infections and infestations | 989 | 7468 | 994045 | 7404688 | 0.99 (0.92–1.05) | 0.99 | 0.1 | 0.756 |  |  |
| Injury, poisoning and procedural complications | 986 | 7471 | 2404827 | 5993906 | 0.33 (0.31–0.35) | 0.41 | 1190.8 | 5.43e-260 |  |  |
| Respiratory, thoracic and mediastinal disorders | 905 | 7552 | 735240 | 7663493 | 1.25 (1.17–1.34) | 1.22 | 39.8 | 4.95e-10 | ✔ |  |
| Skin and subcutaneous tissue disorders | 875 | 7582 | 894429 | 7504304 | 0.97 (0.90–1.04) | 0.97 | 0.8 | 0.423 |  |  |
| Cardiac disorders | 679 | 7778 | 371053 | 8027680 | 1.89 (1.75–2.04) | 1.82 | 259.8 | 7.31e-58 | ✔ |  |
| Vascular disorders | 440 | 8017 | 402797 | 7995936 | 1.09 (0.99–1.20) | 1.08 | 3.0 | 0.109 |  |  |
| Psychiatric disorders | 417 | 8040 | 802489 | 7596244 | 0.49 (0.44–0.54) | 0.52 | 208.6 | 8.37e-47 |  |  |
| Metabolism and nutrition disorders | 380 | 8077 | 399677 | 7999056 | 0.94 (0.85–1.04) | 0.94 | 1.3 | 0.308 |  |  |
| Renal and urinary disorders | 279 | 8178 | 319429 | 8079304 | 0.86 (0.77–0.97) | 0.87 | 5.7 | 0.0224 |  |  |
| Immune system disorders | 266 | 8191 | 260695 | 8138038 | 1.01 (0.90–1.15) | 1.01 | 0.0 | 0.851 |  |  |
| Eye disorders | 200 | 8257 | 354336 | 8044397 | 0.55 (0.48–0.63) | 0.56 | 71.4 | 7.02e-17 |  |  |
| Hepatobiliary disorders | 188 | 8269 | 182206 | 8216527 | 1.03 (0.89–1.18) | 1.02 | 0.1 | 0.793 |  |  |
| Neoplasms benign, malignant and unspecified (incl cysts and polyps) | 170 | 8287 | 727153 | 7671580 | 0.22 (0.19–0.25) | 0.23 | 471.6 | 9.71e-104 |  |  |
| Ear and labyrinth disorders | 152 | 8305 | 86967 | 8311766 | 1.75 (1.49–2.05) | 1.74 | 47.1 | 1.32e-11 | ✔ |  |
| Product issues | 87 | 8370 | 438003 | 7960730 | 0.19 (0.15–0.23) | 0.20 | 298.9 | 2.55e-66 |  |  |
| Blood and lymphatic system disorders | 86 | 8371 | 346710 | 8052023 | 0.24 (0.19–0.30) | 0.25 | 206.0 | 2.77e-46 |  |  |
| Reproductive system and breast disorders | 64 | 8393 | 119556 | 8279177 | 0.53 (0.41–0.68) | 0.53 | 26.3 | 4.63e-07 |  |  |
| Surgical and medical procedures | 35 | 8422 | 366260 | 8032473 | 0.09 (0.07–0.13) | 0.09 | 314.9 | 1.01e-69 |  |  |
| Endocrine disorders | 33 | 8424 | 61094 | 8337639 | 0.53 (0.38–0.75) | 0.54 | 12.8 | 0.00048 |  |  |
| Social circumstances | 32 | 8425 | 110619 | 8288114 | 0.28 (0.20–0.40) | 0.29 | 56.6 | 1.2e-13 |  |  |
| Congenital, familial and genetic disorders | 16 | 8441 | 44330 | 8354403 | 0.36 (0.22–0.58) | 0.36 | 17.8 | 3.64e-05 |  |  |
| Pregnancy, puerperium and perinatal conditions | 4 | 8453 | 59780 | 8338953 | 0.07 (0.02–0.18) | 0.07 | 51.9 | 1.22e-12 |  |  |

- 英克司兰报告 8457 份；其他药物报告 8398733 份

> 报告比例失衡不等于发生率或因果关系。
