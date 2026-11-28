"""Data store — family, bill, reminders, audit log. JSON files, no database.

The audit log is plain Hindi, one line per action, mirroring the real
JARVIS audit log (``jarvis/policy/audit.py``): every outward action is
recorded with its time and whether it was confirmed first.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load(name: str, default):
    path = DATA_DIR / name
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def _save(name: str, data) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_family() -> dict:
    return _load("family.json", {"contacts": [], "medicines": []})


def save_family(data: dict) -> None:
    _save("family.json", data)


def load_bill() -> dict:
    return _load("bill.json", {})


def load_reminders() -> list:
    return _load("reminders.json", [])


def save_reminders(items: list) -> None:
    _save("reminders.json", items)


def log_audit(hindi_line: str) -> str:
    """Append one plain-Hindi audit line. Returns the full line."""
    stamp = datetime.now().strftime("%d %b %Y, %I:%M %p")
    line = f"{stamp} — {hindi_line}"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_DIR / "audit.log", "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return line


def read_audit_today() -> list[str]:
    """Today's audit lines (plain Hindi)."""
    path = DATA_DIR / "audit.log"
    if not path.exists():
        return []
    today = datetime.now().strftime("%d %b %Y")
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(today):
            lines.append(line)
    return lines
