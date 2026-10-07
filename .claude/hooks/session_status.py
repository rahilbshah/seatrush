#!/usr/bin/env python3
"""SeatRush session status.

Runs at every Claude Code session start (SessionStart hook) and reports drift between
CLAUDE.md, the rules files, the roadmap and the real folders. It only *reports*;
Claude proposes fixes and Rahil approves them.

Usage:
  python3 .claude/hooks/session_status.py          # hook mode: prints JSON for Claude Code
  python3 .claude/hooks/session_status.py --full   # human-readable report (used by /checkup)
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))
COMPONENT_BASES = ["apps", "tools", "packages"]
ALLOWED_TOP_LEVEL = {"apps", "tools", "packages", "infra", "docs"}  # ADR-0002
IGNORED_TOP_LEVEL = {"node_modules", "__pycache__", "dist", "build"}  # generated, gitignored
CLAUDE_MD_BUDGET = 150
RULES_FILE_BUDGET = 80
STALE_RULES_DAYS = 30
CHECKUP_EVERY_DAYS = 14
MAX_GOTCHAS = 10


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def parse_date(text: str, key: str) -> date | None:
    m = re.search(rf"{key}:\s*(\d{{4}}-\d{{2}}-\d{{2}})", text)
    if not m:
        return None
    try:
        return date.fromisoformat(m.group(1))
    except ValueError:
        return None


def section(text: str, heading: str) -> str:
    """Return the body of a '## heading' section (until the next '## ')."""
    m = re.search(rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def parse_registry(claude_md: str) -> list[dict]:
    """Parse the Component registry table using its header row, so column order can change."""
    rows, header = [], None
    for line in section(claude_md, "Component registry").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        row = dict(zip(header, cells))
        rows.append({"name": row.get("component", ""), "path": row.get("path", ""),
                     "status": row.get("status", ""), "rules": row.get("rules file", "")})
    return rows


def main() -> None:
    full = "--full" in sys.argv
    today = date.today()
    issues: list[str] = []
    info: list[str] = []

    claude_md = read(ROOT / "CLAUDE.md")
    if not claude_md:
        emit(full, ["CLAUDE.md not found — setup may be broken."], [])
        return

    # Current phase and roadmap progress
    phase_m = re.search(r"\*\*Phase (\d+)\s*[—-]\s*([^*]+?)\.?\*\*", section(claude_md, "Current phase"))
    if phase_m:
        num, name = phase_m.group(1), phase_m.group(2).strip()
        roadmap = read(ROOT / "docs" / "ROADMAP.md")
        phase_body = re.search(rf"^## Phase {num}\b.*?(?=^## |\Z)", roadmap, re.M | re.S)
        if phase_body:
            done = len(re.findall(r"^- \[x\]", phase_body.group(0), re.M | re.I))
            todo = len(re.findall(r"^- \[ \]", phase_body.group(0), re.M))
            info.append(f"Current phase: Phase {num} — {name} ({done}/{done + todo} tasks done).")
            if todo == 0 and done > 0:
                issues.append(f"All Phase {num} tasks are ticked: check exit criteria and update 'Current phase'.")
        else:
            info.append(f"Current phase: Phase {num} — {name}.")
    else:
        issues.append("Could not read 'Current phase' in CLAUDE.md.")

    # CLAUDE.md size and gotchas
    n_lines = claude_md.count("\n") + 1
    if n_lines > CLAUDE_MD_BUDGET:
        issues.append(f"CLAUDE.md is {n_lines} lines (budget {CLAUDE_MD_BUDGET}). Run /checkup to trim.")
    gotchas = [l for l in section(claude_md, "Gotchas").splitlines()
               if l.startswith("- ") and "(none yet)" not in l]
    if len(gotchas) > MAX_GOTCHAS:
        issues.append(f"CLAUDE.md has {len(gotchas)} gotchas (max {MAX_GOTCHAS}). Move service-specific ones.")

    # Registry vs folders vs rules files
    registry = parse_registry(claude_md)
    reg_paths = {r["path"].rstrip("/") for r in registry}
    for d in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        if d.name.startswith(".") or d.name in IGNORED_TOP_LEVEL or d.name in ALLOWED_TOP_LEVEL:
            continue
        issues.append(f"Unexpected top-level folder '{d.name}/' (allowed: {', '.join(sorted(ALLOWED_TOP_LEVEL))}). "
                      "Move it, or propose an ADR (see docs/PROJECT_STRUCTURE.md).")
    for base in COMPONENT_BASES:
        base_dir = ROOT / base
        if not base_dir.is_dir():
            continue
        for d in sorted(p for p in base_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
            rel = f"{base}/{d.name}"
            rules = ROOT / ".claude" / "rules" / "components" / f"{d.name}.md"
            if rel not in reg_paths:
                issues.append(f"Folder '{rel}' is not in the component registry. Suggest the new-component skill.")
            elif not rules.exists():
                issues.append(f"Component '{rel}' has no rules file. Suggest the new-component skill.")
    for r in registry:
        exists = (ROOT / r["path"]).is_dir() if r["path"] else False
        if r["status"] in ("building", "live") and not exists:
            issues.append(f"Registry says '{r['name']}' is {r['status']} but '{r['path']}' doesn't exist. "
                          "Set it to planned, or create the folder.")
        if r["status"] == "planned" and exists:
            issues.append(f"'{r['path']}' exists but the registry says planned. Update it to building.")
        if r["rules"] and not (ROOT / r["rules"]).exists():
            issues.append(f"Registry points to missing rules file '{r['rules']}'.")

    # Rules files: staleness and size
    rules_dir = ROOT / ".claude" / "rules"
    if rules_dir.is_dir():
        for f in sorted(rules_dir.rglob("*.md")):
            text = read(f)
            rel = f.relative_to(ROOT).as_posix()
            reviewed = parse_date(text, "last-reviewed")
            if reviewed is None:
                issues.append(f"{rel} has no last-reviewed date.")
            elif (today - reviewed).days > STALE_RULES_DAYS:
                issues.append(f"{rel} last reviewed {(today - reviewed).days} days ago.")
            if full and text.count("\n") + 1 > RULES_FILE_BUDGET:
                issues.append(f"{rel} is over {RULES_FILE_BUDGET} lines; consider splitting.")

    # ADRs since last checkup, and checkup cadence
    last_checkup = parse_date(claude_md, "last-checkup")
    if last_checkup:
        age = (today - last_checkup).days
        if age > CHECKUP_EVERY_DAYS:
            issues.append(f"Last /checkup was {age} days ago (every {CHECKUP_EVERY_DAYS} days suggested).")
        new_adrs = []
        for f in sorted((ROOT / "docs" / "adr").glob("[0-9][0-9][0-9][0-9]-*.md")):
            d = re.search(r"\*\*Date:\*\*\s*(\d{4}-\d{2}-\d{2})", read(f))
            if d and date.fromisoformat(d.group(1)) > last_checkup:
                new_adrs.append(f.name)
        if new_adrs:
            issues.append(f"{len(new_adrs)} ADR(s) since last checkup ({', '.join(new_adrs)}): "
                          "make sure /conventions has applied them.")
    else:
        issues.append("CLAUDE.md has no last-checkup date.")

    emit(full, issues, info)


def emit(full: bool, issues: list[str], info: list[str]) -> None:
    if full:
        print("SeatRush setup status\n")
        for line in info:
            print(f"  {line}")
        print("\nIssues:" if issues else "\nNo drift found.")
        for line in issues:
            print(f"  - {line}")
        return

    lines = ["[SeatRush session status — generated by .claude/hooks/session_status.py]", *info]
    if issues:
        lines.append("Drift detected:")
        lines += [f"- {i}" for i in issues]
        lines.append("Mention these to Rahil in one or two lines at the start of your first reply "
                     "and suggest the fix (skill or command). Do not change any files without his yes.")
    else:
        lines.append("No drift. Don't mention this status unless asked.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                             "additionalContext": "\n".join(lines)}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # a status hook must never break a session
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                 "additionalContext": f"(session_status.py failed: {exc})"}}))
