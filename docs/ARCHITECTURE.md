# Elder Mode — architecture notes

## Why a separate small package (not the full JARVIS app)

The full JARVIS app (`~/workspace/jarvis-review`) is a large Windows
desktop app: Tkinter GUI + FastAPI HUD + Rumik/edge TTS + gesture stack +
skill marketplace. The Round 2 brief asks for **one core flow that works
end to end, not a full product** — so Elder Mode is a focused, stdlib-only
package that re-implements the three flows on JARVIS's proven patterns,
instead of dragging in the whole app and its keys/services.

## The three layers (same as real JARVIS)

1. **Reflex (fast path, local, free):** `normalize.py` + `matcher.py`.
   Normalised text -> regex rules (confidence 1.0) -> difflib fuzzy
   fallback (confidence = ratio). Reflex path taken at >= 0.85, exactly
   like `jarvis/brain/reflex.py` ("The router only takes the reflex path
   at confidence ≥ 0.85; anything lower goes to the LLM"). Hinglish verb
   mapping and filler stripping copy the real `HINGLISH_VERBS` approach.
2. **Policy gate (safety):** `engine.py` state machine. Outward actions
   (call, payment) sit in `awaiting_confirm` until a spoken "haan".
   Mirrors `jarvis/policy/command_policy.py`. The full app's kill switch
   and foreground guard are out of scope for this prototype; the audit
   log + confirmation-first design carry the safety story.
3. **System-2 (optional LLM):** `llm.py` answers open questions only,
   only when `HUGGINGFACE_API_KEY` / `DEEPSEEK_API_KEY` exist. It never
   takes actions, never runs at startup, and returns `None` with a clean
   environment — the engine then uses its honest local fallback.

## Data

JSON files in `data/`, seeded from `demo_data.py` on first run only.
`family.json` (contacts with WhatsApp call links + medicines),
`bill.json` (sample electricity bill), `reminders.json` (due/fired flags),
`audit.log` (plain-Hindi lines, one per action, with timestamps).

## The demo shortcut

"30 second me" / "N minute me" time expressions exist so the reminder
flow can be shown live in a demo or test without waiting hours. Real
phrases ("kal subah 8 baje") use the clock path. Both are parsed by
`normalize.extract_time()` and covered by tests.
