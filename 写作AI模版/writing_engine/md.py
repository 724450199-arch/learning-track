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


def _clean(text: str) -> str:
    """Convert the small LaTeX subset used by sections.py into plain markdown."""
    s = text
    for pattern, fmt in _BLOCK:
        s = re.sub(pattern, lambda m: fmt.format(m.group(1)), s)
    s = re.sub(r"\\textbf\{([^{}]*)\}", r"**\1**", s)
    s = re.sub(r"\\textit\{([^{}]*)\}", r"*\1*", s)
    s = re.sub(r"\\emph\{([^{}]*)\}", r"*\1*", s)

    repl = [
        (r"\&", "&"),
        (r"\%", "%"),
        (r"\_", "_"),
        (r"\#", "#"),
        (r"\$", "$"),
        (r"\textbackslash{}", "\\"),
        (r"\textasciitilde{}", "~"),
        (r"\textasciicircum{}", "^"),
        (r"\\", ""),
        ("$", ""),
    ]
    for a, b in repl:
        s = s.replace(a, b)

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
) -> str:
    out = [
        f"# {meta.get('title', '[TBD]')}",
        "",
        f"*{meta.get('author', 'Anonymous')}*  ",
        f"{meta.get('date', '')}",
        "",
        "## Abstract",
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
        out += [f"## {title}", "", _clean(parts.get(key, "[TBD]")), ""]

    for t in tables or []:
        p = Path(t.get("path", ""))
        if p.exists():
            out += [_table(p, t.get("caption", p.stem)), ""]
    for f in figures or []:
        p = Path(f.get("path", ""))
        if p.exists():
            out += [f"![{f.get('caption', p.stem)}]({p.as_posix()})", ""]

    for key, title in (("discussion", "5. Discussion"), ("conclusion", "6. Conclusion")):
        out += [f"## {title}", "", _clean(parts.get(key, "[TBD]")), ""]

    if disclosure:
        out += ["## Disclosure", "", disclosure, ""]
    return "\n".join(out).rstrip() + "\n"
