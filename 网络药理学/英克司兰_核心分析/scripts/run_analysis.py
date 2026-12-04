# -*- coding: utf-8 -*-
"""英克司兰（Inclisiran）治疗高胆固醇血症/ASCVD 网络药理学核心分析。

数据源（均为公开 API，查询日期见报告）：
- Open Targets Platform GraphQL：疾病相关靶点
- Enrichr DisGeNET 基因集：疾病相关基因（补充）
- STRING：PCSK9 一阶互作蛋白 + PPI 网络
- g:Profiler：GO / KEGG 富集

说明：英克司兰是 GalNAc 偶联 siRNA，药物侧靶点为 PCSK9；
不进行 TCMSP 成分筛选、SwissADME、小分子对接。
"""
from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import networkx as nx
import numpy as np
import pandas as pd
import requests
from matplotlib_venn import venn2

BASE = Path(r"E:\learning-track\网络药理学\英克司兰_核心分析")
RAW = BASE / "raw"
DATA = BASE / "data"
FIG = BASE / "figures"
for p in (RAW, DATA, FIG):
    p.mkdir(parents=True, exist_ok=True)

TODAY = date.today().isoformat()

# 中文字体
FONT = r"C:\Windows\Fonts\msyh.ttc"
if Path(FONT).exists():
    font_manager.fontManager.addfont(FONT)
    plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

S = requests.Session()
S.headers.update({"User-Agent": "inclisiran-np-analysis/1.0"})

OT_URL = "https://api.platform.opentargets.org/api/v4/graphql"
STRING = "https://string-db.org/api/json"
ENRICHR = "https://maayanlab.cloud/Enrichr"
GPROFILER = "https://biit.cs.ut.ee/gprofiler/api/gost/profile/"

DISEASES = [
    ("HP_0003124", "Hypercholesterolemia", "高胆固醇血症"),
    ("MONDO_0005439", "Familial hypercholesterolemia", "家族性高胆固醇血症"),
    ("MONDO_0005311", "Atherosclerosis", "动脉粥样硬化"),
    ("MONDO_0005010", "Coronary artery disorder", "冠状动脉疾病"),
]
ENRICHR_TERMS = ["Hypercholesterolemia", "Atherosclerosis", "Coronary Artery Disease"]
DRUG = "英克司兰（Inclisiran）"
DRUG_TARGET = "PCSK9"


def get_json(url, params=None, timeout=45, retries=3):
    last = None
    for i in range(retries):
        try:
            r = S.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"GET failed {url}: {last}")


def post_json(url, payload, timeout=90, retries=3):
    last = None
    for i in range(retries):
        try:
            r = S.post(url, json=payload, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"POST failed {url}: {last}")


