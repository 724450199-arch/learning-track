#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一条命令跑完：summary.json -> results.json -> 写作引擎 -> docx/pdf。

用法：
    python run_pipeline.py --summary ..\\英克司兰_核心分析\\data\\summary.json ^
        --outdir ..\\英克司兰_核心分析\\paper_out --disease 高胆固醇血症

脚本能做到的到此为止：它负责“把结果变成稿子”。
Skill（RedSkill 写作技能）是给 AI 的指令文件，不是可执行程序，
Python 无法调用，只能由会话里的 agent 读取后按规则改写文本。
因此脚本最后会打印 NEXT_STEPS，告诉 agent 下一步该加载哪几个 skill。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = Path(r"E:\learning-track\写作AI模版\writing_engine\engine.py")
PYTHON = Path(sys.executable)


def run(cmd: list[str], env: dict) -> int:
    print("$", " ".join(str(c) for c in cmd))
    return subprocess.call(cmd, env=env)


def main() -> None:
    ap = argparse.ArgumentParser(description="网药分析 -> 论文稿")
    ap.add_argument("--summary", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--disease", default="[TBD]")
    ap.add_argument("--title", default=None)
    ap.add_argument("--language", default="zh", choices=["zh", "en"])
    ap.add_argument("--bib", default=None)
    ap.add_argument("--figdir", default=None)
    ap.add_argument("--inputs", default=None, help="可选 JSON：text/findings/numbers/tables/sections_dir")
    ap.add_argument("--compile", default="all", choices=["md", "docx", "pdf", "both", "all"])
    ap.add_argument("--no-engine", action="store_true", help="只生成 results.json")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    results = outdir / "results.json"

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    # 1) 结果契约
    if run(
        [
            str(PYTHON),
            str(HERE / "to_results.py"),
            "--summary", args.summary,
            "--out", str(results),
            "--disease", args.disease,
            "--language", args.language,
            *(["--title", args.title] if args.title else []),
            *(["--figdir", args.figdir] if args.figdir else []),
            *(["--inputs", args.inputs] if args.inputs else []),
        ],
        env,
    ) != 0:
        sys.exit("[FAIL] to_results.py")

    if args.no_engine:
        return

    # 2) 写作引擎
    cmd = [
        str(PYTHON), str(ENGINE),
        "--results", str(results),
        "--outdir", str(outdir),
        "--compile", args.compile,
        "--allow-tbd",
    ]
    if args.bib:
        cmd += ["--bib", args.bib]
    if run(cmd, env) != 0:
        sys.exit("[FAIL] engine.py")

    # 3) 无 LaTeX 引擎时用 Word 导出 PDF
    docx = outdir / "manuscript.docx"
    pdf = outdir / "manuscript.pdf"
    if docx.exists() and not pdf.exists():
        ps = (
            "$w=New-Object -ComObject Word.Application;$w.Visible=$false;"
            f"$d=$w.Documents.Open('{docx}', $false, $true);"
            f"$d.SaveAs([ref]'{pdf}', [ref]17);$d.Close();$w.Quit()"
        )
        if subprocess.call(
            ["powershell", "-NoProfile", "-Command", ps],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ) == 0 and pdf.exists():
            print(f"[OK] {pdf}")

    # 4) 交回给 agent 的下一步
    data = json.loads(results.read_text(encoding="utf-8"))
    sdir = data.get("sections_dir")
    authored = bool(sdir) and Path(sdir).is_dir()
    missing = [] if authored else [
        k for k, v in data.get("text", {}).items() if str(v) == "[TBD]"
    ]
    print("\n" + "=" * 62)
    print("NEXT_STEPS (由 AI 执行，脚本无法调用 skill)")
    print("=" * 62)
    if authored:
        print(f"+ 正文来自人工/agent 撰写的分节：{sdir}")
    if missing:
        print(f"! text 字段仍为 [TBD]：{', '.join(missing)}")
        print("  需先补齐背景/缺口/既往研究，再重新生成。")
    print("建议加载的 skill：")
    print("  - results-section-writer        重写结果段（保住证据边界）")
    print("  - introduction-logic-builder    先出背景-缺口-目的逻辑")
    print("  - title-and-abstract-optimizer  优化标题与摘要")
    print("  - reporting-guideline-compliance-checker  按 STROBE 查缺项")
    print("  - target-journal-matcher        选刊")
    print(f"\n产物目录：{outdir}")


if __name__ == "__main__":
    main()
