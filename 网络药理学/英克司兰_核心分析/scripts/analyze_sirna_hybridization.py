# -*- coding: utf-8 -*-
"""英克司兰 siRNA–PCSK9 mRNA 杂交分析（阶段 7 的序列层面验证）。

- 药物实体：Inclisiran 正义链 21 nt / 反义链 23 nt（3' 端 2 nt 突出）
- 反义链与 PCSK9 mRNA（NM_174936.4）靶位点完全互补
- 计算 GC、Tm、双链 ΔG（ViennaRNA duplexfold）
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import matplotlib.patches as mpatches
import requests
import RNA
from Bio.SeqUtils import MeltingTemp as mt

BASE = Path(r"E:\learning-track\网络药理学\英克司兰_核心分析")
RAW = BASE / "raw"
DATA = BASE / "data"
FIG = BASE / "figures"
for p in (RAW, DATA, FIG):
    p.mkdir(parents=True, exist_ok=True)

FONT = r"C:\Windows\Fonts\msyh.ttc"
if Path(FONT).exists():
    font_manager.fontManager.addfont(FONT)
    plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 160

# ── 1. 药物实体序列 ─────────────────────────────────────
# 正义链（passenger, 21 nt, 5'→3'），第 11 位为 dT
SENSE = "CUAGACCUGUTUUGCUUUUGU"          # 21 nt
# 反义链（guide, 23 nt, 5'→3'），3' 端 AA 为 2 nt 突出
ANTISENSE = "ACAAAAGCAAAACAGGUCUAGAA"    # 23 nt
GUIDE_CORE = ANTISENSE[:21]              # 与 mRNA 互补的 21 nt

assert len(SENSE) == 21, len(SENSE)
assert len(ANTISENSE) == 23, len(ANTISENSE)

# ── 2. 获取 PCSK9 mRNA ──────────────────────────────────
mrna_path = RAW / "PCSK9_NM_174936.4.fasta"
if mrna_path.exists():
    fasta = mrna_path.read_text(encoding="utf-8")
else:
    r = requests.get(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
        params={"db": "nuccore", "id": "NM_174936.4", "rettype": "fasta", "retmode": "text"},
        timeout=60,
    )
    r.raise_for_status()
    fasta = r.text
    mrna_path.write_text(fasta, encoding="utf-8")

mrna = "".join(l.strip() for l in fasta.splitlines() if not l.startswith(">")).upper().replace("T", "U")

# ── 3. 靶位点定位 ──────────────────────────────────────
def revcomp_rna(s: str) -> str:
    return s.translate(str.maketrans("ACGU", "UGCA"))[::-1]

target = revcomp_rna(GUIDE_CORE)   # mRNA 上的靶序列
pos = mrna.find(target)
print(f"[mRNA] length={len(mrna)} nt")
print(f"[target] {target}  found at 1-based position {pos + 1 if pos >= 0 else 'NOT FOUND'}")

# 上下文
ctx_start = max(0, pos - 10)
ctx_end = min(len(mrna), pos + len(target) + 10)
context = mrna[ctx_start:ctx_end]

# ── 4. 双链热力学 ──────────────────────────────────────
def duplex_energy(a: str, b: str):
    fc = RNA.fold_compound(f"{a}&{b}")
    # duplexfold 需要分开两条链
    res = RNA.duplexfold(a, b)
    return res.energy, res.structure

dg_mrna, struct_mrna = duplex_energy(ANTISENSE, target)
dg_sirna, struct_sirna = duplex_energy(SENSE, ANTISENSE)

# Tm（最近邻，DNA 近似；siRNA 为 RNA，用 RNA 参数近似）
tm_nn = mt.Tm_NN(SENSE.replace("U", "T"), nn_table=mt.RNA_NN1, Na=50, Mg=0, dnac1=250, dnac2=250)
tm_wallace = mt.Tm_Wallace(SENSE.replace("U", "T"))

seed = ANTISENSE[1:8]  # 种子区 nt 2-8
gc = 100 * (GUIDE_CORE.count("G") + GUIDE_CORE.count("C")) / len(GUIDE_CORE)

summary = {
    "drug": "Inclisiran (GalNAc-conjugated siRNA)",
    "sense_strand_21nt": SENSE,
    "antisense_strand_23nt": ANTISENSE,
    "guide_complementary_region": GUIDE_CORE,
    "seed_region_nt2_8": seed,
    "target_mrna": "PCSK9 NM_174936.4",
    "mrna_length_nt": len(mrna),
    "target_site_1based": pos + 1 if pos >= 0 else None,
    "target_sequence_mrna": target,
    "perfect_match": bool(pos >= 0),
    "gc_percent_guide": round(gc, 1),
    "tm_nn_C": round(tm_nn, 1),
    "tm_wallace_C": round(tm_wallace, 1),
    "dg_antisense_mrna_kcal_mol": round(dg_mrna, 2),
    "dg_sense_antisense_kcal_mol": round(dg_sirna, 2),
    "mrna_context": context,
    "mrna_context_start_1based": ctx_start + 1,
}
(DATA / "sirna_hybridization.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)

# ── 5. 图：杂交示意图 ──────────────────────────────────
fig, ax = plt.subplots(figsize=(12.5, 6.2))
ax.set_xlim(0, 100)
ax.set_ylim(0, 60)
ax.axis("off")

# 颜色
c_target = "#fde68a"
c_seed = "#fca5a5"
c_guide = "#0f766e"
c_sense = "#94a3b8"

# mRNA 靶序列（5'→3' 从左到右）
x0, y_mrna = 11, 40
dx = 3.4
ax.text(1.5, y_mrna + 4.5, "PCSK9 mRNA 5′", fontsize=11, weight="bold", color="#334155")
# 种子区对应 mRNA 3' 端第 14–20 位（0-based 13–19）
for i, ch in enumerate(target):
    ax.add_patch(mpatches.Rectangle((x0 + i * dx, y_mrna), dx - 0.4, 4.5,
                                    facecolor=c_seed if 13 <= i <= 19 else c_target,
                                    edgecolor="white", lw=0.8))
    ax.text(x0 + i * dx + (dx - 0.4) / 2, y_mrna + 2.2, ch, ha="center", va="center", fontsize=9)
ax.text(x0 + len(target) * dx + 1, y_mrna + 2.2, "3′", fontsize=10, va="center")

# 反义链（3'→5' 从左到右，与 mRNA 反向平行；3' 端 2 nt 突出在左侧）
y_guide = 33
ax.text(1.5, y_guide + 4.8, "Inclisiran 反义链 3′", fontsize=11, weight="bold", color=c_guide)
core_rev = ANTISENSE[:21][::-1]      # 21 nt 互补核心，按 3'→5' 显示
overhang = ANTISENSE[21:]            # 3' 端 2 nt 突出 (AA)
# 突出端置于互补核心左侧
for j, ch in enumerate(overhang[::-1]):
    bx = x0 - (len(overhang) - j) * dx
    ax.add_patch(mpatches.Rectangle((bx, y_guide), dx - 0.4, 4.5,
                                    facecolor="#cbd5e1", edgecolor="white", lw=0.8))
    ax.text(bx + (dx - 0.4) / 2, y_guide + 2.2, ch, ha="center", va="center",
            fontsize=9, color="#334155")
# 互补核心
for i, ch in enumerate(core_rev):
    ax.add_patch(mpatches.Rectangle((x0 + i * dx, y_guide), dx - 0.4, 4.5,
                                    facecolor=c_guide, edgecolor="white", lw=0.8))
    ax.text(x0 + i * dx + (dx - 0.4) / 2, y_guide + 2.2, ch, ha="center", va="center",
            fontsize=9, color="white")
ax.text(x0 + len(core_rev) * dx + 1, y_guide + 2.2, "5′", fontsize=10, va="center")
ax.text(x0 - len(overhang) * dx - 2.5, y_guide + 2.2, "3′", fontsize=10, va="center")

# 互补连线
for i in range(len(target)):
    ax.plot([x0 + i * dx + (dx - 0.4) / 2, x0 + i * dx + (dx - 0.4) / 2],
            [y_guide + 4.5, y_mrna], color="#64748b", lw=0.6, alpha=0.6)

# 种子区标注（guide nt 2–8 ↔ mRNA 0-based 13–19）
ax.annotate("种子区 (guide nt 2–8)", xy=(x0 + 16 * dx, y_guide - 0.5), xytext=(x0 + 8 * dx, 22),
            fontsize=9, color="#b91c1c",
            arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1))

# 切割位点（mRNA nt 10/11 之间）
cut_x = x0 + 10.5 * dx
ax.annotate("RISC 切割位点\n(mRNA nt 10/11 之间)", xy=(cut_x, y_mrna - 0.3), xytext=(x0 + 14 * dx, 6),
            fontsize=9, color="#7c3aed",
            arrowprops=dict(arrowstyle="->", color="#7c3aed", lw=1))

# 正义链（上方示意，3' 端 GalNAc）
y_sense = 49
ax.text(1.5, y_sense + 2.2, "正义链 5′", fontsize=10, weight="bold", color="#475569")
for i, ch in enumerate(SENSE):
    ax.add_patch(mpatches.Rectangle((x0 + i * dx, y_sense), dx - 0.4, 3.4,
                                    facecolor=c_sense, edgecolor="white", lw=0.6))
    ax.text(x0 + i * dx + (dx - 0.4) / 2, y_sense + 1.7, ch, ha="center", va="center",
            fontsize=8, color="white")
ax.text(x0 + len(SENSE) * dx + 1, y_sense + 1.7, "3′–GalNAc(L96)", fontsize=9, color="#0f766e", va="center")

ax.set_title("英克司兰反义链与 PCSK9 mRNA 靶位点完全互补（21 bp）\n"
             f"靶位点：mRNA {pos + 1}–{pos + len(target)} nt；ΔG = {dg_mrna:.2f} kcal/mol；GC = {gc:.0f}%",
             fontsize=12)

plt.tight_layout()
plt.savefig(FIG / "fig8_sirna_hybridization.png", bbox_inches="tight")
plt.close()

print("duplex ΔG antisense–mRNA:", dg_mrna, "kcal/mol")
print("duplex ΔG sense–antisense:", dg_sirna, "kcal/mol")
print("Tm(NN):", round(tm_nn, 1), "C; Tm(Wallace):", round(tm_wallace, 1), "C")
print("figure:", (FIG / "fig8_sirna_hybridization.png").name)
