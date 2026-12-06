# 阈值与参数

> **唯一权威是脚本。** 本文件解释"为什么是这个数"，默认值以 `--help` 为准。
> 修改默认值时必须同步改本文件，否则技能与脚本会漂移。

## 一、队列

| 参数 | 默认 | CLI | 依据 |
|---|---|---|---|
| 药品匹配 | 无默认，必须给 | `--drug`（正则） | 阶段 0 确认后的检索式 |
| 角色 | **无默认，必须给** | `--role` | `PS` 降噪；`all` 与既往研究可比 |
| 名称命中下限 | 100 份报告 | `probe_drug.py` 内置 | 低于此值 PT 级四格表极不稳定 |
| 去重 | 每 caseid 一条 | 建库时固定 | caseversion DESC → fda_dt DESC → primaryid DESC |

去重规则的理由：同一病例会在多个季度重复上报，保留最新版本才能避免重复计数；`caseversion` 缺失时用 `fda_dt` 兜底，再不行用 `primaryid` 保证确定性。

## 二、四格表

| 单元格 | 含义 |
|---|---|
| a | 用药且发生该 PT 的报告数 |
| b | 用药未发生该 PT |
| c | 未用药且发生该 PT |
| d | 未用药未发生该 PT |

- 报告级去重，计数单位是 **report**，不是病例、不是患者
- 任一格为 0 时四格同时加 0.5（Haldane 连续性校正），否则 ROR 无定义

## 三、信号判据

| 指标 | 默认阈值 | CLI | 依据 |
|---|---|---|---|
| 进入输出表 | a ≥ 2 | `--min-a` | 便于审阅，不等于信号 |
| ROR | a ≥ 3 且 95%CI 下限 > 1 | `--min-a-signal` | Evans 2001；CI 排除 1 才谈得上失衡 |
| PRR | a ≥ 3、PRR ≥ 2、χ² ≥ 4 | 同上 | Evans 2001 的经典组合 |
| BCPNN | a ≥ 3 且 IC025 > 0 | 同上 | Bate 1998；贝叶斯收缩抑制小样本 |
| 复合信号 | ROR ∧ BCPNN | 固定 | 两法一致才写进论文 |
| 强信号 | a ≥ 10、ROR ≥ 2、q < 0.05 | 固定 | 用于分级，不用于筛选 |
| 多重比较 | BH-FDR | 固定 | Benjamini & Hochberg 1995 |

**为什么三法并报**：ROR 与 PRR 在同一张表上高度相关，但都对小样本敏感；BCPNN 用先验收缩把 a 很小的 PT 压下去。三者方向一致时，假阳性概率明显更低。只报一种方法在审稿中经常被要求补做。

**为什么用 IC025 而不是 IC**：IC025 是 IC 的 95% 下限，等价于"保守估计仍大于 0"，与 ROR 的 CI 下限逻辑一致。

## 四、临床特征

| 参数 | 默认 | 说明 |
|---|---|---|
| TTO 起点 | THER.START_DT（每 report+drug_seq 取最早） | 无 START_DT 则记为缺失，不插补 |
| TTO 终点 | DEMO.EVENT_DT | 必须精确到日（8 位） |
| 早于获批的日期 | 剔除 | `--approval-date`，默认 2020-01-01 |
| 事件早于首剂 | 剔除 | 逻辑上不可能是该药引起 |
| 疗程 | THER.DUR × DUR_COD | 单位换算为天 |

TTO 必须同时报告**可计算比例**。英克司兰参考运行：1324/10016（13.2%）可算，只报"中位 70 天"会严重误导。

## 五、SOC 归类

| 参数 | 默认 | 说明 |
|---|---|---|
| 词典 | `F:\...\MedDRA-25.1中英文版本.xlsx` | `--meddra` 或环境变量 `FAERS_MEDDRA` |
| 主要 SOC | `primary_soc_fg = 'Y'` | 一个 PT 多个主要 SOC 时取第一条，并统计受影响 PT 数 |
| 匹配顺序 | 标准 PT 名 → LLT 名 → 未匹配 | 未匹配 PT 单列，不静默丢弃 |

MedDRA 版本必须在方法节写明。不同版本之间 PT 会被拆分或合并，跨版本比较 SOC 计数没有意义。

## 六、文献依据

以下条目用于方法节引用；投稿前请用 `reference-integrity-checker` 再核一遍元数据。

1. Evans SJW, Waller PC, Davis S. Use of proportional reporting ratios (PRRs) for signal generation from spontaneous adverse drug reaction reports. *Pharmacoepidemiol Drug Saf.* 2001;10(6):483-486.
2. Rothman KJ, Lanes S, Sacks ST. The reporting odds ratio and its advantages over the proportional reporting ratio. *Pharmacoepidemiol Drug Saf.* 2004;13(8):519-523.
3. Bate A, Lindquist M, Edwards IR, et al. A Bayesian neural network method for adverse drug reaction signal generation. *Eur J Clin Pharmacol.* 1998;54(4):315-321.
4. Norén GN, Bate A, Orre R, Edwards IR. Extending the methods used to screen the WHO drug safety database towards analysis of complex associations and improved accuracy for rare events. *Stat Med.* 2006;25(21):3740-3757.
5. Benjamini Y, Hochberg Y. Controlling the false discovery rate: a practical and powerful approach to multiple testing. *J R Stat Soc Series B.* 1995;57(1):289-300.
6. FDA. FAERS quarterly data files and documentation. <https://www.fda.gov/drugs/questions-and-answers-fdas-adverse-event-reporting-system-faers>

## 七、不要改的常量

- 计数单位：report（不是 case、不是 patient）
- 四格表方向：a = 药+事件（不要写成 a = 事件+药后忘了 b/c 的定义）
- q 值与 P 值的区别：q 是 BH 校正后的期望假发现率，不能写成 P
