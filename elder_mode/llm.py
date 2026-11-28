"""Optional LLM path — used ONLY when keys are present.

The three Elder Mode flows never need this. If neither HUGGINGFACE_API_KEY
nor DEEPSEEK_API_KEY is set, ask_llm() returns None immediately and the
engine uses its honest local fallback. No key is ever demanded at startup,
and no key is ever written to disk by this module.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.request

logger = logging.getLogger("elder_mode.llm")

SYSTEM_PROMPT = (
    "You are JARVIS, a voice companion for an elderly person in India. "
    "Reply in simple Hindi (Roman script), in at most two short sentences. "
    "You cannot take actions — only answer simply. If you do not know, say so."
)


def ask_llm(text: str) -> str | None:
    key = os.environ.get("HUGGINGFACE_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        return None
    if os.environ.get("HUGGINGFACE_API_KEY"):
        url = os.environ.get(
            "HUGGINGFACE_BASE_URL", "https://router.huggingface.co/v1"
        ) + "/chat/completions"
        model = os.environ.get("HUGGINGFACE_MODEL", "Qwen/Qwen2.5-72B-Instruct")
    else:
        url = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com") + (
            "/chat/completions"
        )
        model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "max_tokens": 120,
        "temperature": 0.3,
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:  # noqa: BLE001 — LLM failure must never break a flow
        logger.warning("LLM call failed, using local fallback: %s", exc)
        return None
