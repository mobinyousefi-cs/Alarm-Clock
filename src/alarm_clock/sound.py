#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=========================================================================================================
Project: Alarm Clock with GUI
File: sound.py
Author: Mobin Yousefi (GitHub: https://github.com/mobinyousefi-cs)
Created: 2025-10-04
Updated: 2025-10-04
License: MIT License (see LICENSE file for details)
=====================================================================================================

Description:
Lightweight audio utilities to play/stop an alarm tone with graceful cross-platform fallbacks.

Order of backends:
1) simpleaudio (if installed) — plays a generated sine wave or a file.
2) winsound on Windows.
3) Terminal bell fallback (non-blocking best-effort).

Usage:
from alarm_clock.sound import AlarmPlayer
"""

from __future__ import annotations

import io
import math
import sys
import threading
import time
import wave
from pathlib import Path
from typing import Optional


class AlarmPlayer:
    """Simple alarm player with start/stop and optional custom .wav file."""

    def __init__(self) -> None:
        self._stop_evt = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # ---- Public API ---------------------------------------------------------
    def start(self, wav_path: Optional[Path] = None) -> None:
        """Start playing the alarm tone in a background thread."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._run, args=(wav_path,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop playing the alarm tone."""
        self._stop_evt.set()

    # ---- Internal -----------------------------------------------------------
    def _run(self, wav_path: Optional[Path]) -> None:
        # Try simpleaudio
        try:
            import simpleaudio  # type: ignore
        except Exception:
            simpleaudio = None

        if wav_path and wav_path.exists():
            data = wav_path.read_bytes()
        else:
            data = self._generate_beep_wav(duration_s=1.0, freq_hz=880)

        if simpleaudio:
            self._loop_simpleaudio(simpleaudio, data)
            return

        # winsound (Windows)
        if sys.platform.startswith("win"):
            try:
                import winsound  # type: ignore
            except Exception:
                winsound = None
            if winsound:
                self._loop_winsound(winsound, data)
                return

        # Fallback: periodic terminal bell
        self._loop_bell()

    def _loop_simpleaudio(self, simpleaudio, wav_bytes: bytes) -> None:
        wav = simpleaudio.WaveObject.from_wave_read(wave.open(io.BytesIO(wav_bytes)))
        while not self._stop_evt.is_set():
            play_obj = wav.play()
            # Poll with small sleeps to allow responsive stop
            while play_obj.is_playing():
                if self._stop_evt.is_set():
                    play_obj.stop()
                    break
                time.sleep(0.05)

    def _loop_winsound(self, winsound, wav_bytes: bytes) -> None:
        # winsound.PlaySound can play from memory with SND_MEMORY flag
        while not self._stop_evt.is_set():
            winsound.PlaySound(wav_bytes, winsound.SND_MEMORY | winsound.SND_ASYNC)
            # brief sleep, winsound is async; re-trigger periodically
            time.sleep(1.0)
        winsound.PlaySound(None, winsound.SND_PURGE)

    def _loop_bell(self) -> None:
        while not self._stop_evt.is_set():
            try:
                print("\a", end="", flush=True)
            except Exception:
                pass
            time.sleep(0.7)

    @staticmethod
    def _generate_beep_wav(duration_s: float = 1.0, freq_hz: int = 880, sample_rate: int = 44100) -> bytes:
        """Generate a mono sine wave WAV (16-bit PCM) entirely in stdlib."""
        n_samples = int(sample_rate * duration_s)
        amplitude = 32767
        buf = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            sample = int(amplitude * math.sin(2 * math.pi * freq_hz * t))
            buf += sample.to_bytes(2, byteorder="little", signed=True)

        bio = io.BytesIO()
        with wave.open(bio, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(buf))
        return bio.getvalue()
