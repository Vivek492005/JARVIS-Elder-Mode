"""End-to-end flow tests — headless, no keys, no GUI, stdlib only.

Runs the three Elder Mode flows against a temp data dir and asserts the
audit log proves each step happened. The reminder is set 30 seconds out
so the whole suite finishes in ~40 seconds.
"""

from __future__ import annotations

import sys
import threading
import time
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from elder_mode import demo_data, store  # noqa: E402
from elder_mode.demo_data import SAMPLE_BILL, SAMPLE_FAMILY  # noqa: E402
from elder_mode.engine import Engine  # noqa: E402
from elder_mode.reminders import start_scheduler  # noqa: E402
from elder_mode.speaker import Speaker  # noqa: E402


def run_flow_tests(tmp: Path):
    results = []

    def check(name, cond, detail=""):
        results.append((name, bool(cond), "" if cond else detail))

    # Fresh demo data in the temp dir; capture browser opens instead of
    # launching a browser.
    store._save("family.json", SAMPLE_FAMILY)
    store._save("bill.json", SAMPLE_BILL)
    store._save("reminders.json", [])
    opened = []
    real_open = webbrowser.open
    webbrowser.open = lambda url, *a, **k: opened.append(url) or True

    said: list = []
    fired: list = []
    engine = Engine(Speaker(), on_say=said.append, on_reminder=fired.append)
    stop = threading.Event()
    start_scheduler(engine, stop)
    try:
        # No-keys startup: LLM must be off with a clean environment.
        import os
        os.environ.pop("HUGGINGFACE_API_KEY", None)
        os.environ.pop("DEEPSEEK_API_KEY", None)
        from elder_mode.llm import ask_llm
        check("no-keys: LLM off", ask_llm("hello") is None)

        # Flow 1 — video call: phrase -> confirm -> "haan" -> call opens.
        r1 = engine.handle("mere bete ko video call lagao")
        check("call: asks confirmation", "Rahul ko video call lagau?" in r1, r1)
        check("call: state awaiting_confirm", engine.state == "awaiting_confirm")
        r2 = engine.handle("haan")
        check("call: opens call link", "Call khol raha hoon" in r2, r2)
        check("call: browser opened wa.me", opened == ["https://wa.me/919999911111"], str(opened))

        # Flow 1b — "nahi" cancels.
        engine.handle("mere bete ko video call lagao")
        r3 = engine.handle("nahi")
        check("call: nahi cancels", "call nahi lagayi" in r3, r3)

        # Flow 2 — bill: read -> amount spoken -> decline payment.
        r4 = engine.handle("yeh bijli ka bill padh ke sunao")
        check("bill: amount spoken", "1,240" in r4, r4)
        check("bill: asks before payment", "Bill bhar du?" in r4, r4)
        check("bill: state awaiting_confirm", engine.state == "awaiting_confirm")
        r5 = engine.handle("nahi")
        check("bill: nahi blocks payment", "bill nahi bhara" in r5, r5)

        # Flow 2b — bill read again, confirm payment (demo mode, no money).
        engine.handle("yeh bijli ka bill padh ke sunao")
        r6 = engine.handle("haan")
        check("bill: payment recorded (demo)", "demo mode" in r6.lower(), r6)

        # Flow 3 — reminder: set 30s out, wait for it to fire, acknowledge.
        r7 = engine.handle("30 second me dawai yaad dilana")
        check("reminder: set confirmed", "yaad dilaunga" in r7, r7)
        deadline = time.time() + 45
        while not fired and time.time() < deadline:
            time.sleep(1)
        check("reminder: fired on time", bool(fired), "no fire in 45s")
        check("reminder: asks dawai li", any("Dawai le li?" in s for s in said),
              str(said[-3:]))
        r8 = engine.handle("haan")
        check("reminder: ack accepted", "Bahut badhiya" in r8, r8)

        # Audit log proves every step (plain Hindi).
        audit = (tmp / "audit.log").read_text(encoding="utf-8")
        for needle, label in [
            ("video call lagayi", "audit: call logged"),
            ("Bill padh ke sunaya", "audit: bill read logged"),
            ("bhugtan darj", "audit: payment logged"),
            ("Reminder lagaya", "audit: reminder set logged"),
            ("Reminder baja", "audit: reminder fired logged"),
            ("Dawai li", "audit: medicine taken logged"),
        ]:
            check(label, needle in audit, f"missing {needle!r}")

        # Help + unknown fallback.
        r9 = engine.handle("madad")
        check("help: lists 3 flows", "teen kaam" in r9, r9)
        r10 = engine.handle("aaj mausam kaisa hai")
        check("unknown: honest fallback", "samajh nahi paya" in r10, r10)
    finally:
        stop.set()
        webbrowser.open = real_open
    return results


if __name__ == "__main__":
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="elder-mode-test-"))
    store.DATA_DIR = tmp
    demo_data.DATA_DIR = tmp
    for name, ok, detail in run_flow_tests(tmp):
        print(f"  {'PASS' if ok else 'FAIL'}  {name}  {detail}")
