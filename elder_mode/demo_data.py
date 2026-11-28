"""Demo family data — clearly marked SAMPLE data, not real people.

On first run, these files are copied into data/ if missing. The family can
replace them through the "Parivar setup" screen in the GUI. Phone numbers
are placeholders (99999-series) — the call flow opens the contact's
WhatsApp link; nothing is ever dialled by the prototype itself.
"""

from __future__ import annotations

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

SAMPLE_FAMILY = {
    "_note": "DEMO PARIVAR — sample data. Parivar setup mein apna parivar bharein.",
    "contacts": [
        {
            "key": "rahul",
            "name": "Rahul",
            "relation": "beta",
            "phone": "+91 99999 11111",
            "call_url": "https://wa.me/919999911111",
        },
        {
            "key": "meera",
            "name": "Meera",
            "relation": "beti",
            "phone": "+91 99999 22222",
            "call_url": "https://wa.me/919999922222",
        },
        {
            "key": "doctor",
            "name": "Dr. Sharma",
            "relation": "doctor",
            "phone": "+91 99999 33333",
            "call_url": "https://wa.me/919999933333",
        },
    ],
    "medicines": [
        {"name": "BP ki dawai", "time": "08:00"},
        {"name": "Sugar ki dawai", "time": "21:00"},
    ],
}

SAMPLE_BILL = {
    "_note": "DEMO BILL — sample data. Asli bill Parivar setup / bill.json mein badlein.",
    "type": "Bijli ka bill",
    "amount": 1240,
    "due": "5 December 2026",
    "consumer_no": "DEMO-100245",
    "status": "unpaid",
    "payment_url": "",
}


def ensure_demo_data() -> None:
    """Seed data/ with sample files only if they do not exist yet."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    family_path = DATA_DIR / "family.json"
    if not family_path.exists():
        family_path.write_text(
            json.dumps(SAMPLE_FAMILY, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    bill_path = DATA_DIR / "bill.json"
    if not bill_path.exists():
        bill_path.write_text(
            json.dumps(SAMPLE_BILL, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    reminders_path = DATA_DIR / "reminders.json"
    if not reminders_path.exists():
        reminders_path.write_text("[]", encoding="utf-8")
