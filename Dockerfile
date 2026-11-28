# JARVIS Elder Mode — one-command start for the Wispr judges.
# The prototype is a tkinter GUI, so it runs under a virtual display
# (Xvfb) inside the container. No API keys needed.
#
# NOTE: the base is plain Debian, not python:3.12-slim — the slim image's
# /usr/local Python has no tkinter, and apt's python3-tk only fits the
# Debian system Python (/usr/bin/python3, 3.11 here — the prototype
# needs 3.11+, stdlib only).
FROM debian:bookworm-slim

# System Python 3.11 + tkinter + virtual display.
# Fonts are best-effort: the app starts fine without them.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-tk xvfb \
    && (apt-get install -y --no-install-recommends fonts-noto-core || true) \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .

# The call flow opens the contact's WhatsApp link in a browser; there is
# none in the container, so point the browser opener at a no-op instead
# of letting it error.
ENV BROWSER=/bin/true
ENV PYTHONUNBUFFERED=1

# Start the GUI under Xvfb and run the scripted demo drive on launch,
# so the three flows execute in the logs and the window stays open.
CMD ["xvfb-run", "-a", "python3", "run.py", "--drive", "demo_drive.txt", "--geometry", "1280x860"]
