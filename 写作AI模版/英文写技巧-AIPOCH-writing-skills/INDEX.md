# 英文写技巧 · AIPOCH writing skills

> 14 个生物医学论文写作 / 投稿技能，来源 `github.com/aipoch/medical-research-skills`，安装于 2026-12-06。
>
> 本目录是**归档与分发副本**。OpenCode 实际加载的是 `C:\Users\yang\.config\opencode\skills\`，两边内容一致；改这里的文件不会影响技能生效，需要同步回原目录。

---

## 一、目录结构

```
英文写技巧-AIPOCH-writing-skills\
├── INDEX.md                      ← 本文件
├── introduction-logic-builder\   ← 一个技能一个目录
│   ├── SKILL.md                  ← 主指令（agent 读这个）
│   └── references\               ← 细则，按需引用
├── ...
└── peer-review-response-drafter\
```

每个技能都是「`SKILL.md` + `references/`（细则）+ 可选 `scripts/`（可执行）」。共 104 个文件、596 KB。

---

## 二、14 个技能分组

### 1. 正文写作（7 个）

先定结构、再成文，两两配对使用。

| 技能 | 作用 | 产出 |
|---|---|---|
| `introduction-logic-builder` | 搭「背景 → 缺口 → 目的」的逻辑骨架，**不写句子** | 逻辑报告 + 待确认信息清单 |
| `introduction-section-writer` | 按逻辑写成完整引言 | 引言正文 |
| `methods-section-writer` | 把方案与分析流程写成符合 CONSORT/STROBE 的 Methods | 方法正文 + 缺项清单 |
| `results-section-structurer` | 排结果层级：主发现 / 支持分析 / 敏感性分析 / 验证 | 结果结构表 |
| `results-section-writer` | 写成结果段，守住「只报观测、不解释」边界 | 结果正文 |
| `discussion-composer` | 六段式讨论：发现 → 机制 → 与既往比较 → 意义 → 局限 → 小结 | 讨论正文 |
| `title-and-abstract-optimizer` | 标题与摘要的信息密度、事实准确性 | 标题备选 + 摘要改写 |

### 2. 质量核查（3 个）

| 技能 | 作用 | 产出 |
|---|---|---|
| `reporting-guideline-compliance-checker` | 按 CONSORT / STROBE / PRISMA / TRIPOD 查缺项 | 合规清单（缺什么、严重度） |
| `reference-integrity-checker` | 查引用是否真的支撑那句话，是否二手转引、超范围外推 | 引用问题列表 |
| `medical-english-precision-editor` | 只改英文精度，不动事实与结论边界 | 逐句修订 + 改动理由 |

> 第 3 个只对英文稿有用；中文稿跳过。

### 3. 投稿与审稿（3 个）

| 技能 | 作用 | 产出 |
|---|---|---|
| `target-journal-matcher` | 按主题、设计、证据强度匹配期刊 | 候选期刊排序 + 理由 |
| `peer-review` | **审别人的稿** | 结构化评审意见 |
| `peer-review-response-drafter` | 写返修回复信 | 逐条回复草稿 |

### 4. 边界写作（1 个）

| 技能 | 作用 | 产出 |
|---|---|---|
| `study-limitations-drafter` | 把局限写得诚实但不自我否定 | 局限性段落 |

---

## 三、推荐使用顺序

```
有数据
  │
  ├─ introduction-logic-builder ──→ introduction-section-writer
  ├─ methods-section-writer
  ├─ results-section-structurer ──→ results-section-writer
  ├─ discussion-composer
  ├─ study-limitations-drafter
  └─ title-and-abstract-optimizer
        │
        ▼
  reporting-guideline-compliance-checker
  reference-integrity-checker
        │
        ▼
  target-journal-matcher ──→ 投稿 ──→ peer-review-response-drafter
```

**关键**：`*-logic-builder` / `*-structurer` 负责「判断什么该写、按什么顺序写」，`*-section-writer` 负责「把判断写成句子」。跳过前一步直接写，产物通常退化成文献堆砌或图注堆砌。

---

## 四、与 `写作AI模版` 里另外两个模板的分工

| | 本目录技能 | `writing_engine\`（模板②） | `中国药房论文模板.md`（模板③） |
|---|---|---|---|
| 形态 | 指令文件 | Python 程序 | 填空提纲 |
| 管什么 | 论证、措辞、证据边界 | 数字溯源、图表、格式、导出 | 期刊结构与措辞 |
| 产出 | 对话里的文字 | md / tex / docx / pdf | 结构参照 |

三者配合：② 出骨架并校验数字 → 本目录技能改写文字 → ③ 校对结构与期刊要求 → ② 重跑校验。

---

## 五、4 个带脚本的技能

`discussion-composer`、`peer-review-response-drafter`、`study-limitations-drafter`、`target-journal-matcher` 目录下各有 `scripts/main.py`，可直接运行：

```powershell
$env:PYTHONIOENCODING='utf-8'
python scripts\main.py --help
```

Windows 下必须设 `PYTHONIOENCODING=utf-8`，否则会因 GBK 编码报 `UnicodeEncodeError`。

`target-journal-matcher` 另需 `pip install -r requirements.txt`。

---

## 六、未收录

- `find-redskills`、`redskill-preference`：技能商店的元技能，不属于写作
- `tcm-network-pharmacology`：网络药理学方法论，位于 `E:\learning-track\网络药理学\`
