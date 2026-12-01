# tcm-network-pharmacology · 安装与使用指南

> 原"药小希"专家的能力沉淀。中药网络药理学分析全流程方法论 Skill，内置一键方案生成器 `plan_generator.py`。

---

## 一、这是什么

一个**用户级 Skill**，覆盖从中药成分筛选到实验验证的完整网络药理学工作流：

- 10 阶段方法论（成分筛选 → 靶点预测 → 疾病靶点 → 交集 → PPI → 富集 → 对接 → MD 模拟 → 多组学整合 → 实验验证）
- 30+ 工具/数据库速查、6 篇 2026 真实案例、11 种图表规范（见 `references/`）
- 执行脚本 `plan_generator.py`：输入药名+疾病，输出结构化方案表；支持**反填真实靶点/成分**，自动算交集、标出执行起点

---

## 二、安装

### 前提
- Python 3.8+（脚本仅用标准库，**无需 pip install 任何依赖**）
- 将本文件夹放到 Skill 目录下即可，WorkBuddy 自动发现，**无需注册**

### 安装位置（二选一）

| 范围 | 路径 | 适用 |
|------|------|------|
| 用户级（推荐） | `~/.workbuddy/skills/tcm-network-pharmacology/` | 跨项目通用 |
| 项目级 | `<工作区>/.workbuddy/skills/tcm-network-pharmacology/` | 仅当前项目 |

### 安装步骤
1. 把整个 `tcm-network-pharmacology/` 文件夹（含 `SKILL.md`、`references/`、`scripts/`）拷到上述路径
2. 确认目录结构：
   ```
   tcm-network-pharmacology/
   ├── SKILL.md
   ├── README.md
   ├── references/
   │   ├── tools-reference.md
   │   ├── case-studies.md
   │   └── figure-standards.md
   └── scripts/
       └── plan_generator.py
   ```
3. 验证（任选其一）：
   - 在对话中说"用网络药理学 skill 给补阳还五汤设计分析流程"，看是否被触发
   - 命令行跑：`python scripts/plan_generator.py --drug "测试药" --disease "测试病" --out test.md`，能正常生成即安装成功

> 本机已装于用户级目录，开箱即用。

---

## 三、如何触发

**方式 A：对话触发**（WorkBuddy 自动调用）
提到以下任一内容即触发：
- "为 XX 复方/药对 治疗 XX 疾病 设计网络药理学分析流程"
- 关键词：网络药理学、药小希、成分筛选、靶点预测、PPI、富集分析、分子对接、分子动力学、多组学整合、D-C-T-D 网络
- 明确给"药名 + 疾病"并要方案时，会自动调用 `plan_generator.py`

**方式 B：命令行直跑脚本**（适合批量/嵌入自己的流程）
```
python scripts/plan_generator.py [参数]
```

> 运行脚本的 Python：本机可用
> `C:\ProgramData\WorkBuddy\users\d303965\.workbuddy\binaries\python\envs\default\Scripts\python.exe`，
> 或任意已在 PATH 中的 `python3`。

---

## 四、命令行参数速查

| 参数 | 必填 | 说明 |
|------|------|------|
| `--drug` | 是 | 中药/药对/复方名称，如 `"补阳还五汤"` |
| `--disease` | 是 | 目标疾病，如 `"缺血性脑卒中"` |
| `--depth` | 否 | `standard`=阶段1–7；`advanced`=阶段1–10（默认） |
| `--out` | 否 | 输出 Markdown 路径；不填则打印到终端 |
| `--match-case` | 否 | 从案例库推荐最相似的已有研究 |
| `--compounds` | 否 | 已有药物成分列表：文件路径(每行一个) 或 逗号分隔 |
| `--drug-targets` | 否 | 已有药物靶点：文件路径(每行一个,可带评分) 或 逗号分隔 |
| `--disease-targets` | 否 | 已有疾病靶点：文件路径(每行一个,可带评分) 或 逗号分隔 |

**列表格式说明**（文件路径或逗号字符串均可）：
- 文件：每行一个，`#` 开头为注释，支持带评分 `AKT1\t0.98` 或 `AKT1,0.95`（只取第一列）
- 字符串：逗号分隔，如 `"AKT1,TLR4,IL6"`

---

## 五、典型使用场景

### 场景 1：从零设计完整方案
```bash
python scripts/plan_generator.py --drug "补阳还五汤" --disease "缺血性脑卒中" \
  --depth advanced --match-case --out plan.md
```
输出：10 阶段路线图 + 相似案例推荐（Case 4）。

### 场景 2：只要标准流程（不跑 MD/多组学）
```bash
python scripts/plan_generator.py --drug "地黄-麻黄药对" --disease "HFpEF" \
  --depth standard --out plan_std.md
```

### 场景 3：手上有真实靶点，反填并算交集 ⭐
你已从 SwissTargetPrediction 拿到药物靶点、从 GeneCards 拿到疾病靶点：
```bash
python scripts/plan_generator.py --drug "XX复方" --disease "神经炎症" \
  --depth advanced \
  --drug-targets drug_targets.txt \
  --disease-targets disease_targets.txt \
  --out plan.md
```
效果：
- 自动标注阶段2/3 跳过
- 计算 **交集靶点（药物∩疾病）** 并列出
- 标题标注 **执行起点：阶段5**，直接从 PPI 开始干

靶点文件示例（`drug_targets.txt`）：
```
# SwissTargetPrediction 结果
AKT1	0.98
PI3K	0.91
TLR4	0.87
TNF	0.80
IL6	0.76
```

### 场景 4：成分也已知，进一步跳过阶段1
```bash
python scripts/plan_generator.py --drug "XX方" --disease "YY病" \
  --compounds "化合物A,化合物B,化合物C" \
  --drug-targets targets.txt --disease-targets disease.txt --out plan.md
```
→ 阶段1/2/3 全部跳过，起点推到阶段5。

---

## 六、输出长什么样

方案 Markdown 包含：
1. **标题 + 执行起点标注**（反填时显示）
2. **阶段路线图表格**：阶段 / 分析步骤 / 推荐工具·数据库 / 关键参数 / 预期产出 / 预期图表
3. **研究背景与可行性**
4. **时间与资源估计**
5. **已有数据反填**（仅反填时）：可跳过阶段 + 交集靶点表
6. **相似案例推荐**（加 `--match-case` 时）

可直接用于：方案撰写、论文方法部分草稿、组会汇报。

---

## 七、注意事项

- 网络药理学结论**必须通过实验验证**，单靠计算预测不足以发表
- TCMSP 需用旧版 URL `https://old.tcmspe.com/tcmsp.php`
- SwissTargetPrediction **必须用 SMILES 输入**，不能用化合物名
- 公共数据库更新不统一，建议注明查询日期
- 本 Skill 完全自包含，**不依赖任何本地文件路径**

---

## 八、目录结构

```
tcm-network-pharmacology/
├── SKILL.md              # Skill 定义（触发词、方法论、输出规范）
├── README.md             # 本文件
├── references/
│   ├── tools-reference.md   # 30+ 工具/数据库速查表
│   ├── case-studies.md      # 6 篇 2026 真实案例流程配置
│   └── figure-standards.md  # 11 种图表类型/软件/配色规范
└── scripts/
    └── plan_generator.py    # 方案生成器（含反填与交集计算）
```
