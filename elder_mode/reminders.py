"""Reminder scheduler — polls the store and fires due reminders."""

from __future__ import annotations

import threading
import time


def start_scheduler(engine, stop_event: threading.Event, interval: float = 2.0) -> threading.Thread:
    def _loop():
        while not stop_event.is_set():
            try:
                engine.check_reminders()
            except Exception:
                pass
            stop_event.wait(interval)

    thread = threading.Thread(target=_loop, daemon=True, name="reminder-scheduler")
    thread.start()
    return thread
