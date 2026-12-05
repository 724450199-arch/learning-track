# paper_generator — 网络药理学中英文论文/报告生成骨架

> 目的：把**结构化结果数据**（JSON/CSV）稳定渲染成中英文 Markdown 初稿。  
> 原则：**不编造数据**。缺失字段统一输出 `【待补】` / `[TBD]`，防止幻觉混入论文。

## 适用场景
- 网络药理学（中药/中成药/小分子）：成分-靶点-PPI-富集-对接-MD-多组学
- 生物药适配版（如 siRNA）：可跳过 OB/DL/SwissADME/小分子对接，在 `drug_mode` 标注

## 目录
```
paper_generator/
  generate_paper.py          # 主脚本（stdlib，无第三方依赖）
  example/
    summary.json             # 数据 schema 示例（占位值，非真实结果）
    compounds.csv            # 可选
    targets_intersection.csv # 可选
    enrichment.csv           # 可选
    docking.csv              # 可选
  templates/                 # （预留）如需拆分大模板可放这里
```

## 用法
```powershell
# 生成中文 + 英文（最小）
python .\generate_paper.py --data .\example\summary.json --lang both --outdir .\example\out

# 绑定 CSV 表目录 + 图片目录 + 自动导出 docx
python .\generate_paper.py --data .\example\summary.json --lang both --outdir .\example\out `
  --datadir .\data --figdir .\figures --export docx

# 导出 docx + pdf（pdf 需要本机有 LaTeX/pdf 引擎）
python .\generate_paper.py --data .\example\summary.json --lang both --outdir .\example\out --export both
```

参数：
- `--data`：summary.json（必填）
- `--lang`：`zh|en|both`（默认 both）
- `--outdir`：输出目录
- `--datadir`：CSV 表目录（默认取 summary.json 所在目录）；会把 summary 里 `table_csv` 指向的表自动嵌入为 Markdown 表
- `--figdir`：图片目录（png/jpg/svg/webp）；按文件名数字排序自动编号插入“图1/2/3…”
- `--export`：`none|docx|pdf|both`，调用 `pandoc`（找不到则跳过并提示）
- `--max-rows`：每张 CSV 最多嵌入行数（默认 30）

输出：
- `manuscript_zh.md` / `manuscript_en.md`
- （可选）`manuscript_zh.docx` / `manuscript_en.docx` / `.pdf`

## 数据约定（summary.json）
见 `example/summary.json`。核心字段：
- `meta`: drug, drug_mode, disease, disease_scope, date, author_note
- `sources`: 各数据库/工具的 version/url/query_date
- `stage0_1_compounds`: 成分表（或指向 csv）
- `stage2_drug_targets` / `stage3_disease_targets`
- `stage4_intersection`
- `stage5_ppi` / `stage6_enrichment`
- `stage7_docking` / `stage8_md` / `stage9_multiomics`
- `limitations`: 必填，写局限与待验证点

## 与你现有脚本的关系
- 英克司兰项目的 `make_full_report.py` 是“项目定制版”（数据结构写死）。
- 本骨架是“通用模板版”：换一个课题只换 `summary.json` + csv，不改脚本。
- 真正出稿时：先跑完分析产出真实数据，再生成；**不要把示例占位值当结果**。
