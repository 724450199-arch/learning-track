# 英克司兰（Inclisiran）GalNAc–ASGPR 分子对接报告

> 分析日期：2026-12-04
> 对接引擎：AutoDock Vina 1.2.5（Windows x86_64）
> 受体：ASGPR 碳水化合物识别域（PDB 5JPV，链 A，晶体 GAL 位点）
> 配体：GalNAc（N-乙酰-D-半乳糖胺，PDB CCD: NGA）
> 复现脚本：`scripts/analyze_dock.py`

---

## 一、为什么做 GalNAc–ASGPR 对接

英克司兰是一种 **GalNAc 偶联 siRNA**，其分子由两部分组成：

- **siRNA 主体**：靶向 PCSK9 mRNA，属于核酸，不能用小分子对接方法处理；
- **GalNAc 配体**：三价 N-乙酰半乳糖胺，负责与肝细胞表面的 **ASGPR（去唾液酸糖蛋白受体）** 结合，实现肝靶向递送。

因此，英克司兰中真正适合分子对接的小分子部分是 **GalNAc**，其受体是 **ASGPR**。本报告即对 GalNAc 与 ASGPR 碳水化合物识别域（CRD）进行对接，用于验证配体–受体识别的合理性，而不是评估 siRNA 对 PCSK9 的抑制活性。

## 二、方法

### 2.1 受体准备

- 结构来源：RCSB PDB **5JPV**（ASGPR CRD 与 GalNAc 复合物晶体结构）。
- 仅保留蛋白链 **A**（ATOM 记录），去除水分子、离子与糖配体。
- 使用 Meeko 0.8 `mk_prepare_receptor` 加氢、计算 Gasteiger 电荷，输出 `receptor.pdbqt`。
- 对接盒中心取晶体中 **GAL（链 C）** 的几何中心 `(15.6, 10.53, -4.14)`，盒子尺寸 **22 × 22 × 22 Å**，覆盖整个 CRD 结合口袋。

### 2.2 配体准备

- 配体：**NGA**（GalNAc）理想三维结构（RCSB CCD）。
- 使用 Meeko `mk_prepare_ligand` 加氢并生成 `NGA.pdbqt`。
- 分子式 C₈H₁₅NO₆，含 30 个原子（含氢）。

### 2.3 对接参数

| 参数 | 取值 |
|---|---|
| 引擎 | AutoDock Vina 1.2.5 |
| 打分函数 | vina |
| 盒中心 | (15.6, 10.53, -4.14) |
| 盒尺寸 | 22 × 22 × 22 Å |
| exhaustiveness | 16 |
| num_modes | 9 |
| seed | 42 |
| CPU | 4 |

## 三、结果

### 3.1 结合构象与亲和力

共获得 **9 个结合构象**，最佳结合自由能为 **−5.832 kcal/mol**（Pose 1）。

| 构象 | 结合能 (kcal/mol) | RMSD l.b. (Å) | RMSD u.b. (Å) |
|---:|---:|---:|---:|
| 1 | **−5.832** | 0.000 | 0.000 |
| 2 | −5.117 | 1.879 | 1.973 |
| 3 | −5.018 | 1.924 | 3.389 |
| 4 | −4.938 | 1.450 | 1.628 |
| 5 | −4.842 | 2.070 | 4.122 |
| 6 | −4.811 | 3.143 | 4.114 |
| 7 | −4.675 | 1.611 | 5.255 |
| 8 | −4.671 | 2.998 | 4.048 |
| 9 | −4.491 | 2.838 | 5.236 |

![对接亲和力](figures/fig5_dock_affinity.png)

### 3.2 配体结构

![GalNAc 2D 结构](figures/fig6_ligand_2d.png)

### 3.3 结合位点与关键接触残基（4 Å 内）

最佳构象落入 ASGPR CRD 的经典糖结合口袋，与晶体 GAL 位点中心距离仅 **2.93 Å**，说明对接位点与天然配体一致。

| 残基 | 最小距离 (Å) | 配体原子 |
|---|---:|---|
| GLU252 | 2.78 | O |
| ASN264 | 2.84 | O |
| ASP241 | 2.84 | O |
| GLN239 | 2.95 | O |
| HIS256 | 3.20 | O |
| ASP266 | 3.42 | O |
| THR258 | 3.51 | O |
| ASN208 | 3.58 | C |
| ASP265 | 3.59 | O |
| TRP243 | 3.96 | C |

