# -*- coding: utf-8 -*-
"""分析 GalNAc–ASGPR 分子对接结果：亲和力、接触残基、氢键、图像。"""
from __future__ import annotations

import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Draw
from rdkit.Chem.Draw import rdMolDraw2D

BASE = Path(r"E:\learning-track\网络药理学\英克司兰_核心分析")
DOCK = BASE / "docking"
FIG = BASE / "figures"
FIG.mkdir(parents=True, exist_ok=True)
DOCK.mkdir(parents=True, exist_ok=True)

SRC = Path(r"C:\Users\yang\AppData\Local\Temp\opencode\dock_structs")
LIG_PDBQT = SRC / "NGA_out.pdbqt"
REC_PDBQT = SRC / "receptor.pdbqt"
LIG_SDF = SRC / "NGA.sdf"
CRYSTAL = SRC / "5JPV.pdb"

FONT = r"C:\Windows\Fonts\msyh.ttc"
if Path(FONT).exists():
    font_manager.fontManager.addfont(FONT)
    plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 160


def parse_pdbqt_models(path: Path):
    models = []
    cur = None
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("MODEL"):
            cur = {"atoms": [], "affinity": None, "rmsd_lb": None, "rmsd_ub": None}
        elif line.startswith("REMARK VINA RESULT:"):
            parts = line.split()
            try:
                cur["affinity"] = float(parts[3])
                cur["rmsd_lb"] = float(parts[4])
                cur["rmsd_ub"] = float(parts[5])
            except Exception:
                pass
        elif line.startswith(("ATOM", "HETATM")):
            if cur is None:
                cur = {"atoms": [], "affinity": None, "rmsd_lb": None, "rmsd_ub": None}
            name = line[12:16].strip()
            resn = line[17:20].strip()
            chain = line[21:22].strip()
            try:
                resi = int(line[22:26])
            except ValueError:
                resi = 0
            x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
            atype = line[77:79].strip() if len(line) > 77 else ""
            elem = re.sub(r"[^A-Za-z]", "", atype)[:1].upper() or name[:1].upper()
            cur["atoms"].append({
                "name": name, "resname": resn, "chain": chain, "resi": resi,
                "x": x, "y": y, "z": z, "type": atype, "element": elem,
            })
        elif line.startswith("ENDMDL") and cur is not None:
            models.append(cur)
            cur = None
    if cur is not None:
        models.append(cur)
    return models


lig_models = parse_pdbqt_models(LIG_PDBQT)
rec_models = parse_pdbqt_models(REC_PDBQT)
rec_atoms = rec_models[0]["atoms"] if rec_models else []

# 受体 PDBQT 没有 MODEL，parse 函数会漏掉；单独解析
if not rec_atoms:
    for line in REC_PDBQT.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith(("ATOM", "HETATM")):
            name = line[12:16].strip()
            resn = line[17:20].strip()
            chain = line[21:22].strip()
            try:
                resi = int(line[22:26])
            except ValueError:
                resi = 0
            x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
            atype = line[77:79].strip() if len(line) > 77 else ""
            elem = re.sub(r"[^A-Za-z]", "", atype)[:1].upper() or name[:1].upper()
            rec_atoms.append({
                "name": name, "resname": resn, "chain": chain, "resi": resi,
                "x": x, "y": y, "z": z, "type": atype, "element": elem,
            })

pose_rows = []
for i, m in enumerate(lig_models, 1):
    pose_rows.append({"pose": i, "affinity_kcal_mol": m["affinity"],
                      "rmsd_lb": m["rmsd_lb"], "rmsd_ub": m["rmsd_ub"]})
pose_df = pd.DataFrame(pose_rows)
pose_df.to_csv(DOCK / "dock_poses.csv", index=False, encoding="utf-8-sig")

best = lig_models[0]
lig_heavy = [a for a in best["atoms"] if a["element"] != "H"]
rec_heavy = [a for a in rec_atoms if a["element"] != "H"]

# 接触残基（4 Å）
contacts = {}
hbonds = []
for la in lig_heavy:
    for ra in rec_heavy:
        d = np.linalg.norm(np.array([la["x"], la["y"], la["z"]]) - np.array([ra["x"], ra["y"], ra["z"]]))
        if d <= 4.0:
            key = (ra["chain"], ra["resname"], ra["resi"])
            if key not in contacts or d < contacts[key]["min_dist"]:
                contacts[key] = {"chain": ra["chain"], "resname": ra["resname"],
                                 "resi": ra["resi"], "min_dist": d,
                                 "ligand_atom": la["name"]}
        if d <= 3.5 and la["element"] in ("N", "O") and ra["element"] in ("N", "O"):
            hbonds.append({"ligand_atom": la["name"], "receptor_atom": ra["name"],
                           "residue": f"{ra['resname']}{ra['resi']}", "chain": ra["chain"],
                           "distance": d})

contact_df = pd.DataFrame(sorted(contacts.values(), key=lambda x: x["min_dist"]))
contact_df.to_csv(DOCK / "contacts.csv", index=False, encoding="utf-8-sig")
hb_df = pd.DataFrame(hbonds).sort_values("distance") if hbonds else pd.DataFrame()
if not hb_df.empty:
    hb_df.to_csv(DOCK / "hbonds.csv", index=False, encoding="utf-8-sig")

