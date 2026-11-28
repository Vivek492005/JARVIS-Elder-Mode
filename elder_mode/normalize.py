"""Hinglish normalisation — mirrors jarvis/brain/reflex.py in the main repo.

Hindi verbs map to canonical verbs, filler words are stripped, Hindi number
words and Devanagari digits become digits. Matching is on the normalised
form, so "mere bete ko video call lagao", "beta ko call karo" and
"Rahul ko phone milao" all reach the same intent.
"""

from __future__ import annotations

import re

# Devanagari digits -> ASCII.
_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# Hindi number words -> digits (from the real reflex layer's approach).
HINDI_NUMBERS = {
    "ek": 1, "do": 2, "teen": 3, "chaar": 4, "paanch": 5, "chhe": 6,
    "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyaarah": 11, "baarah": 12,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "panch": 5, "chah": 6,
    "sat": 7, "ath": 8, "nau": 9, "dus": 10,
}

# Filler words the real reflex layer strips (bhai, yaar, please, ...).
FILLERS = {
    "jarvis", "bhai", "yaar", "please", "kripya", "zara", "suno", "are",
    "acha", "achha", "toh", "to", "na", "ji",
}

# Hindi verbs -> canonical verbs (same idea as HINGLISH_VERBS in reflex.py).
HINGLISH_VERBS = {
    "kholo": "open", "khol": "open", "khol de": "open", "khol do": "open",
    "band karo": "close", "band kar": "close",
    "lagao": "call", "laga": "call", "lagana": "call",
    "milao": "call", "mila": "call", "phone karo": "call",
    "padh": "read", "padho": "read", "sunao": "read", "suna": "read",
    "batao": "tell", "bata": "tell", "dikhao": "show", "dikha": "show",
    "yaad dila": "remind", "yaad dilao": "remind", "yaad dilana": "remind",
    "bhar": "pay", "bhar do": "pay", "pay kar": "pay", "jama kar": "pay",
}


def normalize(text: str) -> str:
    """Lowercase, convert digits, strip fillers, map Hinglish verbs."""
    text = text.strip().lower()
    text = text.translate(_DEVANAGARI_DIGITS)
    # Keep letters, digits and spaces only (drops ?, !, ., ,).
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()
    # Hindi number words -> digits (word-boundary safe).
    for word, num in HINDI_NUMBERS.items():
        text = re.sub(rf"\b{word}\b", str(num), text)
    # Multi-word verbs first (longest first), then single words.
    for phrase in sorted(HINGLISH_VERBS, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(phrase)}\b", HINGLISH_VERBS[phrase], text)
    words = [w for w in text.split() if w not in FILLERS]
    return " ".join(words)


def extract_time(text: str):
    """Parse a Hindi time expression from *normalised* text.

    Returns (kind, value) where kind is one of:
      ("clock", (hour, minute, day_offset)) — "kal subah 8 baje", "aaj shaam 6 baje"
      ("delta_minutes", n) — "1 minute me", "2 minute mein"
      ("delta_seconds", n) — "30 second me" (test/demo shortcut)
      None — no time found.
    """
    t = text
    # "30 second me" / "1 minute me" / "2 minute mein"
    m = re.search(r"\b(\d+)\s*(second|seconds)\s*(me|mein|main|baad)?\b", t)
    if m:
        return ("delta_seconds", int(m.group(1)))
    m = re.search(r"\b(\d+)\s*(minute|minutes|min)\s*(me|mein|main|baad)?\b", t)
    if m:
        return ("delta_minutes", int(m.group(1)))
    # "kal subah 8 baje" / "aaj shaam 6 baje" / "subah 8 baje" / "raat 9 baje"
    m = re.search(
        r"\b(kal|parso|aaj)?\s*(subah|dopahar|sham|shaam|raat)?\s*(\d{1,2})\s*(baje)?\b", t
    )
    if m and (m.group(1) or m.group(2) or m.group(3)):
        day_word, part, hour = m.group(1), m.group(2), int(m.group(3))
        if hour > 12 and part in ("subah", "sham", "shaam", "raat"):
            hour = hour  # already 24h-style, keep as-is
        elif part in ("sham", "shaam", "raat"):
            hour = hour + 12 if hour < 12 else hour
        elif part == "dopahar":
            hour = hour + 12 if hour < 12 else hour
        day_offset = 0
        if day_word == "kal":
            day_offset = 1
        elif day_word == "parso":
            day_offset = 2
        return ("clock", (hour % 24, 0, day_offset))
    return None
