"""Reflex intent matcher — local, no network, no keys.

Mirrors the real JARVIS reflex layer (``jarvis/brain/reflex.py``):
normalized text -> regex rules -> policy-gated action. Confidence:
regex hit = 1.0, fuzzy hit = difflib ratio. The router takes the reflex
path at confidence >= 0.85; anything lower falls through to the LLM
(System-2) when one is configured, otherwise to the honest "I didn't
understand" reply.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from .normalize import normalize

REFLEX_THRESHOLD = 0.85


@dataclass
class Match:
    intent: str
    confidence: float
    slots: dict


# Canonical example phrases per intent (fuzzy fallback + documentation).
# These are the exact Round 1 phrases plus the variants elders actually say.
CANONICAL = {
    "call_contact": [
        "mere bete ko video call lagao",
        "beta ko call karo",
        "rahul ko phone milao",
        "mere bete ko call lagao",
        "beti ko video call lagao",
        "doctor ko call karo",
    ],
    "read_bill": [
        "yeh bijli ka bill padh ke sunao",
        "bijli ka bill padh ke sunao",
        "bill kitna hai",
        "mera bill batao",
    ],
    "set_reminder": [
        "kal subah 8 baje dawai yaad dilana",
        "dawai yaad dilana",
        "kal subah dawai yaad dila do",
        "aaj shaam 6 baje dawai yaad dilana",
    ],
    "confirm_yes": ["haan", "ji haan", "haan kar do", "theek hai", "kar do"],
    "confirm_no": ["nahi", "nahin", "no", "mat karo", "ruk jao"],
    "help": ["madad", "help", "kya kar sakte ho", "kya bol sakte hain"],
    "repeat": ["phir se bolo", "dobara bolo", "repeat karo"],
    "stop": ["band karo", "ruk jao", "chup ho jao"],
    "show_audit": ["aaj kya hua", "aaj kya kiya", "kya kya kiya"],
}

# Contact words -> contact key in family.json (matched on normalised text).
CONTACT_WORDS = {
    "rahul": "rahul",
    "beta": "rahul",
    "bete": "rahul",
    "meera": "meera",
    "beti": "meera",
    "doctor": "doctor",
    "sharma": "doctor",
}


def _contact_slot(text: str) -> str | None:
    for word, key in CONTACT_WORDS.items():
        if re.search(rf"\b{re.escape(word)}\b", text):
            return key
    return None


def match(raw_text: str) -> Match:
    """Match raw user text to an intent. Never raises; returns unknown."""
    text = normalize(raw_text)
    if not text:
        return Match("unknown", 0.0, {})

    # --- Stage 1: regex rules on normalised text (confidence 1.0) ---
    # Yes / no — only meaningful as replies; the engine checks state first.
    # Note: "band karo" normalises to "close" (verb map), "theek hai" stays
    # intact — "theek" is deliberately NOT a filler word.
    if text in {"haan", "ha", "ji", "yes", "ok", "kar do", "bilkul",
                "theek hai", "haan kar do", "ji haan"}:
        return Match("confirm_yes", 1.0, {})
    if text in {"nahi", "nahin", "no", "mat karo", "ruk jao", "cancel"}:
        return Match("confirm_no", 1.0, {})
    if re.search(r"\b(madad|help)\b", text) or "kya kar sakte" in text:
        return Match("help", 1.0, {})
    if re.search(r"\b(phir se|dobara|repeat)\b", text):
        return Match("repeat", 1.0, {})
    if re.search(r"\b(close|chup)\b", text):
        return Match("stop", 1.0, {})
    if "aaj kya hua" in text or "aaj kya kiya" in text or "kya kya kiya" in text:
        return Match("show_audit", 1.0, {})

    # Call: needs a call verb AND (a contact word or "call" alone with context).
    if re.search(r"\b(call|phone|video)\b", text):
        slot = _contact_slot(text)
        return Match("call_contact", 1.0, {"contact": slot})
    # "beta ko lagao" — lagao normalises to "call", covered above. Bare
    # "mere bete ko" with no verb: still a call request in Elder Mode.
    if re.search(r"\b(beta|bete|beti|rahul|meera)\b", text) and "ko" in text.split():
        return Match("call_contact", 0.9, {"contact": _contact_slot(text)})

    # Bill: bill + read/tell, or "bill" with "kitna".
    if "bill" in text and re.search(r"\b(read|tell|show|kitna|sunao|padh)\b", text):
        return Match("read_bill", 1.0, {})
    if text in ("bill", "bijli ka bill", "mera bill"):
        return Match("read_bill", 1.0, {})

    # Reminder: dawai/remind (+ optional time).
    if re.search(r"\b(dawai|dava|remind|reminder|yaad)\b", text):
        return Match("set_reminder", 1.0, {})

    # --- Stage 2: fuzzy fallback (difflib, stdlib) ---
    best_intent, best_ratio = "unknown", 0.0
    for intent, examples in CANONICAL.items():
        for ex in examples:
            ratio = difflib.SequenceMatcher(None, text, normalize(ex)).ratio()
            if ratio > best_ratio:
                best_intent, best_ratio = intent, ratio
    if best_ratio >= REFLEX_THRESHOLD:
        slots = {}
        if best_intent == "call_contact":
            slots["contact"] = _contact_slot(text)
        return Match(best_intent, round(best_ratio, 2), slots)

    return Match("unknown", round(best_ratio, 2), {})
