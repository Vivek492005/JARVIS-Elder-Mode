"""Speech output — multi-tier failover, never crashes.

Chain (same idea as the real JARVIS voice stack: Rumik -> edge-tts ->
pyttsx3): pyttsx3 (Windows SAPI, offline) -> `espeak` CLI if present ->
silent text-only mode. On this Linux test machine there is no TTS engine,
so the prototype speaks through its large on-screen text and logs
"voice unavailable — text only". On Windows, pyttsx3 speaks out loud.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import threading

logger = logging.getLogger("elder_mode.speaker")


class Speaker:
    def __init__(self):
        self.engine = None  # "pyttsx3" | "espeak" | None
        self._pyttsx3 = None
        try:
            import pyttsx3  # type: ignore

            self._pyttsx3 = pyttsx3.init()
            self._pyttsx3.setProperty("rate", 150)
            self.engine = "pyttsx3"
        except Exception:
            self._pyttsx3 = None
        if self.engine is None and shutil.which("espeak"):
            self.engine = "espeak"
        logger.info("Speaker engine: %s", self.engine or "silent (text only)")

    def speak(self, text: str, wait: bool = False) -> None:
        """Speak in a background thread; never raises, never blocks the UI."""
        if self.engine is None:
            logger.info("[silent] %s", text)
            return
        def _run():
            try:
                if self.engine == "pyttsx3" and self._pyttsx3 is not None:
                    self._pyttsx3.say(text)
                    self._pyttsx3.runAndWait()
                elif self.engine == "espeak":
                    subprocess.run(
                        ["espeak", "-v", "hi", "-s", "130", text],
                        check=False, capture_output=True, timeout=60,
                    )
            except Exception as exc:  # noqa: BLE001 — voice must never kill a flow
                logger.warning("speak failed (%s); continuing text-only: %s", self.engine, exc)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        if wait:
            thread.join(timeout=30)

    def stop(self) -> None:
        try:
            if self._pyttsx3 is not None:
                self._pyttsx3.stop()
        except Exception:
            pass
