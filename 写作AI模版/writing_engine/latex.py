#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LaTeX assembly: template filling, tables, figures, escaping."""
from __future__ import annotations

import csv
from pathlib import Path

from sections import tex_escape

TEMPLATE = Path(__file__).parent / "templates" / "article.tex"


def _table(path: Path, caption: str, max_rows: int = 20) -> str:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        rows = []
        for i, row in enumerate(reader):
            if i >= max_rows:
                break
            rows.append([tex_escape(row.get(h, "")) for h in headers])
    if not headers:
        return ""
    colspec = "l" * len(headers)
    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        rf"\caption{{{tex_escape(caption)}}}",
        rf"\begin{{tabular}}{{{colspec}}}",
        r"\toprule",
        " & ".join(tex_escape(h) for h in headers) + r" \\",
        r"\midrule",
    ]
    for r in rows:
        lines.append(" & ".join(r) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return "\n".join(lines)


def _figure(path: Path, caption: str, width: str = "0.8\\linewidth") -> str:
    return "\n".join(
        [
            r"\begin{figure}[htbp]",
            r"\centering",
            rf"\includegraphics[width={width}]{{{path.as_posix()}}}",
            rf"\caption{{{tex_escape(caption)}}}",
            r"\end{figure}",
        ]
    )


def build(
    meta: dict,
    parts: dict[str, str],
    tables: list[dict] | None = None,
    figures: list[dict] | None = None,
    disclosure: str | None = None,
    references: list[str] | None = None,
) -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    tpl = tpl.replace("%%TITLE%%", tex_escape(meta.get("title", "[TBD]")))
    tpl = tpl.replace("%%AUTHOR%%", tex_escape(meta.get("author", "Anonymous")))
    tpl = tpl.replace("%%DATE%%", tex_escape(meta.get("date", "")))
    tpl = tpl.replace("%%ABSTRACT%%", parts.get("abstract", "[TBD]"))
    abstract_title = meta.get("abstract_title")
    if abstract_title and abstract_title != "Abstract":
        tpl = tpl.replace("\\begin{abstract}", "\\section*{" + tex_escape(abstract_title) + "}")
        tpl = tpl.replace("\\end{abstract}", "")
    for key in ("introduction", "related_work", "methods", "results", "discussion", "conclusion"):
        tpl = tpl.replace(f"%%{key.upper()}%%", parts.get(key, "[TBD]"))

    titles = meta.get("section_titles") or {}
    for key, default in (
        ("introduction", "Introduction"),
        ("related_work", "Related Work"),
        ("methods", "Materials and Methods"),
        ("results", "Results"),
        ("discussion", "Discussion"),
        ("conclusion", "Conclusion"),
    ):
        if titles.get(key):
            tpl = tpl.replace(
                "\\section{" + default + "}", "\\section{" + tex_escape(titles[key]) + "}"
            )

    extra = []
    for t in tables or []:
        p = Path(t["path"])
        if p.exists():
            extra.append(_table(p, t.get("caption", p.stem), int(t.get("max_rows", 20))))
    for f in figures or []:
        p = Path(f["path"])
        if p.exists():
            extra.append(_figure(p, f.get("caption", p.stem)))
    tpl = tpl.replace("%%EXTRA%%", "\n\n".join(extra))

    if disclosure:
        tpl = tpl.replace(
            "%%DISCLOSURE%%",
            "\\section*{" + tex_escape(meta.get("disclosure_title", "Disclosure")) + "}\n"
            + tex_escape(disclosure),
        )
    else:
        tpl = tpl.replace("%%DISCLOSURE%%", "")

    if references:
        lines = [
            "\\section*{" + tex_escape(meta.get("references_title", "References")) + "}",
            r"\begin{enumerate}",
        ]
        lines += [r"\item " + tex_escape(r) for r in references]
        lines += [r"\end{enumerate}"]
        tpl = tpl.replace("%%REFERENCES%%", "\n".join(lines))
    else:
        tpl = tpl.replace("%%REFERENCES%%", "")
    return tpl