![结合口袋](figures/fig7_dock_pocket.png)

### 3.4 氢键网络（≤ 3.5 Å）

最佳构象共形成 **13 个氢键**，主要集中在 GalNAc 的羟基与 ASGPR 的极性残基之间：

| 受体残基 | 受体原子 | 距离 (Å) |
|---|---|---:|
| GLU252 | OE1 | 2.78 |
| ASN264 | ND2 | 2.84 |
| ASP241 | OD1 | 2.84 |
| GLN239 | OE1 | 2.95 |
| GLU252 | OE2 | 2.98 |
| ASN264 | OD1 | 3.06 |
| GLN239 | NE2 | 3.10 |
| ASP241 | OD2 | 3.18 |
| ASN264 | ND2 | 3.29 |
| ASN264 | OD1 | 3.31 |
| GLN239 | NE2 | 3.32 |
| ASP266 | OD1 | 3.42 |
| ASN264 | ND2 | 3.42 |

## 四、结果解读

1. **位点正确**：最佳构象与晶体 GAL 位点中心仅相距 2.93 Å，且接触残基（GLU252、ASN264、ASP241、GLN239、HIS256、ASP266、TRP243 等）均为 ASGPR CRD 已知的糖识别残基，说明对接复现了天然结合模式。
2. **结合模式合理**：13 个氢键构成密集的极性相互作用网络，主要由 GalNAc 的 3-OH、4-OH 及 N-乙酰基参与，符合凝集素–糖识别的典型特征（钙离子依赖的配位在本刚性对接中未显式建模）。
3. **亲和力量级需正确解读**：−5.832 kcal/mol 属于**碳水化合物–凝集素常见的弱至中等结合**，不能套用"小分子药物 < −7 kcal/mol 为优秀"的标准。GalNAc 单价结合本就较弱（mM–μM 级），英克司兰通过**三价 GalNAc** 实现高亲和力（多价效应/avidity），这是本单点对接无法体现的。
4. **对英克司兰的意义**：结果支持 GalNAc 配体可被 ASGPR CRD 识别，为"GalNAc 偶联实现肝靶向"的机制提供结构层面的佐证。

## 五、局限性

- 本对接仅评估 **GalNAc 单体与 ASGPR CRD** 的结合，不能代表英克司兰三价 GalNAc 的多价结合；后者亲和力显著更高。
- 受体为**刚性**，未考虑 CRD 侧链柔性及钙离子/配位水的动态作用；ASGPR 的糖识别依赖 Ca²⁺，本流程未显式包含 Ca²⁺。
- Vina 打分函数对糖类化合物的参数化有限，绝对结合能仅具参考意义，应结合 MM/GBSA、分子动力学模拟进一步验证。
- 该对接验证的是**递送配体–受体识别**，与 siRNA 对 PCSK9 的沉默活性无关；PCSK9 抑制需通过 RNA 水平实验验证。

## 六、复现方式

```bash
# 受体与配体准备（Meeko）
mk_prepare_receptor --read_pdb receptor_clean.pdb -o receptor -p receptor.pdbqt \
  --box_center 15.6 10.53 -4.14 --box_size 22 22 22
mk_prepare_ligand -i NGA.sdf -o NGA.pdbqt --charge_model gasteiger

# 对接
vina --receptor receptor.pdbqt --ligand NGA.pdbqt \
  --center_x 15.6 --center_y 10.53 --center_z -4.14 \
  --size_x 22 --size_y 22 --size_z 22 \
  --exhaustiveness 16 --num_modes 9 --seed 42 --cpu 4 \
  --out NGA_out.pdbqt

# 结果分析（接触残基、氢键、图像）
python scripts/analyze_dock.py
```

原始数据保存在 `docking/`（`dock_poses.csv`、`contacts.csv`、`hbonds.csv`、`dock_summary.json`），图片保存在 `figures/`。

## 七、参考

- AutoDock Vina 1.2.5：Eberhardt et al., *J. Chem. Inf. Model.* 2021, DOI 10.1021/acs.jcim.1c00203
- PDB 5JPV：ASGPR CRD 与 GalNAc 复合物结构
- Meeko 0.8：<https://github.com/forlilab/Meeko>
- RCSB CCD NGA：<https://www.rcsb.org/ligand/NGA>

> 查询/计算日期：2026-12-04。
