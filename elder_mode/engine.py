"""Elder Mode dialogue engine — the three flows, confirmations, audit.

State machine (the policy gate from the real JARVIS, in miniature):
  idle -> awaiting_confirm  (call / bill payment — outward actions)
  idle -> awaiting_time     (reminder with no time yet)
  idle -> awaiting_contact  (call with no contact named)
  *    -> awaiting_reminder_ack (a reminder just fired: "Dawai le li?")

Outward actions NEVER execute without a spoken "haan" first. Every action
is written to the plain-Hindi audit log. Nothing here touches the network
unless the optional LLM path is configured (see llm.py); with no keys the
three flows work fully offline.
"""

from __future__ import annotations

import logging
import re
import threading
import webbrowser
from datetime import datetime, timedelta

from . import store
from .llm import ask_llm
from .matcher import match
from .normalize import extract_time, normalize
from .speaker import Speaker

logger = logging.getLogger("elder_mode.engine")


class Engine:
    def __init__(self, speaker: Speaker, on_say=None, on_reminder=None):
        self.speaker = speaker
        self.on_say = on_say or (lambda text: None)
        self.on_reminder = on_reminder or (lambda reminder: None)
        self.state = "idle"
        self.pending: dict = {}
        self.last_reply = ""
        self._lock = threading.Lock()

    # -- output ---------------------------------------------------------
    def say(self, text: str) -> str:
        """Speak + display a reply. Returns the text (for tests)."""
        self.last_reply = text
        self.speaker.speak(text)
        self.on_say(text)
        logger.info("JARVIS: %s", text)
        return text

    # -- main entry -----------------------------------------------------
    def handle(self, raw_text: str) -> str:
        """Process one user utterance (voice transcript or typed text)."""
        text = (raw_text or "").strip()
        if not text:
            return self.say("Maine kuch suna nahi. Phir se boliye.")
        logger.info("User: %s", text)

        # Confirmations are state-dependent and checked first.
        m = match(text)
        if self.state == "awaiting_confirm":
            if m.intent == "confirm_yes":
                return self._do_confirmed()
            if m.intent == "confirm_no":
                return self._cancel_pending()
            if m.intent == "stop":
                return self._cancel_pending()
            # Any other command cancels the pending action first.
            action = self.pending.get("label", "kaam")
            self.state, self.pending = "idle", {}
            self.say(f"Theek hai, {action} radd kar diya.")
            return self.handle(text)
        if self.state == "awaiting_reminder_ack":
            if m.intent == "confirm_yes":
                return self._reminder_acknowledged(True)
            if m.intent == "confirm_no":
                return self._reminder_acknowledged(False)
        if self.state == "awaiting_time":
            when = extract_time(normalize(text))
            if when:
                return self._set_reminder(self.pending.get("medicine"), when)
            return self.say("Samay samajh nahi aaya. Jaise boliye: 'kal subah 8 baje'.")
        if self.state == "awaiting_contact":
            slot = self._contact_from_text(text)
            if slot:
                return self._start_call(slot)
            return self.say("Kisko call lagau? Rahul, Meera ya Doctor — naam boliye.")

        # Idle-state intents.
        if m.intent == "confirm_yes":
            return self.say("Ji, kahiye — kya karna hai?")
        if m.intent == "confirm_no":
            return self.say("Theek hai.")
        if m.intent == "help":
            return self.say(
                "Main ye teen kaam kar sakta hoon. Ek: 'mere bete ko video call "
                "lagao'. Do: 'bijli ka bill padh ke sunao'. Teen: 'kal subah 8 baje "
                "dawai yaad dilana'. Bas boliye, ho jayega."
            )
        if m.intent == "repeat":
            return self.say(self.last_reply or "Abhi kuch bolna baaki nahi hai.")
        if m.intent == "stop":
            self.speaker.stop()
            return self.say("Ruk gaya.")
        if m.intent == "show_audit":
            return self._show_audit()
        if m.intent == "call_contact":
            slot = m.slots.get("contact") or self._contact_from_text(text)
            if not slot:
                self.state, self.pending = "awaiting_contact", {}
                return self.say("Kisko call lagau? Rahul, Meera ya Doctor — naam boliye.")
            return self._start_call(slot)
        if m.intent == "read_bill":
            return self._read_bill()
        if m.intent == "set_reminder":
            return self._start_reminder(text)
        # Unknown: LLM if configured, else the honest fallback.
        llm_reply = ask_llm(text)
        if llm_reply:
            store.log_audit(f"LLM se jawab diya: {text[:60]}")
            return self.say(llm_reply)
        store.log_audit(f"Samajh nahi paya: {text[:60]}")
        return self.say(
            "Main samajh nahi paya. Aap ye bol sakte hain: 'mere bete ko video "
            "call lagao', 'bijli ka bill padh ke sunao', ya 'kal subah 8 baje "
            "dawai yaad dilana'."
        )

    # -- helpers --------------------------------------------------------
    def _contact_from_text(self, text: str):
        family = store.load_family()
        low = text.lower()
        for contact in family.get("contacts", []):
            for word in (contact.get("name", ""), contact.get("relation", "")):
                if word and re.search(rf"\b{re.escape(word.lower())}\b", low):
                    return contact["key"]
        return None

    def _find_contact(self, key: str):
        for contact in store.load_family().get("contacts", []):
            if contact.get("key") == key:
                return contact
        return None

    def _cancel_pending(self) -> str:
        label = self.pending.get("label", "kaam")
        reply = self._cancel_text(label)
        self.state, self.pending = "idle", {}
        store.log_audit(f"{label} radd kiya (pushti nahi mili)")
        return self.say(reply)

    @staticmethod
    def _cancel_text(label: str) -> str:
        if label == "bill bharna":
            return "Theek hai, bill nahi bhara."
        if label.endswith("ko call"):
            return f"Theek hai, {label[:-len(' ko call')]} ko call nahi lagayi."
        return f"Theek hai, {label} nahi kiya."

    def _do_confirmed(self) -> str:
        action = self.pending.get("action")
        if action == "call":
            contact = self.pending.get("contact") or {}
            self.state, self.pending = "idle", {}
            url = contact.get("call_url", "")
            if url:
                threading.Thread(
                    target=webbrowser.open, args=(url,), daemon=True
                ).start()
            store.log_audit(
                f"{contact.get('name', 'parivar')} ko video call lagayi (pushti ke baad)"
            )
            return self.say(
                f"Call khol raha hoon — {contact.get('name', '')} se video call "
                "ke liye WhatsApp mein call dabaiye."
            )
        if action == "pay_bill":
            bill = self.pending.get("bill") or {}
            self.state, self.pending = "idle", {}
            store.log_audit(
                f"Bijli ka bill ₹{bill.get('amount', '')} — bhugtan darj "
                "(demo mode, asli paise nahi kate)"
            )
            return self.say(
                "Theek hai — bhugtan darj ho gaya hai. Demo mode mein asli "
                "paise nahi kate hain. Asli bhugtan ke liye Parivar setup mein "
                "payment link jodiye."
            )
        self.state, self.pending = "idle", {}
        return self.say("Theek hai.")

    # -- Flow 1: video call ---------------------------------------------
    def _start_call(self, key: str) -> str:
        contact = self._find_contact(key)
        if not contact:
            return self.say("Ye contact Parivar setup mein nahi mila.")
        self.state = "awaiting_confirm"
        self.pending = {
            "action": "call",
            "contact": contact,
            "label": f"{contact.get('name', '')} ko call",
        }
        return self.say(f"{contact.get('name', '')} ko video call lagau?")

    # -- Flow 2: bill ----------------------------------------------------
    def _read_bill(self) -> str:
        bill = store.load_bill()
        if not bill:
            return self.say("Bill ka data nahi mila. Parivar setup mein bill jodiye.")
        amount = bill.get("amount", 0)
        amount_in = f"{amount:,}"
        reply = (
            f"{bill.get('type', 'Bijli ka bill')} hai {amount_in} rupaye. "
            f"Aakhri tareekh {bill.get('due', '')} hai. "
        )
        if bill.get("status") == "unpaid":
            reply += "Abhi bhugtan nahi hua hai. "
        elif bill.get("status") == "payment_requested":
            reply += "Bhugtan darj ho chuka hai. "
        else:
            reply += "Bhugtan ho chuka hai. "
        store.log_audit(f"Bill padh ke sunaya: ₹{amount_in}")
        self.state = "awaiting_confirm"
        self.pending = {"action": "pay_bill", "bill": bill, "label": "bill bharna"}
        return self.say(reply + "Bill bhar du?")

    # -- Flow 3: medicine reminder ---------------------------------------
    def _start_reminder(self, text: str) -> str:
        medicine = self._medicine_from_text(text)
        when = extract_time(normalize(text))
        if not when:
            self.state = "awaiting_time"
            self.pending = {"medicine": medicine}
            return self.say(
                f"{medicine['name']} ke liye kis samay yaad dilaun? Jaise: "
                "'kal subah 8 baje'."
            )
        return self._set_reminder(medicine, when)

    def _medicine_from_text(self, text: str) -> dict:
        family = store.load_family()
        low = text.lower()
        for med in family.get("medicines", []):
            if med.get("name", "").lower() in low and med.get("name"):
                return med
        meds = family.get("medicines", [])
        return meds[0] if meds else {"name": "dawai", "time": "08:00"}

    def _set_reminder(self, medicine: dict, when) -> str:
        now = datetime.now()
        if when[0] == "delta_seconds":
            due = now + timedelta(seconds=when[1])
        elif when[0] == "delta_minutes":
            due = now + timedelta(minutes=when[1])
        else:
            hour, minute, offset = when[1]
            due = (now + timedelta(days=offset)).replace(
                hour=hour, minute=minute, second=0, microsecond=0
            )
            if due <= now:
                due = due + timedelta(days=1)
        items = store.load_reminders()
        item = {
            "medicine": medicine.get("name", "dawai"),
            "due": due.strftime("%Y-%m-%d %H:%M:%S"),
            "fired": False,
            "rescheduled": False,
        }
        items.append(item)
        store.save_reminders(items)
        self.state, self.pending = "idle", {}
        when_words = due.strftime("%d %B, %I:%M %p")
        store.log_audit(
            f"Reminder lagaya: {item['medicine']} — {when_words}"
        )
        return self.say(
            f"Theek hai — {item['medicine']} ke liye {when_words} yaad dilaunga."
        )

    def check_reminders(self) -> None:
        """Fire due reminders (called by the scheduler thread)."""
        with self._lock:
            items = store.load_reminders()
            now = datetime.now()
            changed = False
            for item in items:
                if item.get("fired"):
                    continue
                try:
                    due = datetime.strptime(item["due"], "%Y-%m-%d %H:%M:%S")
                except (KeyError, ValueError):
                    continue
                if due <= now:
                    item["fired"] = True
                    changed = True
                    self.state = "awaiting_reminder_ack"
                    self.pending = {"reminder": item}
                    store.log_audit(f"Reminder baja: {item['medicine']}")
                    self.on_reminder(item)
                    self.say(
                        f"Dawai ka samay ho gaya hai. {item['medicine']} lene ka "
                        "samay hai. Dawai le li?"
                    )
            if changed:
                store.save_reminders(items)

    def _reminder_acknowledged(self, taken: bool) -> str:
        item = (self.pending or {}).get("reminder") or {}
        name = item.get("medicine", "dawai")
        self.state, self.pending = "idle", {}
        if taken:
            store.log_audit(f"Dawai li: {name}")
            return self.say("Bahut badhiya. Sehat ka khayal rakhna.")
        store.log_audit(f"Dawai nahi li: {name} — 10 minute baad phir yaad dilayenge")
        if not item.get("rescheduled"):
            items = store.load_reminders()
            items.append({
                "medicine": name,
                "due": (datetime.now() + timedelta(minutes=10)).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "fired": False,
                "rescheduled": True,
            })
            store.save_reminders(items)
        return self.say("Theek hai, main 10 minute baad phir yaad dilaunga.")

    def _show_audit(self) -> str:
        lines = store.read_audit_today()
        if not lines:
            return self.say("Aaj abhi kuch nahi hua hai.")
        summary = "Aaj ye hua: " + " ".join(
            line.split(" — ", 1)[1] for line in lines[-3:]
        )
        return self.say(summary)
