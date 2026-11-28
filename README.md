# JARVIS Elder Mode — Bolo, ho gaya.

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Docker](https://img.shields.io/badge/docker-one%20command-2496ED)
![No API keys](https://img.shields.io/badge/API%20keys-not%20required-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

**A voice-first Windows companion for elders who can't type.**

One floating window, one mic button. Speak in Hindi, Hinglish or English — and the PC obeys. Built for the 100M+ elderly Indians who are locked out of the PC today, and for the families who do every digital task for them.

> 🎥 **Demo video:** [Watch on YouTube](https://youtu.be/7unsRYR8wPc) — 93 seconds, the real prototype working end to end.
>
> 🏆 **Scaler × Wispr Flow "India Runs on Voice" — Round 2**, theme: *Everyday access for all*. This build extends the Round 1 idea: JARVIS Elder Mode.

## What it does — the three flows

| # | Elder says | JARVIS does |
|---|-----------|-------------|
| 1 | "mere bete ko video call lagao" | Asks aloud "Rahul ko video call lagau?" — on "haan", opens the contact's WhatsApp call link. On "nahi", nothing happens. |
| 2 | "yeh bijli ka bill padh ke sunao" | Reads the bill aloud in Hindi — ₹1,240, due 5 Dec 2026 — then asks "Bill bhar du?" before any payment. |
| 3 | "kal subah 8 baje dawai yaad dilana" | Confirms aloud, then at 8 AM speaks "Dawai ka samay ho gaya hai" and asks "Dawai le li?" — the answer is logged for the family. |

Plus: one-time **Parivar setup** (contacts, medicines, routines — the son sets it up once) and **"Aaj kya hua"** — today's actions in plain Hindi.

## Quick start

### Windows (target OS)

```bat
python run.py
```

Python 3.11+, nothing else. The core is standard library only. The mic button listens for real voice when `SpeechRecognition` + `PyAudio` are installed; without them, the type box feeds the exact same command pipeline.

### Docker — one command

```bash
docker compose up
```

The GUI starts under a virtual display (Xvfb) and runs the scripted demo drive on launch, so all three flows execute in the logs and the window stays open. No keys needed.

### Headless checks (no keys, no GUI)

```bash
python run_tests.py                          # matcher + end-to-end flows — 40/40
python run.py --self-test                    # same checks, exit code 0/1
python run.py --no-gui --drive demo_drive.txt
```

## How it works

- **Local first:** a phrase matcher handles the fixed commands with no API round-trip. With no keys set, everything runs offline.
- **Confirmation first:** every outward action (call, message, payment) asks aloud and shows big Haan / Nahi buttons. No confirmation, no action.
- **Optional LLM:** with `HUGGINGFACE_API_KEY` / `DEEPSEEK_API_KEY` set, Qwen 2.5 72B / DeepSeek answers open questions only — it never takes actions and never runs at startup. Keys come from the environment, never written to disk.
- **Audit log:** every action is logged in plain Hindi, so the family can check what the assistant did.

Built on the real [JARVIS](https://github.com/Vivek492005/JARVIS-AI---YOUR-PERSONAL-AI-COMPANION) architecture — reflex layer, policy gate, audit log.

## Honest limits

- **Alpha prototype.** Sample family/bill data ships in `data/` (marked DEMO).
- The video call opens the contact's **WhatsApp call link** — the call itself starts in WhatsApp.
- Bill payment is a **recorded request in demo mode** — no real money moves.
- Speech recognition for slow, soft, heavily accented Hindi will mis-hear sometimes — the confirmation-first design is the mitigation.
- Windows-only by design (the desktop is where elders' PCs are).

## Files

```
run.py                  entry point (--drive, --self-test, --no-gui)
elder_mode/             matcher, engine, store, speaker, gui, llm, ...
data/                   family.json, bill.json, reminders.json, audit.log
demo_drive.txt          scripted phrases for demo / smoke test
run_tests.py            stdlib test runner (matcher + 3 flows)
Dockerfile              one-command start under Xvfb
docker-compose.yml      docker compose up
docs/ARCHITECTURE.md    design notes
```

## License

MIT — see [LICENSE](LICENSE).
