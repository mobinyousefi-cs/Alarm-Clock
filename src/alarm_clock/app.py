#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=========================================================================================================
Project: Alarm Clock with GUI
File: app.py
Author: Mobin Yousefi (GitHub: https://github.com/mobinyousefi-cs)
Created: 2025-10-04
Updated: 2025-10-04
License: MIT License (see LICENSE file for details)
=====================================================================================================

Description:
Tkinter-based GUI for a desktop Alarm Clock. Supports one-shot and daily alarms,
snooze, start/stop sound, and a live list of scheduled alarms.

Usage:
from alarm_clock.app import run_app
run_app()
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from .core import Alarm, AlarmScheduler, parse_hhmmss
from .sound import AlarmPlayer


class AlarmApp(ttk.Frame):
    POLL_MS = 500

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=12)
        self.master.title("Alarm Clock ⏰")
        self.master.geometry("520x420")
        self.master.resizable(False, False)

        # State
        self.scheduler = AlarmScheduler()
        self.player = AlarmPlayer()
        self.selected_wav: Optional[Path] = None

        # Subscribe to fire events
        self.scheduler.subscribe(self._on_alarm_fired)

        self._build_ui()
        self._update_clock_label()
        self._poll()

    # ---- UI ----------------------------------------------------------------
    def _build_ui(self) -> None:
        # Top: Clock + WAV selector
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))

        self.clock_lbl = ttk.Label(top, text="", font=("Segoe UI", 16, "bold"))
        self.clock_lbl.pack(side="left")

        ttk.Button(top, text="Select Alarm Sound...", command=self._choose_wav).pack(side="right")

        # Form: Time / Repeat / Message
        form = ttk.LabelFrame(self, text="New Alarm")
        form.pack(fill="x", pady=6)

        frm_time = ttk.Frame(form)
        frm_time.pack(fill="x", pady=6)

        ttk.Label(frm_time, text="Time (24h):").pack(side="left")
        self.time_var = tk.StringVar(value="07:30:00")
        ttk.Entry(frm_time, textvariable=self.time_var, width=10).pack(side="left", padx=(6, 16))

        ttk.Label(frm_time, text="Repeat:").pack(side="left")
        self.repeat_var = tk.StringVar(value="Once")
        repeat_cb = ttk.Combobox(frm_time, textvariable=self.repeat_var, width=8, state="readonly")
        repeat_cb["values"] = ("Once", "Daily")
        repeat_cb.current(0)
        repeat_cb.pack(side="left", padx=(6, 16))

        ttk.Label(frm_time, text="Message:").pack(side="left")
        self.msg_var = tk.StringVar(value="Wake up!")
        ttk.Entry(frm_time, textvariable=self.msg_var, width=24).pack(side="left")

        frm_btns = ttk.Frame(form)
        frm_btns.pack(fill="x", pady=(4, 2))
        ttk.Button(frm_btns, text="Add Alarm", command=self._add_alarm).pack(side="left")
        ttk.Button(frm_btns, text="Clear", command=self._clear_form).pack(side="left", padx=6)

        # List of alarms
        list_frame = ttk.LabelFrame(self, text="Scheduled Alarms")
        list_frame.pack(fill="both", expand=True, pady=(6, 0))

        cols = ("id", "time", "repeat", "message", "status", "due")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=8)
        for c, w in zip(cols, (0, 90, 70, 190, 70, 90)):
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=w, anchor="center")
        self.tree.pack(fill="both", expand=True, side="left")

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        btns = ttk.Frame(self)
        btns.pack(fill="x", pady=8)
        ttk.Button(btns, text="Enable/Disable", command=self._toggle_selected).pack(side="left")
        ttk.Button(btns, text="Delete", command=self._delete_selected).pack(side="left", padx=6)
        ttk.Button(btns, text="Snooze 5 min", command=self._snooze).pack(side="left", padx=(12, 0))
        ttk.Button(btns, text="Stop Sound", command=self.player.stop).pack(side="right")

        self.pack(fill="both", expand=True)

        # Style (subtle, minimal)
        style = ttk.Style()
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass

    # ---- Actions -----------------------------------------------------------
    def _choose_wav(self) -> None:
        path = filedialog.askopenfilename(
            title="Select WAV File",
            filetypes=[("WAV files", "*.wav")],
        )
        if path:
            self.selected_wav = Path(path)
            messagebox.showinfo("Alarm Sound", f"Selected WAV:\n{self.selected_wav.name}")

    def _add_alarm(self) -> None:
        try:
            h, m, s = parse_hhmmss(self.time_var.get())
        except ValueError as e:
            messagebox.showerror("Invalid Time", str(e))
            return

        repeat = "daily" if self.repeat_var.get().lower() == "daily" else None
        alarm = Alarm(hour=h, minute=m, second=s, repeat=repeat, message=self.msg_var.get().strip())
        self.scheduler.add_alarm(alarm)
        self._refresh_list()
        self._clear_form(focus=False)

    def _clear_form(self, focus: bool = True) -> None:
        self.time_var.set("07:30:00")
        self.repeat_var.set("Once")
        self.msg_var.set("Wake up!")
        if focus:
            self.master.after(0, lambda: self.master.focus_force())

    def _toggle_selected(self) -> None:
        iid = self._selected_alarm_id()
        if not iid:
            return
        # flip state
        for a in self.scheduler.list_alarms():
            if a.id == iid:
                self.scheduler.enable_alarm(iid, not a.enabled)
                break
        self._refresh_list()

    def _delete_selected(self) -> None:
        iid = self._selected_alarm_id()
        if not iid:
            return
        self.scheduler.remove_alarm(iid)
        self._refresh_list()

    def _snooze(self, minutes: int = 5) -> None:
        iid = self._selected_alarm_id()
        if not iid:
            return
        for a in self.scheduler.list_alarms():
            if a.id == iid:
                # Force next due = now + minutes
                a.enabled = True
                a._next_due = datetime.now() + timedelta(minutes=minutes)  # private, but OK within app
                self._refresh_list()
                messagebox.showinfo("Snooze", f"Snoozed for {minutes} minutes.")
                return

    def _selected_alarm_id(self) -> Optional[str]:
        sel = self.tree.selection()
        if not sel:
            return None
        values = self.tree.item(sel[0], "values")
        return values[0] if values else None

    # ---- Clock + Polling ---------------------------------------------------
    def _on_alarm_fired(self, alarm: Alarm) -> None:
        # Play sound; show info
        self.player.start(self.selected_wav)
        msg = f"Alarm: {alarm.message or '(no message)'}\nTime: {datetime.now().strftime('%H:%M:%S')}"
        self.master.after(0, lambda: messagebox.showinfo("⏰ Alarm", msg))
        self._refresh_list()

    def _poll(self) -> None:
        self.scheduler.tick()
        self._refresh_list()
        self.master.after(self.POLL_MS, self._poll)

    def _update_clock_label(self) -> None:
        self.clock_lbl.config(text=datetime.now().strftime("%A, %d %B %Y — %H:%M:%S"))
        self.master.after(250, self._update_clock_label)

    # ---- List management ---------------------------------------------------
    def _refresh_list(self) -> None:
        # preserve selection
        selected = self._selected_alarm_id()
        self.tree.delete(*self.tree.get_children())
        for a in self.scheduler.list_alarms():
            due = a.next_due.strftime("%H:%M:%S") if a.next_due else "—"
            self.tree.insert(
                "",
                "end",
                values=(
                    a.id,
                    f"{a.hour:02d}:{a.minute:02d}:{a.second:02d}",
                    "Daily" if a.repeat == "daily" else "Once",
                    a.message or "—",
                    "On" if a.enabled else "Off",
                    due,
                ),
            )
        # re-select if exists
        if selected:
            for iid in self.tree.get_children():
                if self.tree.item(iid, "values")[0] == selected:
                    self.tree.selection_set(iid)
                    break


def run_app() -> None:
    root = tk.Tk()
    # High-DPI friendly font scaling (optional)
    try:
        root.tk.call("tk", "scaling", 1.2)
    except tk.TclError:
        pass
    AlarmApp(root)
    root.mainloop()
