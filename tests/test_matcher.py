"""Matcher unit tests — stdlib only, no pytest needed."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from elder_mode.matcher import match  # noqa: E402
from elder_mode.normalize import extract_time, normalize  # noqa: E402


def run_matcher_tests():
    cases = [
        ("normalize: verb map", normalize("mere bete ko video call lagao"),
         "mere bete ko video call call"),
        ("normalize: fillers", normalize("bhai yaar bill padh ke sunao please"),
         "bill read ke read"),
        ("normalize: hindi number", normalize("do minute me dawai yaad dilana"),
         "2 minute me dawai remind"),
        ("match: exact call phrase", match("mere bete ko video call lagao").intent,
         "call_contact"),
        ("match: call slot rahul", match("mere bete ko video call lagao").slots.get("contact"),
         "rahul"),
        ("match: call variant", match("Rahul ko phone milao").intent, "call_contact"),
        ("match: bill", match("yeh bijli ka bill padh ke sunao").intent, "read_bill"),
        ("match: bill kitna", match("bill kitna hai").intent, "read_bill"),
        ("match: reminder", match("kal subah 8 baje dawai yaad dilana").intent,
         "set_reminder"),
        ("match: haan", match("haan").intent, "confirm_yes"),
        ("match: theek hai", match("theek hai").intent, "confirm_yes"),
        ("match: nahi", match("nahi").intent, "confirm_no"),
        ("match: help", match("madad").intent, "help"),
        ("match: unknown", match("aaj mausam kaisa hai").intent, "unknown"),
        ("time: kal subah 8 baje", extract_time(normalize("kal subah 8 baje dawai yaad dilana")),
         ("clock", (8, 0, 1))),
        ("time: 30 second", extract_time(normalize("30 second me dawai yaad dilana")),
         ("delta_seconds", 30)),
        ("time: 1 minute", extract_time(normalize("1 minute me dawai yaad dilana")),
         ("delta_minutes", 1)),
    ]
    results = []
    for name, got, want in cases:
        ok = got == want
        results.append((name, ok, "" if ok else f"got {got!r}, want {want!r}"))
    return results


if __name__ == "__main__":
    for name, ok, detail in run_matcher_tests():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}  {detail}")
