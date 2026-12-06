#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validators: numbers, citations, figures, placeholders, overclaim, disclosure.

These are the checks that make an auto-written manuscript reviewable rather than
merely fluent. Failures are reported, not silently fixed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from evidence import norm_num, number_set

PLACEHOLDER_RE = re.compile(r"\[TBD\]|(?<![A-Za-z])(?:TODO|XXX|待补)(?![A-Za-z])", re.IGNORECASE)
CITE_RE = re.compile(r"\\cite[a-z]*\{([^}]*)\}")
FIG_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}")
NUM_RE = re.compile(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?![\w.])")
YEAR_RE = re.compile(r"^(19|20)\d{2}$")

OVERCLAIM = [
    "proves",
    "proven",
    "cures",
    "cure",
    "conclusively demonstrates",
    "significantly" ,
    "first ever",
    "unprecedented",
]


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def _strip_tex(text: str) -> str:
    text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?", " ", text)
    text = re.sub(r"%.*", "", text)
    return text


def check_numbers(text: str, data: dict, rep: Report) -> None:
    allowed = number_set(data)
    body = re.split(r"\\section\*?\{References\}", text)[0]
    body = _strip_tex(body)
    body = CITE_RE.sub(" ", body)
    # numeric citation markers produced by bib.number() are generated, not data
    body = re.sub(r"\[\d+(?:\s*[,;\u2013-]\s*\d+)*\]", " ", body)
    body = FIG_RE.sub(" ", body)
    body = body.replace("--", " ").replace("\u2013", " ").replace("\u2014", " ")
    # scientific notation (e.g. q = 4.06e-48) would otherwise leak its exponent
    body = re.sub(r"\d+(?:\.\d+)?\s*[eE]\s*[-+]?\d+", " NUM ", body)
    # Chinese-style dates (2021 年 12 月 5 日) are not results
    body = re.sub(r"\d{4}\s*年(?:\s*\d{1,2}\s*月)?(?:\s*\d{1,2}\s*日)?", " DATE ", body)
    for m in NUM_RE.finditer(body):
        token = m.group(0)
        if YEAR_RE.match(token):
            continue
        n = norm_num(token)
        if n is None:
            continue
        # allow small integers used for enumerations / thresholds
        if n not in allowed and abs(float(n)) > 10:
            rep.warn(f"number not found in results: {token}")


def check_citations(text: str, bib_text: str, rep: Report) -> None:
    keys = set(re.findall(r"@\w+\{([^,]+),", bib_text))
    for group in CITE_RE.findall(text):
        for key in [k.strip() for k in group.split(",") if k.strip()]:
            if key not in keys:
                rep.error(f"citation key missing from refs.bib: {key}")


def check_figures(text: str, base_dir: Path, rep: Report) -> None:
    for group in FIG_RE.findall(text):
        p = Path(group)
        if not p.is_absolute():
            p = base_dir / p
        if not p.exists():
            rep.error(f"figure not found: {group}")


def check_placeholders(text: str, rep: Report, allow: bool = False) -> None:
    hits = PLACEHOLDER_RE.findall(text)
    if hits:
        msg = f"placeholders remain: {len(hits)} (e.g. {hits[:3]})"
        if allow:
            rep.warn(msg)
        else:
            rep.error(msg)


def check_overclaim(text: str, rep: Report) -> None:
    low = text.lower()
    for phrase in OVERCLAIM:
        if phrase in low:
            rep.warn(f"possible overclaim: '{phrase}'")


def check_disclosure(text: str, llm_used: bool, rep: Report) -> None:
    if llm_used and "disclosure" not in text.lower():
        rep.error("LLM-generated draft lacks a Disclosure section")


def validate(
    tex_text: str,
    data: dict,
    bib_text: str,
    base_dir: Path,
    llm_used: bool,
    allow_tbd: bool = False,
    cite_text: str | None = None,
) -> Report:
    rep = Report()
    check_numbers(tex_text, data, rep)
    check_citations(cite_text if cite_text is not None else tex_text, bib_text, rep)
    check_figures(tex_text, base_dir, rep)
    check_placeholders(tex_text, rep, allow=allow_tbd)
    check_overclaim(tex_text, rep)
    check_disclosure(tex_text, llm_used, rep)
    return rep


def as_markdown(rep: Report) -> str:
    lines = ["# Validation report", ""]
    lines.append(f"- Status: **{'PASS' if rep.ok else 'FAIL'}**")
    lines.append(f"- Errors: {len(rep.errors)}")
    lines.append(f"- Warnings: {len(rep.warnings)}")
    lines.append("")
    if rep.errors:
        lines.append("## Errors")
        lines += [f"- {e}" for e in rep.errors]
        lines.append("")
    if rep.warnings:
        lines.append("## Warnings")
        lines += [f"- {w}" for w in rep.warnings]
        lines.append("")
    if rep.ok and not rep.warnings:
        lines.append("No issues detected.")
    return "\n".join(lines)
