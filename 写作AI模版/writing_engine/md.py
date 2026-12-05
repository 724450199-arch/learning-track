#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Markdown rendering (GFM) so the template can be edited directly in an editor.

Same content as the LaTeX build, but without escaping: useful for quick review
and for pasting into Word / Google Docs.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

_BLOCK = [
    (r"\\subsection\*?\{([^{}]*)\}", "\n\n### {}\n\n"),
    (r"\\section\*?\{([^{}]*)\}", "\n\n# {}\n\n"),
]

_SYMBOLS = [
    (r"\geq", "≥"), (r"\ge", "≥"), (r"\leq", "≤"), (r"\le", "≤"),
    (r"\times", "×"), (r"\pm", "±"), (r"\cdot", "·"),
    (r"\approx", "≈"), (r"\infty", "∞"), (r"\to", "→"), (r"\rightarrow", "→"),
    (r"\chi", "χ"), (r"\log", "log"), (r"\exp", "exp"),
    (r"\left", ""), (r"\right", ""),
    (r"\[", ""), (r"\]", ""), (r"\(", ""), (r"\)", ""),
]


def _clean(text: str) -> str:
    """Convert the small LaTeX subset used by sections.py into plain markdown."""
    s = text

    # verbatim first, so underscores inside survive
    s = re.sub(r"\\texttt\{([^{}]*)\}", r"`\1`", s)
    s = re.sub(r"\\mathrm\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\operatorname\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)

    for pattern, fmt in _BLOCK:
        s = re.sub(pattern, lambda m: fmt.format(m.group(1)), s)

    s = re.sub(r"\\textbf\{([^{}]*)\}", r"**\1**", s)
    s = re.sub(r"\\textit\{([^{}]*)\}", r"*\1*", s)
    s = re.sub(r"\\emph\{([^{}]*)\}", r"*\1*", s)
    s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
    s = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", s)

    for a, b in _SYMBOLS:
        s = s.replace(a, b)

    for a, b in [
        (r"\&", "&"),
        (r"\%", "%"),
        (r"\_", "_"),
        (r"\#", "#"),
        (r"\$", "$"),
        (r"\textbackslash{}", "\\"),
        (r"\textasciitilde{}", "~"),
        (r"\textasciicircum{}", "^"),
        ("``", "\u201c"),
        ("''", "\u201d"),
        ("---", "\u2014"),
        ("--", "\u2013"),
        ("$", ""),
    ]:
        s = s.replace(a, b)

    s = re.sub(r"\\([A-Za-z]+)", r"\1", s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"^[ \t]+", "", s, flags=re.M)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def _table(path: Path, caption: str, max_rows: int = 20) -> str:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        rows = []
        for i, row in enumerate(reader):
            if i >= max_rows:
                break
            rows.append([str(row.get(h, "")).replace("|", r"\|") for h in headers])
    if not headers:
        return ""
    lines = [
        f"**{caption}**",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def build(
    meta: dict,
    parts: dict[str, str],
    tables: list[dict] | None = None,
    figures: list[dict] | None = None,
    disclosure: str | None = None,
    references: list[str] | None = None,
) -> str:
    fig_label = meta.get("figure_label", "Figure")
    tab_label = meta.get("table_label", "Table")
    section_titles = meta.get("section_titles", {}) if isinstance(meta.get("section_titles"), dict) else {}

    out = [
        f"# {meta.get('title', '[TBD]')}",
        "",
        f"*{meta.get('author', 'Anonymous')}*  ",
        f"{meta.get('date', '')}",
        "",
        f"## {meta.get('abstract_title', 'Abstract')}",
        "",
        _clean(parts.get("abstract", "[TBD]")),
        "",
    ]
    for key, title in (
        ("introduction", "1. Introduction"),
        ("related_work", "2. Related Work"),
        ("methods", "3. Materials and Methods"),
        ("results", "4. Results"),
    ):
        out += [f"## {section_titles.get(key, title)}", "", _clean(parts.get(key, "[TBD]")), ""]

    for i, t in enumerate(tables or [], 1):
        p = Path(t.get("path", ""))
        if p.exists():
            cap = f"{tab_label} {i}. {t.get('caption', p.stem)}"
            out += [_table(p, cap, int(t.get("max_rows", 20))), ""]
    for i, f in enumerate(figures or [], 1):
        p = Path(f.get("path", ""))
        if p.exists():
            cap = f"{fig_label} {i}. {f.get('caption', p.stem)}"
            out += [f"![{cap}]({p.as_posix()})", ""]

    for key, title in (("discussion", "5. Discussion"), ("conclusion", "6. Conclusion")):
        out += [f"## {section_titles.get(key, title)}", "", _clean(parts.get(key, "[TBD]")), ""]

    if disclosure:
        out += [f"## {meta.get('disclosure_title', 'Disclosure')}", "", disclosure, ""]
    if references:
        out += [f"## {meta.get('references_title', 'References')}", ""]
        out += [f"{i}. {r}" for i, r in enumerate(references, 1)]
        out += [""]
    return "\n".join(out).rstrip() + "\n"
