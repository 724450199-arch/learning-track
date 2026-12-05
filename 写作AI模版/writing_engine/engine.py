#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Writing engine: results.json -> validated LaTeX manuscript (+ docx/pdf).

Pipeline (the post-experiment part shared by AI-Scientist v1/v2 and HKUDS
AI-Researcher, re-implemented here as a standalone, auditable tool):

  evidence -> section drafts -> optional LLM rewrite -> validate -> assemble
  -> compile

No result is invented: numbers must come from results.json, citations must exist
in refs.bib, and figures must exist on disk.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import bib
import evidence
import latex
import llm
import md
import sections
import validate

SECTION_ORDER = [
    "abstract",
    "introduction",
    "related_work",
    "methods",
    "results",
    "discussion",
    "conclusion",
]

SYSTEM_PROMPT = (
    "You are a scientific manuscript writer. Rewrite the provided section in clear, "
    "formal academic English. HARD RULES: (1) use only numbers and facts present in "
    "EVIDENCE; never invent values, p-values, or sample sizes; (2) do not add citations; "
    "(3) do not claim efficacy or causality that the evidence does not support; "
    "(4) keep LaTeX syntax valid and output body text only, no preamble; "
    "(5) if a fact is missing, write [TBD]."
)

USER_TEMPLATE = """SECTION: {name}

EVIDENCE (authoritative, do not contradict):
{evidence}

ANCHOR DRAFT (improve, keep facts):
{draft}
"""

REVIEW_TEMPLATE = """Review the section below against the EVIDENCE.
List concrete problems (unsupported numbers, overclaims, missing logic) and then
return a corrected version. Keep LaTeX body only.

SECTION: {name}
EVIDENCE:
{evidence}

TEXT:
{text}
"""


def build_parts(data: dict, backend: str, review: bool) -> tuple[dict[str, str], bool]:
    parts: dict[str, str] = {}
    used_llm = False
    ev = evidence.evidence_block(data)
    for name in SECTION_ORDER:
        text = sections.draft(name, data)
        if backend == "openai" and llm.available():
            used_llm = True
            text = llm.chat(
                SYSTEM_PROMPT,
                USER_TEMPLATE.format(name=name, evidence=ev, draft=text),
            )
            if review:
                text = llm.chat(
                    SYSTEM_PROMPT,
                    REVIEW_TEMPLATE.format(name=name, evidence=ev, text=text),
                )
        parts[name] = text
    return parts, used_llm


def compile_outputs(tex_path: Path, outdir: Path, mode: str, md_path: Path | None = None) -> list[str]:
    logs = []
    pandoc = shutil.which("pandoc")
    if mode in ("docx", "both", "all"):
        if pandoc:
            # Prefer Markdown: it carries explicit "Table 1." / "Figure 1." captions,
            # which the LaTeX -> docx path loses.
            source = md_path if (md_path and md_path.exists()) else tex_path
            docx = outdir / "manuscript.docx"
            try:
                subprocess.run(
                    [pandoc, str(source), "-o", str(docx)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                logs.append(f"[OK] {docx}")
            except subprocess.CalledProcessError as e:
                logs.append(f"[WARN] docx failed: {(e.stderr or '')[:200]}")
        else:
            logs.append("[WARN] pandoc not found; skipped docx")
    if mode in ("pdf", "both", "all"):
        engine = shutil.which("xelatex") or shutil.which("pdflatex")
        if not engine:
            logs.append("[WARN] no LaTeX engine (xelatex/pdflatex); skipped pdf")
        else:
            for _ in range(2):
                subprocess.run(
                    [engine, "-interaction=nonstopmode", tex_path.name],
                    cwd=outdir,
                    capture_output=True,
                    text=True,
                )
            pdf = outdir / (tex_path.stem + ".pdf")
            logs.append(f"[OK] {pdf}" if pdf.exists() else "[WARN] pdf not produced")
    return logs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Results -> validated manuscript")
    ap.add_argument("--results", required=True, help="results.json")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--figdir", default=None)
    ap.add_argument("--bib", default=None, help="refs.bib (default: bundled empty)")
    ap.add_argument("--backend", choices=["template", "openai"], default="template")
    ap.add_argument("--review", action="store_true", help="one LLM review/rewrite pass")
    ap.add_argument(
        "--compile",
        choices=["none", "md", "docx", "pdf", "both", "all"],
        default="docx",
        help="md = editable markdown, docx = Word, pdf = needs a LaTeX engine, all = md+docx+pdf",
    )
    ap.add_argument("--author", default=None)
    ap.add_argument("--disclosure", default="", help="Disclosure text (required for LLM mode)")
    ap.add_argument("--allow-tbd", action="store_true", help="Downgrade remaining [TBD] to warnings (draft mode)")
    args = ap.parse_args(argv)

    data = evidence.load(Path(args.results))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    parts, used_llm = build_parts(data, args.backend, args.review)

    bib_path = Path(args.bib) if args.bib else Path(__file__).parent / "templates" / "refs.bib"
    bib_text = bib_path.read_text(encoding="utf-8") if bib_path.exists() else ""

    parts_raw = dict(parts)
    entries = bib.parse(bib_text)
    parts, references = bib.number(parts, entries)

    meta = dict(data.get("meta", {}))
    if args.author:
        meta["author"] = args.author
    meta.setdefault("author", "Anonymous")

    figures = []
    for f in data.get("figures", []) if isinstance(data.get("figures"), list) else []:
        if f.get("path"):
            figures.append({"path": Path(f["path"]), "caption": f.get("caption", Path(f["path"]).stem)})
    if args.figdir:
        for p in sorted(Path(args.figdir).glob("*")):
            if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".pdf"}:
                figures.append({"path": p, "caption": p.stem.replace("_", " ")})

    tables = []
    for t in data.get("tables", []) if isinstance(data.get("tables"), list) else []:
        tables.append(
            {
                "path": t.get("path", ""),
                "caption": t.get("caption", ""),
                "max_rows": t.get("max_rows", 20),
            }
        )

    disclosure = args.disclosure
    if used_llm and not disclosure:
        disclosure = (
            "This manuscript draft was generated with the assistance of a large language "
            "model using the writing engine in this repository. All numerical values were "
            "restricted to the provided results file and validated automatically; the "
            "authors remain responsible for the content."
        )

    tex = latex.build(
        meta, parts, tables=tables, figures=figures, disclosure=disclosure, references=references
    )
    tex_path = outdir / "manuscript.tex"
    tex_path.write_text(tex, encoding="utf-8")

    md_path = outdir / "manuscript.md"
    if args.compile in ("md", "docx", "both", "all"):
        md_text = md.build(
            meta, parts, tables=tables, figures=figures, disclosure=disclosure, references=references
        )
        md_path.write_text(md_text, encoding="utf-8")
        print(f"[OK] {md_path}")

    tex_check = latex.build(
        meta, parts, tables=tables, figures=figures, disclosure=disclosure, references=None
    )
    rep = validate.validate(
        tex_check,
        data,
        bib_text,
        outdir,
        used_llm,
        allow_tbd=args.allow_tbd,
        cite_text="\n".join(parts_raw.values()),
    )
    (outdir / "validation_report.md").write_text(validate.as_markdown(rep), encoding="utf-8")

    print(f"[OK] {tex_path}")
    print(f"[{'PASS' if rep.ok else 'FAIL'}] validation: {len(rep.errors)} errors, {len(rep.warnings)} warnings")
    for line in compile_outputs(tex_path, outdir, args.compile, md_path=md_path):
        print(line)
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