# 与晶体 GAL 位置比较
def parse_pdb_atoms(path, resname=None, chain=None):
    out = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.startswith(("ATOM", "HETATM")):
            continue
        rn = line[17:20].strip()
        ch = line[21:22].strip()
        if resname and rn != resname:
            continue
        if chain and ch != chain:
            continue
        out.append(np.array([float(line[30:38]), float(line[38:46]), float(line[46:54])]))
    return np.array(out) if out else np.zeros((0, 3))

crystal_gal = parse_pdb_atoms(CRYSTAL, resname="GAL", chain="C")
lig_coords = np.array([[a["x"], a["y"], a["z"]] for a in lig_heavy])
crystal_center = crystal_gal.mean(axis=0) if len(crystal_gal) else None
lig_center = lig_coords.mean(axis=0)
center_dist = float(np.linalg.norm(lig_center - crystal_center)) if crystal_center is not None else None

# 图 1：亲和力
plt.figure(figsize=(7.5, 4.6))
colors = ["#0f766e" if i == 0 else "#94a3b8" for i in range(len(pose_df))]
plt.barh([f"Pose {i}" for i in pose_df["pose"]][::-1], pose_df["affinity_kcal_mol"][::-1], color=colors[::-1])
plt.xlabel("结合自由能 (kcal/mol)")
plt.title("GalNAc–ASGPR 分子对接：9 个结合构象")
plt.grid(axis="x", alpha=0.25)
for i, v in enumerate(pose_df["affinity_kcal_mol"][::-1]):
    plt.text(v - 0.03, i, f"{v:.2f}", va="center", ha="right", fontsize=8, color="white")
plt.tight_layout()
plt.savefig(FIG / "fig5_dock_affinity.png", bbox_inches="tight")
plt.close()

# 图 2：2D 结构
mol = Chem.MolFromMolFile(str(LIG_SDF), removeHs=True)
if mol:
    drawer = rdMolDraw2D.MolDraw2DCairo(900, 700)
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol, legend="GalNAc (N-acetyl-D-galactosamine)")
    drawer.FinishDrawing()
    (FIG / "fig6_ligand_2d.png").write_bytes(drawer.GetDrawingText())

# 图 3：结合口袋 3D
lig_center = lig_coords.mean(axis=0)
pocket = [a for a in rec_heavy if np.linalg.norm(np.array([a["x"], a["y"], a["z"]]) - lig_center) <= 9.0]
if pocket:
    fig = plt.figure(figsize=(9.5, 7.5))
    ax = fig.add_subplot(111, projection="3d")
    ax.scatter([a["x"] for a in pocket], [a["y"] for a in pocket], [a["z"] for a in pocket],
               s=12, c="#cbd5e1", alpha=0.55, label="ASGPR 口袋残基")
    for (ch, rn, ri), meta in contacts.items():
        atoms = [a for a in rec_heavy if a["chain"] == ch and a["resname"] == rn and a["resi"] == ri]
        if atoms:
            cx = np.mean([a["x"] for a in atoms]); cy = np.mean([a["y"] for a in atoms]); cz = np.mean([a["z"] for a in atoms])
            ax.scatter([cx], [cy], [cz], s=55, c="#f59e0b", alpha=0.95)
            ax.text(cx, cy, cz, f"{rn}{ri}", fontsize=7, color="#92400e")
    ax.scatter(lig_coords[:, 0], lig_coords[:, 1], lig_coords[:, 2],
               s=70, c="#dc2626", alpha=0.95, label="GalNAc 最佳构象")
    ax.set_xlabel("X (Å)"); ax.set_ylabel("Y (Å)"); ax.set_zlabel("Z (Å)")
    ax.set_title("GalNAc 在 ASGPR 碳水化合物识别域的结合口袋")
    ax.legend(loc="upper right", fontsize=8)
    plt.tight_layout()
    plt.savefig(FIG / "fig7_dock_pocket.png", bbox_inches="tight")
    plt.close()

summary = {
    "ligand": "GalNAc (N-acetyl-D-galactosamine, PDB CCD: NGA)",
    "receptor": "ASGPR CRD, PDB 5JPV chain A (GAL site)",
    "best_affinity_kcal_mol": float(pose_df.iloc[0]["affinity_kcal_mol"]),
    "poses": pose_df.to_dict(orient="records"),
    "contact_residues": contact_df.to_dict(orient="records"),
    "hbonds": hb_df.to_dict(orient="records") if not hb_df.empty else [],
    "center_distance_to_crystal_GAL_A": center_dist,
}
(DOCK / "dock_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

print("best affinity:", summary["best_affinity_kcal_mol"])
print("contacts:", contact_df[["resname", "resi", "min_dist"]].to_string(index=False))
print("hbonds:", len(hb_df))
print("center dist to crystal GAL:", center_dist)
print("figures:", [p.name for p in FIG.glob("fig[567]_*.png")])
