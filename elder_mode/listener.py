"""Voice input — microphone when available, typed input otherwise.

On Windows with a microphone, SpeechRecognition + PyAudio listen for real.
On a machine without a mic (or without those packages), the GUI's type box
is the input — it feeds the exact same command pipeline the voice path
feeds, so every flow works either way. The --drive mode feeds scripted
phrases for tests and demo recordings.
"""

from __future__ import annotations

import logging
import threading

logger = logging.getLogger("elder_mode.listener")


class Listener:
    """Optional microphone listener. Never blocks startup if unavailable."""

    def __init__(self, on_text):
        self.on_text = on_text
        self.available = False
        self._stop = threading.Event()
        try:
            import speech_recognition as sr  # type: ignore

            self._sr = sr
            self._mic = sr.Microphone()
            self._rec = sr.Recognizer()
            self._rec.pause_threshold = 3.0  # slow, soft speech: wait longer
            self.available = True
        except Exception as exc:  # noqa: BLE001 — mic is optional
            logger.info("Microphone unavailable (%s); typed input only.", exc)

    def start(self) -> None:
        if not self.available:
            return
        threading.Thread(target=self._loop, daemon=True, name="mic-listener").start()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                with self._mic as source:
                    self._rec.adjust_for_ambient_noise(source, duration=0.5)
                    audio = self._rec.listen(source, timeout=30)
                text = self._rec.recognize_google(audio, language="hi-IN")
                if text:
                    self.on_text(text)
            except Exception:
                continue

    def stop(self) -> None:
        self._stop.set()


def drive_script(engine, path: str, on_line=None) -> None:
    """Feed scripted phrases from a file: 'delay_seconds|phrase' per line."""
    import time

    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            raw = raw.strip()
            if not raw or raw.startswith("#"):
                continue
            delay, _, phrase = raw.partition("|")
            try:
                time.sleep(float(delay))
            except ValueError:
                pass
            if on_line:
                on_line(phrase)
            engine.handle(phrase)
