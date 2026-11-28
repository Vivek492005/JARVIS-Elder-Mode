"""Elder Mode GUI — one face, one mic button. tkinter, stdlib only.

Large Hindi text, one action per screen, green Haan / red Nahi buttons
that light up only when JARVIS is waiting for a confirmation. The type box
("Type what you'd say") feeds the exact same command pipeline as the
microphone, so the prototype works on machines without a mic too.
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import font as tkfont

from . import store
from .engine import Engine


def _pick_font(root, size: int, bold: bool = False):
    families = set(tkfont.families(root))
    for name in ("Noto Sans Devanagari", "Nirmala UI", "Mangal", "DejaVu Sans"):
        if name in families:
            return (name, size, "bold" if bold else "normal")
    return ("TkDefaultFont", size, "bold" if bold else "normal")


class ElderGUI:
    def __init__(self, engine: Engine, geometry: str = "1280x860"):
        self.engine = engine
        self.root = tk.Tk()
        self.root.title("JARVIS — Elder Mode (Demo)")
        self.root.geometry(geometry)
        self.root.configure(bg="#FFF8E7")  # warm paper, high contrast
        self._typing_after = None

        # -- header --
        header = tk.Frame(self.root, bg="#FFF8E7")
        header.pack(fill="x", padx=24, pady=(16, 4))
        tk.Label(header, text="JARVIS", font=_pick_font(self.root, 44, True),
                 bg="#FFF8E7", fg="#1A237E").pack(side="left")
        tk.Label(header, text="Elder Mode  •  बोलो, हो गया",
                 font=_pick_font(self.root, 20), bg="#FFF8E7", fg="#555555").pack(
            side="left", padx=16, pady=(14, 0))
        self.status = tk.Label(header, text="● Ready", font=_pick_font(self.root, 18),
                               bg="#FFF8E7", fg="#2E7D32")
        self.status.pack(side="right", pady=(14, 0))

        # -- reminder banner (hidden until a reminder fires) --
        self.banner = tk.Label(self.root, text="", font=_pick_font(self.root, 26, True),
                               bg="#FFC107", fg="#000000")
        # packed on demand

        # -- conversation display --
        self.display = tk.Text(self.root, font=_pick_font(self.root, 24),
                               bg="white", fg="#111111", wrap="word",
                               padx=20, pady=16, state="disabled", height=12,
                               highlightthickness=1, highlightbackground="#CCCCCC")
        self.display.pack(fill="both", expand=True, padx=24, pady=8)
        self.display.tag_config("jarvis", foreground="#1A237E")
        self.display.tag_config("user", foreground="#4E342E")

        # -- mic button --
        mic_row = tk.Frame(self.root, bg="#FFF8E7")
        mic_row.pack(fill="x", padx=24, pady=4)
        self.mic_btn = tk.Button(
            mic_row, text="●  BOLO", font=_pick_font(self.root, 30, True),
            bg="#1A237E", fg="white", activebackground="#283593",
            padx=40, pady=10, command=self._on_mic)
        self.mic_btn.pack(side="left")
        tk.Label(mic_row, text="Mic dabaiye, phir boliye  •  ya neeche likhiye",
                 font=_pick_font(self.root, 16), bg="#FFF8E7", fg="#555555").pack(
            side="left", padx=16)

        # -- Haan / Nahi (only live while a confirmation is pending) --
        confirm_row = tk.Frame(self.root, bg="#FFF8E7")
        confirm_row.pack(fill="x", padx=24, pady=4)
        self.yes_btn = tk.Button(confirm_row, text="✓  HAAN", font=_pick_font(self.root, 26, True),
                                 bg="#2E7D32", fg="white", padx=40, pady=8,
                                 state="disabled", command=lambda: self._answer("haan"))
        self.yes_btn.pack(side="left", padx=(0, 12))
        self.no_btn = tk.Button(confirm_row, text="✕  NAHI", font=_pick_font(self.root, 26, True),
                                bg="#C62828", fg="white", padx=40, pady=8,
                                state="disabled", command=lambda: self._answer("nahi"))
        self.no_btn.pack(side="left")

        # -- type box (same pipeline as voice) --
        type_row = tk.Frame(self.root, bg="#FFF8E7")
        type_row.pack(fill="x", padx=24, pady=4)
        self.entry = tk.Entry(type_row, font=_pick_font(self.root, 22))
        self.entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.entry.insert(0, "Type what you'd say…  (jaise: mere bete ko video call lagao)")
        self.entry.bind("<FocusIn>", self._clear_placeholder)
        self.entry.bind("<Return>", lambda _e: self._send())
        tk.Button(type_row, text="Bhejo →", font=_pick_font(self.root, 22, True),
                  bg="#1A237E", fg="white", padx=24, command=self._send).pack(
            side="left", padx=(12, 0))

        # -- bottom actions --
        bottom = tk.Frame(self.root, bg="#FFF8E7")
        bottom.pack(fill="x", padx=24, pady=(4, 16))
        for label, cmd in (("Parivar setup", self._open_setup),
                           ("Aaj kya hua", self._open_audit),
                           ("Madad", lambda: self.engine.handle("madad"))):
            tk.Button(bottom, text=label, font=_pick_font(self.root, 18),
                      bg="white", padx=20, pady=6, command=cmd).pack(side="left", padx=(0, 12))
        tk.Label(bottom, text="Demo — sample parivar • koi asli payment nahi hota",
                 font=_pick_font(self.root, 14), bg="#FFF8E7", fg="#888888").pack(
            side="right")

        self.root.after(300, self._poll_state)
        self.say("Namaste! Main JARVIS hoon. Boliye — 'mere bete ko video call "
                 "lagao', 'bijli ka bill padh ke sunao', ya 'kal subah 8 baje "
                 "dawai yaad dilana'.")

    # -- display --------------------------------------------------------
    # NOTE: the reminder scheduler calls say()/show_reminder() from its own
    # thread — tkinter is not thread-safe, so off-thread calls are routed
    # through root.after() to the main thread.
    def say(self, text: str) -> None:
        if threading.current_thread() is threading.main_thread():
            self._say_now(text)
        else:
            self.root.after(0, lambda: self._say_now(text))

    def _say_now(self, text: str) -> None:
        self.display.configure(state="normal")
        self.display.insert("end", f"JARVIS: {text}\n\n", "jarvis")
        self.display.configure(state="disabled")
        self.display.see("end")

    def show_user(self, text: str) -> None:
        self.display.configure(state="normal")
        self.display.insert("end", f"Aap: {text}\n\n", "user")
        self.display.configure(state="disabled")
        self.display.see("end")

    def show_reminder(self, reminder: dict) -> None:
        if threading.current_thread() is threading.main_thread():
            self._show_banner_now(reminder)
        else:
            self.root.after(0, lambda: self._show_banner_now(reminder))

    def _show_banner_now(self, reminder: dict) -> None:
        self.banner.configure(
            text=f"⏰  DAWAI KA SAMAY!  {reminder.get('medicine', 'dawai')} lene ka samay hai.")
        self.banner.pack(fill="x", padx=24, pady=(4, 0))

    def hide_banner(self) -> None:
        self.banner.pack_forget()

    # -- input ----------------------------------------------------------
    def _clear_placeholder(self, _event=None):
        if self.entry.get().startswith("Type what you'd say"):
            self.entry.delete(0, "end")

    def _on_mic(self):
        self.status.configure(text="● Sun raha hoon…", fg="#C62828")
        self.entry.focus_set()

    def _send(self):
        text = self.entry.get().strip()
        if not text or text.startswith("Type what you'd say"):
            return
        self.entry.delete(0, "end")
        self.show_user(text)
        self.status.configure(text="● Soch raha hoon…", fg="#EF6C00")
        self.root.after(50, lambda: self._run(text))

    def _run(self, text: str):
        self.engine.handle(text)
        self.status.configure(text="● Ready", fg="#2E7D32")

    def _answer(self, word: str):
        self.show_user(word)
        self.hide_banner()
        self._run(word)

    def type_phrase(self, phrase: str, done=None):
        """Type a phrase into the box char-by-char, then send (for demos)."""
        self._clear_placeholder()
        chars = list(phrase)
        def _step():
            if chars:
                self.entry.insert("end", chars.pop(0))
                self.root.after(55, _step)
            else:
                self._send()
                if done:
                    self.root.after(400, done)
        _step()

    def _poll_state(self):
        waiting = self.engine.state in ("awaiting_confirm", "awaiting_reminder_ack")
        state = "normal" if waiting else "disabled"
        self.yes_btn.configure(state=state)
        self.no_btn.configure(state=state)
        if self.engine.state != "awaiting_reminder_ack":
            self.hide_banner()
        self.root.after(300, self._poll_state)

    # -- family setup ---------------------------------------------------
    def _open_setup(self):
        family = store.load_family()
        win = tk.Toplevel(self.root)
        win.title("Parivar setup — ek baar bharein")
        win.geometry("720x560")
        entries: dict = {}

        def _section(title, rows):
            tk.Label(win, text=title, font=_pick_font(win, 20, True)).pack(
                anchor="w", padx=20, pady=(16, 4))
            for label, key, value in rows:
                row = tk.Frame(win)
                row.pack(fill="x", padx=20, pady=3)
                tk.Label(row, text=label, font=_pick_font(win, 16), width=16,
                         anchor="w").pack(side="left")
                ent = tk.Entry(row, font=_pick_font(win, 16))
                ent.insert(0, value)
                ent.pack(side="left", fill="x", expand=True)
                entries[key] = ent

        for i, contact in enumerate(family.get("contacts", [])[:3]):
            _section(f"Contact {i + 1}", [
                ("Naam", f"c{i}_name", contact.get("name", "")),
                ("Rishta", f"c{i}_relation", contact.get("relation", "")),
                ("Phone", f"c{i}_phone", contact.get("phone", "")),
                ("Call link", f"c{i}_url", contact.get("call_url", "")),
            ])
        for j, med in enumerate(family.get("medicines", [])[:2]):
            _section(f"Dawai {j + 1}", [
                ("Naam", f"m{j}_name", med.get("name", "")),
                ("Samay", f"m{j}_time", med.get("time", "")),
            ])

        def _save():
            for i, contact in enumerate(family.get("contacts", [])[:3]):
                contact["name"] = entries[f"c{i}_name"].get()
                contact["relation"] = entries[f"c{i}_relation"].get()
                contact["phone"] = entries[f"c{i}_phone"].get()
                contact["call_url"] = entries[f"c{i}_url"].get()
            for j, med in enumerate(family.get("medicines", [])[:2]):
                med["name"] = entries[f"m{j}_name"].get()
                med["time"] = entries[f"m{j}_time"].get()
            store.save_family(family)
            store.log_audit("Parivar setup update kiya")
            win.destroy()
            self.say("Parivar setup save ho gaya.")

        tk.Button(win, text="Save karo", font=_pick_font(win, 20, True),
                  bg="#2E7D32", fg="white", padx=30, pady=8, command=_save).pack(pady=16)

    # -- audit ----------------------------------------------------------
    def _open_audit(self):
        lines = store.read_audit_today()
        win = tk.Toplevel(self.root)
        win.title("Aaj kya hua")
        win.geometry("800x500")
        text = tk.Text(win, font=_pick_font(win, 18), wrap="word", padx=16, pady=12)
        text.pack(fill="both", expand=True)
        text.insert("end", "\n".join(lines) if lines else "Aaj abhi kuch nahi hua hai.")
        text.configure(state="disabled")

    def show(self):
        self.root.mainloop()
