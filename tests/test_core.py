#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Basic unit tests for core scheduler (GUI-free).
"""

from __future__ import annotations

from datetime import datetime, timedelta, time

from alarm_clock.core import Alarm, AlarmScheduler, parse_hhmmss


def test_parse_hhmmss():
    assert parse_hhmmss("00:00") == (0, 0, 0)
    assert parse_hhmmss("23:59:58") == (23, 59, 58)


def test_alarm_next_due_rollover_today_then_tomorrow():
    now = datetime(2025, 10, 4, 10, 0, 0)
    a = Alarm(11, 0, 0)
    due = a.compute_next_due(now)
    assert due.date() == now.date()
    assert due.time() == time(11, 0, 0)

    now2 = datetime(2025, 10, 4, 12, 0, 0)
    a2 = Alarm(11, 0, 0)
    due2 = a2.compute_next_due(now2)
    assert due2.date() == (now2 + timedelta(days=1)).date()
    assert due2.time() == time(11, 0, 0)


def test_scheduler_tick_fire_and_cleanup_once():
    now = datetime(2025, 10, 4, 10, 0, 0)
    sch = AlarmScheduler()
    a = Alarm(10, 0, 0, message="test")
    sch.add_alarm(a, now=now - timedelta(seconds=1))
    fired = sch.tick(now=now)
    assert fired and fired[0].message == "test"
    # once-only alarms removed after firing
    assert len(sch.list_alarms()) == 0


def test_daily_repeat_reschedules():
    now = datetime(2025, 10, 4, 10, 0, 0)
    sch = AlarmScheduler()
    a = Alarm(10, 0, 0, repeat="daily")
    sch.add_alarm(a, now=now - timedelta(seconds=1))
    fired = sch.tick(now=now)
    assert fired
    assert len(sch.list_alarms()) == 1
    assert sch.list_alarms()[0].next_due.date() == (now + timedelta(days=1)).date()