# ── 1. Open Targets 疾病靶点 ─────────────────────────────
ot_rows = []
for eid, ename, cname in DISEASES:
    q = (
        'query { disease(efoId: "' + eid + '") { id name '
        'associatedTargets(page: {index: 0, size: 200}) { '
        'count rows { score target { approvedSymbol approvedName } } } } }'
    )
    js = post_json(OT_URL, {"query": q})
    (RAW / f"opentargets_{eid}.json").write_text(
        json.dumps(js, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    dis = js["data"]["disease"]
    rows = dis["associatedTargets"]["rows"]
    print(f"[OT] {ename}: total={dis['associatedTargets']['count']}, fetched={len(rows)}")
    for row in rows:
        sym = (row.get("target") or {}).get("approvedSymbol")
        if not sym:
            continue
        ot_rows.append({
            "disease_id": eid,
            "disease": ename,
            "disease_cn": cname,
            "gene": sym,
            "gene_name": (row.get("target") or {}).get("approvedName", ""),
            "score": row.get("score"),
            "source": "OpenTargets",
        })

ot_df = pd.DataFrame(ot_rows)
ot_df.to_csv(DATA / "opentargets_disease_targets.csv", index=False, encoding="utf-8-sig")

# ── 2. Enrichr DisGeNET 疾病基因集 ───────────────────────
disgenet_rows = []
for term in ENRICHR_TERMS:
    try:
        r = S.get(
            f"{ENRICHR}/geneSetLibrary",
            params={"mode": "text", "libraryName": "DisGeNET", "term": term},
            timeout=45,
        )
        r.raise_for_status()
        text = r.text.strip()
        (RAW / f"enrichr_disgenet_{re.sub(r'[^A-Za-z0-9]+', '_', term)}.txt").write_text(
            text, encoding="utf-8"
        )
        if not text:
            print(f"[DisGeNET] {term}: empty")
            continue
        first = text.splitlines()[0]
        parts = first.split("\t")
        genes = [g.strip() for g in parts[3:] if g.strip()]
        print(f"[DisGeNET] {term}: {len(genes)} genes")
        for g in genes:
            disgenet_rows.append({
                "disease": term,
                "gene": g,
                "source": "DisGeNET(Enrichr)",
            })
    except Exception as e:  # noqa: BLE001
        print(f"[DisGeNET] {term}: ERROR {e}")

dg_df = pd.DataFrame(disgenet_rows)
dg_df.to_csv(DATA / "disgenet_disease_targets.csv", index=False, encoding="utf-8-sig")

# ── 3. 合并疾病靶点 ─────────────────────────────────────
disease_genes = set(ot_df["gene"].dropna()) | set(dg_df["gene"].dropna())
disease_genes.discard("")
print(f"[Disease] union targets = {len(disease_genes)}")

# ── 4. STRING：PCSK9 一阶互作蛋白 ───────────────────────
partners = get_json(
    f"{STRING}/interaction_partners",
    params={"identifiers": DRUG_TARGET, "species": 9606, "required_score": 700, "limit": 50},
)
(RAW / "string_pcsk9_partners.json").write_text(
    json.dumps(partners, ensure_ascii=False, indent=2), encoding="utf-8"
)
partner_rows = []
for x in partners:
    partner_rows.append({
        "gene": x.get("preferredName_B"),
        "string_id": x.get("stringId_B"),
        "score": x.get("score"),
    })
partner_df = pd.DataFrame(partner_rows).drop_duplicates("gene").sort_values("score", ascending=False)
partner_df.to_csv(DATA / "pcsk9_string_partners.csv", index=False, encoding="utf-8-sig")
print(f"[STRING] PCSK9 partners = {len(partner_df)}")

# 药物侧靶点 = PCSK9 + 一阶互作蛋白
drug_side = {DRUG_TARGET} | set(partner_df["gene"].dropna())
drug_side.discard("")

# ── 5. 交集 ─────────────────────────────────────────────
intersection = sorted(drug_side & disease_genes)
pd.DataFrame({"gene": intersection}).to_csv(
    DATA / "intersection_targets.csv", index=False, encoding="utf-8-sig"
)
print(f"[Intersection] {len(intersection)} genes: {intersection}")

# 网络节点：交集；若交集过小，补充 PCSK9 一阶互作中与疾病有直接证据的节点
network_genes = list(intersection)
if DRUG_TARGET not in network_genes:
    network_genes.append(DRUG_TARGET)
if len(network_genes) < 8:
    extra = [g for g in partner_df["gene"].tolist() if g in disease_genes and g not in network_genes]
    network_genes.extend(extra[: (8 - len(network_genes))])
network_genes = sorted(set(network_genes))

# ── 6. STRING PPI 网络 ─────────────────────────────────
edges_raw = get_json(
    f"{STRING}/network",
    params={
        "identifiers": "\r".join(network_genes),
        "species": 9606,
        "required_score": 400,
    },
)
(RAW / "string_ppi_network.json").write_text(
    json.dumps(edges_raw, ensure_ascii=False, indent=2), encoding="utf-8"
)
edge_rows = []
for e in edges_raw:
    a, b = e.get("preferredName_A"), e.get("preferredName_B")
    if a and b:
        edge_rows.append({"source": a, "target": b, "score": e.get("score")})
edge_df = pd.DataFrame(edge_rows).drop_duplicates()
edge_df.to_csv(DATA / "ppi_edges.csv", index=False, encoding="utf-8-sig")
print(f"[PPI] nodes={len(network_genes)}, edges={len(edge_df)}")

G = nx.Graph()
G.add_nodes_from(network_genes)
for _, r in edge_df.iterrows():
    G.add_edge(r["source"], r["target"], weight=float(r["score"]))
deg = dict(G.degree())
node_df = pd.DataFrame({
    "gene": list(G.nodes()),
    "degree": [deg[g] for g in G.nodes()],
    "in_drug_side": [g in drug_side for g in G.nodes()],
    "in_disease": [g in disease_genes for g in G.nodes()],
}).sort_values("degree", ascending=False)
node_df.to_csv(DATA / "ppi_nodes.csv", index=False, encoding="utf-8-sig")

# ── 7. g:Profiler 富集 ─────────────────────────────────
payload = {
    "organism": "hsapiens",
    "query": network_genes,
    "sources": ["GO:BP", "GO:CC", "GO:MF", "KEGG"],
    "user_threshold": 0.05,
    "all_results": False,
    "combined": False,
    "no_evidences": False,
}
gp = post_json(GPROFILER, payload)
(RAW / "gprofiler_enrichment.json").write_text(
    json.dumps(gp, ensure_ascii=False, indent=2), encoding="utf-8"
)
res = gp.get("result", [])
enr = pd.DataFrame(res)
if not enr.empty:
    enr["gene_ratio"] = enr["intersection_size"] / enr["query_size"]
    enr["neg_log10_p"] = -np.log10(enr["p_value"].clip(lower=1e-300))
    enr = enr.sort_values("p_value")
    keep = ["source", "native", "name", "p_value", "neg_log10_p", "intersection_size",
            "query_size", "term_size", "effective_domain_size", "gene_ratio", "intersections"]
    keep = [c for c in keep if c in enr.columns]
    enr[keep].to_csv(DATA / "enrichment_results.csv", index=False, encoding="utf-8-sig")
    print(f"[g:Profiler] significant terms = {len(enr)}")
else:
    print("[g:Profiler] no significant terms")

# ── 8. 图 1：Venn ──────────────────────────────────────
plt.figure(figsize=(7, 5.2))
venn2([drug_side, disease_genes], set_labels=("药物侧靶点\n(PCSK9 + STRING 一阶互作)", "疾病相关靶点"))
plt.title(f"英克司兰药物侧靶点 vs 高胆固醇血症/ASCVD 疾病靶点\n交集 {len(intersection)} 个", fontsize=12)
plt.tight_layout()
plt.savefig(FIG / "fig1_venn.png", bbox_inches="tight")
plt.close()

# ── 9. 图 2：PPI 网络 ─────────────────────────────────
if G.number_of_edges() > 0:
    plt.figure(figsize=(9.5, 7.5))
    pos = nx.spring_layout(G, seed=42, k=0.9, iterations=200)
    sizes = [300 + 260 * deg.get(n, 0) for n in G.nodes()]
    colors = ["#0f766e" if n in intersection else ("#f59e0b" if n in drug_side else "#64748b") for n in G.nodes()]
    nx.draw_networkx_edges(G, pos, alpha=0.35, width=1.0)
    nx.draw_networkx_nodes(G, pos, node_size=sizes, node_color=colors, alpha=0.9, linewidths=0.8, edgecolors="white")
    nx.draw_networkx_labels(G, pos, font_size=8, font_family="Microsoft YaHei")
    plt.title("PCSK9 核心 PPI 网络（STRING, confidence > 0.4）\n绿色=交集靶点；橙色=药物侧；灰色=扩展节点", fontsize=11)
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(FIG / "fig2_ppi.png", bbox_inches="tight")
    plt.close()

# ── 10. 图 3：富集气泡图/条形图 ───────────────────────
if not enr.empty:
    top = enr.sort_values("p_value").head(15).iloc[::-1]
    color_map = {"GO:BP": "#0f766e", "GO:CC": "#2563eb", "GO:MF": "#7c3aed", "KEGG": "#dc2626"}
    colors = [color_map.get(s, "#64748b") for s in top["source"]]
    plt.figure(figsize=(10, 7))
    plt.barh(top["name"], top["neg_log10_p"], color=colors, alpha=0.85)
    plt.xlabel("-log10(P value)")
    plt.title("GO / KEGG 富集分析（Top 15）")
    plt.grid(axis="x", alpha=0.25)
    plt.tight_layout()
    plt.savefig(FIG / "fig3_enrichment.png", bbox_inches="tight")
    plt.close()

# ── 11. 图 4：药物-靶点-通路网络 ──────────────────────
if not enr.empty:
    hubs = node_df.head(8)["gene"].tolist()
    terms = enr.sort_values("p_value").head(5)["name"].tolist()
    H = nx.Graph()
    H.add_node(DRUG, kind="drug")
    H.add_node(DRUG_TARGET, kind="target")
    H.add_edge(DRUG, DRUG_TARGET)
    for g in hubs:
        H.add_node(g, kind="target")
        H.add_edge(DRUG_TARGET, g)
    for t in terms:
        H.add_node(t, kind="pathway")
        for g in hubs[:4]:
            H.add_edge(g, t)
    plt.figure(figsize=(11, 8))
    pos = nx.spring_layout(H, seed=7, k=1.1)
    ncolors = {"drug": "#dc2626", "target": "#0f766e", "pathway": "#f59e0b"}
    nx.draw_networkx_edges(H, pos, alpha=0.35)
    for kind in ("drug", "target", "pathway"):
        nodes = [n for n in H.nodes() if H.nodes[n].get("kind") == kind]
        nx.draw_networkx_nodes(H, pos, nodelist=nodes, node_color=ncolors[kind], node_size=900 if kind != "pathway" else 650, alpha=0.9)
    nx.draw_networkx_labels(H, pos, font_size=7.5, font_family="Microsoft YaHei")
    plt.title("英克司兰—靶点—通路 网络（D-T-P）")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(FIG / "fig4_dtp.png", bbox_inches="tight")
    plt.close()

# ── 12. 结果汇总 JSON ─────────────────────────────────
summary = {
    "date": TODAY,
    "drug": DRUG,
    "drug_target": DRUG_TARGET,
    "disease_genes": len(disease_genes),
    "drug_side_genes": len(drug_side),
    "intersection_genes": intersection,
    "ppi_nodes": len(network_genes),
    "ppi_edges": len(edge_df),
    "top_hubs": node_df.head(10).to_dict(orient="records"),
    "enrichment_count": int(len(enr)),
}
(DATA / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print("[Done]", json.dumps(summary, ensure_ascii=False)[:800])
