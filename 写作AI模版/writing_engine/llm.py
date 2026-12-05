#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal OpenAI-compatible chat client (stdlib only).

Env vars:
  OPENAI_API_KEY   (required to enable LLM mode)
  OPENAI_BASE_URL  (default https://api.openai.com/v1)
  OPENAI_MODEL     (default gpt-4o-mini)
"""
from __future__ import annotations

import json
import os
import urllib.request


def available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def chat(system: str, user: str, temperature: float = 0.2, timeout: int = 120) -> str:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()
