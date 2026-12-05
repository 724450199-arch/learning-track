#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Evidence layer: load structured results and expose traceable numbers/text.

Design goal (borrowed from data-chained manuscripts): every number that appears
in the generated text must exist in the results file. We never invent values.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def flatten(obj: Any, prefix: str = "") -> Iterable[tuple[str, Any]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            yield from flatten(v, key)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from flatten(v, f"{prefix}[{i}]")
    else:
        yield prefix, obj


def norm_num(value: Any) -> str | None:
    """Normalise a numeric value to a comparable string."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        if f.is_integer():
            return str(int(f))
        return f"{f:.6g}"
    if isinstance(value, str):
        s = value.strip().replace(",", "").replace(" ", "")
        m = re.fullmatch(r"[-+]?\d+(?:\.\d+)?", s)
        if m:
            f = float(s)
            return str(int(f)) if f.is_integer() else f"{f:.6g}"
    return None


def number_set(data: dict) -> set[str]:
    out = set()
    for _, v in flatten(data):
        n = norm_num(v)
        if n is not None:
            out.add(n)
    return out


def get(data: dict, dotted: str, default: Any = None) -> Any:
    cur: Any = data
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def evidence_block(data: dict, max_items: int = 40) -> str:
    """Human/LLM readable evidence block: only facts from the results file."""
    lines = []
    meta = data.get("meta", {})
    for k in ("title", "drug", "disease", "date"):
        if meta.get(k):
            lines.append(f"- {k}: {meta[k]}")
    nums = data.get("numbers", {})
    if isinstance(nums, dict):
        lines.append("- numbers:")
        for k, v in list(nums.items())[:max_items]:
            lines.append(f"  - {k}: {v}")
    findings = data.get("findings", [])
    if isinstance(findings, list) and findings:
        lines.append("- findings:")
        for f in findings[:max_items]:
            lines.append(f"  - {f}")
    return "\n".join(lines) if lines else "- [TBD]"
