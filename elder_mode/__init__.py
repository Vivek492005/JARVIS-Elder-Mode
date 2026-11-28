"""Elder Mode prototype — JARVIS Elder Mode (Scaler x Wispr Flow, Round 2).

A voice-first Windows companion for elders who can't type. This package is a
small, self-contained build that mirrors the real JARVIS architecture:

* Reflex layer (``matcher.py``) — local phrase matching, no API round-trip,
  same design as ``jarvis/brain/reflex.py`` in the main repo (normalized text
  -> regex / fuzzy match -> policy-gated action; regex hit = 1.0, fuzzy hit =
  ratio; reflex path taken at confidence >= 0.85, else LLM if configured).
* Hinglish normalisation (``normalize.py``) — same idea as the real reflex
  layer: Hindi verbs map to canonical verbs, filler words are stripped,
  Hindi number words and Devanagari digits become digits.
* Policy gate + audit log (``engine.py`` / ``store.py``) — outward actions
  (calls, payments) always ask for a spoken confirmation first and are
  written to a plain-Hindi audit log, mirroring ``jarvis/policy/``.

Core runs on the standard library only. No API keys are needed for the three
Elder Mode flows; the optional LLM path (``llm.py``) is used only when keys
are present in the environment, and the app never demands a key at startup.
"""

__version__ = "0.1.0-elder-mode"
