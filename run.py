"""Elder Mode prototype — entry point.

Usage (Windows):
    python run.py                 # GUI, mic if available, type box otherwise
    python run.py --drive demo_drive.txt   # GUI + scripted phrases (demo/test)
    python run.py --no-gui --drive demo_drive.txt   # headless drive
    python run.py --self-test     # headless end-to-end check, no keys, exits 0/1

No API keys are needed. With no keys set, the app prints
"LLM: not configured — local mode" and all three flows work offline.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from elder_mode import demo_data, store  # noqa: E402
from elder_mode.engine import Engine  # noqa: E402
from elder_mode.listener import Listener, drive_script  # noqa: E402
from elder_mode.reminders import start_scheduler  # noqa: E402
from elder_mode.speaker import Speaker  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("elder_mode")


def _llm_status() -> str:
    if os.environ.get("HUGGINGFACE_API_KEY") or os.environ.get("DEEPSEEK_API_KEY"):
        return "LLM: configured (optional replies only — flows stay local)"
    return "LLM: not configured — local mode (3 flows work without keys)"


def _make_engine(on_say=None, on_reminder=None):
    speaker = Speaker()
    engine = Engine(speaker, on_say=on_say, on_reminder=on_reminder)
    return engine


def self_test() -> int:
    """Headless end-to-end check in a temp data dir. No keys, no GUI."""
    from tests.test_flows import run_flow_tests
    from tests.test_matcher import run_matcher_tests

    print("JARVIS Elder Mode — self-test (no keys, no GUI)")
    print(_llm_status())
    tmp = Path(tempfile.mkdtemp(prefix="elder-mode-test-"))
    store.DATA_DIR = tmp
    demo_data.DATA_DIR = tmp
    results = []
    results += run_matcher_tests()
    results += run_flow_tests(tmp)
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"self-test: {len(results) - len(failed)}/{len(results)} passed")
    return 0 if not failed else 1


def _gui_drive(gui, path: str):
    """Feed scripted phrases into the GUI, typing them visibly."""
    steps = []
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            raw = raw.strip()
            if not raw or raw.startswith("#"):
                continue
            delay, _, phrase = raw.partition("|")
            try:
                steps.append((float(delay), phrase))
            except ValueError:
                steps.append((2.0, phrase))

    def _run_step(i: int):
        if i >= len(steps):
            return
        delay, phrase = steps[i]
        # Wait the delay BEFORE typing, matching headless drive_script
        # semantics and the drive file's own comment ("delays are BEFORE").
        gui.root.after(int(delay * 1000),
                       lambda: gui.type_phrase(phrase, done=lambda: _run_step(i + 1)))

    gui.root.after(1500, lambda: _run_step(0))


def main() -> int:
    parser = argparse.ArgumentParser(description="JARVIS Elder Mode prototype")
    parser.add_argument("--drive", help="Scripted phrases file: 'delay_seconds|phrase'")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--no-gui", action="store_true")
    parser.add_argument("--geometry", default="1280x860")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    print("JARVIS Elder Mode prototype — starting")
    print(_llm_status())
    demo_data.ensure_demo_data()
    stop_event = threading.Event()

    if args.no_gui:
        said: list = []
        engine = _make_engine(on_say=lambda t: (said.append(t), print(f"JARVIS: {t}")))
        start_scheduler(engine, stop_event)
        listener = Listener(on_text=lambda t: (print(f"Aap: {t}"), engine.handle(t)))
        listener.start()
        if args.drive:
            drive_script(engine, args.drive,
                         on_line=lambda p: print(f"[drive] Aap: {p}"))
            print("Drive complete. Audit log:")
            print("\n".join(store.read_audit_today()) or "(empty)")
            return 0
        print("Type a phrase and press Enter (Ctrl+C to quit).")
        try:
            while True:
                line = input("Aap: ").strip()
                if line:
                    engine.handle(line)
        except (EOFError, KeyboardInterrupt):
            pass
        stop_event.set()
        return 0

    # GUI mode.
    from elder_mode.gui import ElderGUI

    gui = None  # set below; the lambdas resolve it at call time
    engine = _make_engine(on_say=lambda t: gui.say(t),
                          on_reminder=lambda r: gui.show_reminder(r))
    gui = ElderGUI(engine, geometry=args.geometry)
    start_scheduler(engine, stop_event)
    listener = Listener(
        on_text=lambda t: gui.root.after(0, lambda: (gui.show_user(t), gui._run(t)))
    )
    listener.start()
    if args.drive:
        _gui_drive(gui, args.drive)
    try:
        gui.show()
    finally:
        stop_event.set()
        listener.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
