#!/usr/bin/env python3
"""Print one line per saved file, for Claude's watch mode (/watch).

Polls file modification times (no install needed, unlike fswatch). Waits until
saves have been quiet for DEBOUNCE_SECONDS, so a burst of saves becomes one line.
Claude's own notes in docs/tasks/ are ignored, so writing a note never re-triggers.

Usage: python3 .claude/scripts/watch_changes.py
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WATCHED = ["backend", "frontend", "infra", "docs/adr", "compose.yaml", "Makefile", ".github"]
IGNORED_DIRS = {".venv", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache",
                ".pytest_cache", "dist", "build", ".git", ".import_linter_cache"}
POLL_SECONDS = 1.0
DEBOUNCE_SECONDS = 3.0


def snapshot() -> dict[str, float]:
    mtimes: dict[str, float] = {}
    for entry in WATCHED:
        path = ROOT / entry
        if path.is_file():
            mtimes[entry] = path.stat().st_mtime
            continue
        for dirpath, dirnames, filenames in os.walk(path):
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
            for name in filenames:
                full = Path(dirpath) / name
                try:
                    mtimes[full.relative_to(ROOT).as_posix()] = full.stat().st_mtime
                except OSError:
                    continue  # deleted between walk and stat
    return mtimes


def main() -> None:
    previous = snapshot()
    pending: set[str] = set()
    last_change = 0.0
    print(f"watching {len(previous)} files", flush=True)
    while True:
        time.sleep(POLL_SECONDS)
        current = snapshot()
        changed = {p for p, m in current.items() if previous.get(p) != m}
        changed |= {p for p in previous if p not in current}  # deletions
        if changed:
            pending |= changed
            last_change = time.monotonic()
        if pending and time.monotonic() - last_change >= DEBOUNCE_SECONDS:
            print("saved: " + ", ".join(sorted(pending)), flush=True)
            pending.clear()
        previous = current


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
