#!/usr/bin/env python3
"""Injects SeatRush's non-negotiable working rules on every prompt (UserPromptSubmit hook).

Kept deliberately short: it is added to context on every message.
"""
import json

REMINDER = (
    "[SeatRush working agreement] "
    "1) Verify every fact before stating it (run it in the repo, or official docs via web search); "
    "cite sources; mark anything unverified as '⚠️ unverified' or leave it out. Memory is not a source. "
    "2) Be fully honest; disagree with evidence when Rahil is wrong, once, then he decides. "
    "3) Plumbing: write it fast when asked. Core (this phase's learning goal): coach first, push back once if asked to write it."
)

print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                         "additionalContext": REMINDER}}))
