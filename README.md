# Alarm Clock with GUI ⏰

A clean, testable desktop alarm clock built with **Tkinter**.  
Supports one-shot and **daily** repeats, **snooze**, and selectable **WAV** alarm sounds.

## Features
- 24-hour input (`HH:MM` or `HH:MM:SS`)
- One-shot or **Daily** repeating alarms
- **Snooze** (default 5 minutes)
- Select a custom `.wav` file or use built-in synthesized tone
- Clean separation: GUI (`app.py`) vs. core scheduling (`core.py`)
- Unit tests for the core logic

## Quickstart

```bash
# Optional: create and activate a venv
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -e .[sound]    # installs optional 'simpleaudio' for playback
python -m alarm_clock      # launch GUI
