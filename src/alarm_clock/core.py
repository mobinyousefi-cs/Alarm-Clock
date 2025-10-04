#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=========================================================================================================
Project: Alarm Clock with GUI
File: core.py
Author: Mobin Yousefi (GitHub: https://github.com/mobinyousefi-cs)
Created: 2025-10-04
Updated: 2025-10-04
License: MIT License (see LICENSE file for details)
=====================================================================================================

Description:
Core scheduling logic for the alarm clock: Alarm dataclass and AlarmScheduler.
No GUI or audio concerns live here; this makes the module testable and reusable.

Usage:
from alarm_clock.core import Alarm, AlarmScheduler
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, time
from typing import Callable, List, Optional, Sequence
import uuid


@dataclass(slots=True)
class Alarm:
    """Represents a single alarm occurrence or repeating alarm."""

    hour: int
    minute: int
    second: int = 0
    repeat: Optional[str] = None  # None | "daily"
    message: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    enabled: bool = True
    _next_due: Optional[datetime] = None

    def compute_next_due(self, now: Optional[datetime] = None) -> datetime:
        """Compute next datetime when this alarm should trigger.

        Rules:
        - If the time today is still ahead, schedule for today.
        - Otherwise roll over to tomorrow (or next repeat).
        """
        now = now or datetime.now()
        candidate = datetime.combine(now.date(), time(self.hour, self.minute, self.second))
        if candidate <= now:
            candidate += timedelta(days=1)
        self._next_due = candidate
        return candidate

    @property
    def next_due(self) -> Optional[datetime]:
        return self._next_due

    def on_trigger(self, now: Optional[datetime] = None) -> None:
        """Update internal state after firing."""
        if self.repeat == "daily":
            self.compute_next_due(now or datetime.now())
        else:
            self.enabled = False


class AlarmScheduler:
    """Keep and evaluate a set of alarms. Stateless w.r.t. time stream (pull model)."""

    def __init__(self) -> None:
        self._alarms: List[Alarm] = []
        self._subscribers: List[Callable[[Alarm], None]] = []

    # ---- CRUD ---------------------------------------------------------------
    def add_alarm(self, alarm: Alarm, now: Optional[datetime] = None) -> Alarm:
        alarm.compute_next_due(now)
        self._alarms.append(alarm)
        return alarm

    def remove_alarm(self, alarm_id: str) -> bool:
        before = len(self._alarms)
        self._alarms = [a for a in self._alarms if a.id != alarm_id]
        return len(self._alarms) != before

    def list_alarms(self) -> Sequence[Alarm]:
        # Return a shallow, read-only-ish view
        return tuple(self._alarms)

    def enable_alarm(self, alarm_id: str, enabled: bool = True) -> bool:
        for a in self._alarms:
            if a.id == alarm_id:
                a.enabled = enabled
                if enabled:
                    a.compute_next_due()
                return True
        return False

    # ---- Subscription -------------------------------------------------------
    def subscribe(self, callback: Callable[[Alarm], None]) -> None:
        """Subscribe to fire events. Callback invoked when an alarm triggers."""
        self._subscribers.append(callback)

    # ---- Clock evaluation ---------------------------------------------------
    def tick(self, now: Optional[datetime] = None) -> List[Alarm]:
        """Evaluate alarms against current time; return alarms that should fire now.

        GUI can call this periodically (e.g., every 500ms) via Tk's `after`.
        """
        now = now or datetime.now()
        fired: List[Alarm] = []
        for a in self._alarms:
            if not a.enabled or a.next_due is None:
                continue
            if now >= a.next_due:
                fired.append(a)

        for a in fired:
            # Notify then advance state
            for cb in self._subscribers:
                cb(a)
            a.on_trigger(now)

        # Clean up one-shot alarms that have been disabled after firing
        self._alarms = [a for a in self._alarms if a.enabled or a.repeat == "daily"]

        return fired


# --- Helpers -----------------------------------------------------------------
def parse_hhmmss(value: str) -> tuple[int, int, int]:
    """Parse 'HH:MM' or 'HH:MM:SS' in 24-hour format."""
    parts = value.strip().split(":")
    if len(parts) not in (2, 3):
        raise ValueError("Time must be HH:MM or HH:MM:SS (24-hour).")
    h, m = int(parts[0]), int(parts[1])
    s = int(parts[2]) if len(parts) == 3 else 0
    if not (0 <= h <= 23 and 0 <= m <= 59 and 0 <= s <= 59):
        raise ValueError("Invalid time component out of range.")
    return h, m, s
