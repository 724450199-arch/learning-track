#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal BibTeX reader + numbered citation rendering.

Why not bibtex: the DOCX and Markdown builds must carry the reference list too,
and pandoc silently drops ``\\bibliography{}``.  So citations are numbered in
order of first appearance and the list is emitted as plain text, which renders
identically in LaTeX, Word and Markdown.
"""
from __future__ import annotations

import re

CITE_RE = re.compile(r"\\cite[a-zA-Z]*\{([^}]*)\}")


def _blocks(text: str):
    i = 0
    while True:
        at = text.find("@", i)
        if at < 0:
            return
        brace = text.find("{", at)
        if brace < 0:
            return
        depth = 0
        j = brace
        while j < len(text):
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        yield text[at : j + 1]
        i = j + 1


def _fields(body: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in re.finditer(r"(\w+)\s*=\s*(\{(?:[^{}]|\{[^{}]*\})*\}|\"[^\"]*\"|[^,\n]+)", body):
        key = m.group(1).lower()
        val = m.group(2).strip()
        if val.startswith("{"):
            val = val[1:-1]
        elif val.startswith('"'):
            val = val[1:-1]
        out[key] = val
    return out


def parse(text: str) -> dict[str, dict]:
    entries: dict[str, dict] = {}
    for block in _blocks(text):
        head = re.match(r"@(\w+)\s*\{\s*([^,]+),", block)
        if not head:
            continue
        key = head.group(2).strip()
        entries[key] = _fields(block[head.end() :])
    return entries


def _plain(v: str) -> str:
    return re.sub(r"[{}]", "", v).strip()


def _first_author(author: str) -> str:
    if not author:
        return ""
    first = author.split(" and ")[0].strip()
    if "," in first:
        return first.split(",")[0].strip()
    tokens = first.split()
    if len(tokens) >= 3:  # corporate author, e.g. "US Food and Drug Administration"
        return first
    return tokens[-1] if tokens else first


def format_entry(e: dict) -> str:
    author_raw = e.get("author", "").strip()
    corporate = author_raw.startswith("{") and author_raw.endswith("}")
    if corporate:
        names = _plain(author_raw)
    else:
        author = _first_author(_plain(author_raw))
        n_authors = len([a for a in author_raw.split(" and ") if a.strip()])
        names = f"{author} et al" if n_authors > 1 else author
    title = _plain(e.get("title", "")).rstrip(".")
    journal = _plain(e.get("journal") or e.get("booktitle") or "")
    year = _plain(e.get("year", ""))
    volume = _plain(e.get("volume", ""))
    number = _plain(e.get("number", ""))
    pages = _plain(e.get("pages", "")).replace("--", "-")
    doi = _plain(e.get("doi", ""))

    bits = []
    if names:
        bits.append(names + ".")
    if title:
        bits.append(title + ".")
    if journal:
        bits.append(journal + ".")
    loc = year
    if volume:
        loc += f";{volume}"
        if number:
            loc += f"({number})"
        if pages:
            loc += f":{pages}"
    elif pages:
        loc += f":{pages}"
    if loc:
        bits.append(loc + ".")
    if doi:
        bits.append("doi:" + doi + ".")
    return " ".join(bits).replace("..", ".")


def number(parts: dict[str, str], entries: dict[str, dict]) -> tuple[dict[str, str], list[str]]:
    order: list[str] = []

    def repl(m: re.Match) -> str:
        keys = [k.strip() for k in m.group(1).split(",") if k.strip()]
        nums = []
        for k in keys:
            if k not in order:
                order.append(k)
            nums.append(order.index(k) + 1)
        return "[" + ",".join(str(n) for n in nums) + "]"

    out = {}
    for name, text in parts.items():
        out[name] = CITE_RE.sub(repl, text)

    refs = []
    for k in order:
        if k in entries:
            refs.append(format_entry(entries[k]))
        else:
            refs.append(f"[missing reference: {k}]")
    return out, refs
