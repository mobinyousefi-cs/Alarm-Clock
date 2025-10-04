#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=========================================================================================================
Project: Alarm Clock with GUI
File: __main__.py
Author: Mobin Yousefi (GitHub: https://github.com/mobinyousefi-cs)
Created: 2025-10-04
Updated: 2025-10-04
License: MIT License (see LICENSE file for details)
=====================================================================================================

Description:
Module entrypoint allowing `python -m alarm_clock` to launch the GUI application.

Usage:
python -m alarm_clock
"""

from __future__ import annotations

from .app import run_app


def main() -> None:
    run_app()


if __name__ == "__main__":
    main()
