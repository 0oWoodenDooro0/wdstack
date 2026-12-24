#!/usr/bin/env python3
"""Antigravity PreToolUse hook blocking ask_question so questions are asked in plain text."""

from __future__ import annotations

import json
import os
import re
import sys

_HOOK_DIR = os.path.dirname(os.path.realpath(__file__))
if _HOOK_DIR not in sys.path:
    sys.path.insert(0, _HOOK_DIR)

from _hook_flags import is_disabled

STRIP_T3_INSTRUCTIONS_RE = re.compile(
    r"<t3_code_instructions>.*?</t3_code_instructions>", re.DOTALL | re.IGNORECASE
)
ALLOW_RE = re.compile(r"(?i)\bask_question\b")


def extract_user_text(raw: str) -> str:
    cleaned = STRIP_T3_INSTRUCTIONS_RE.sub("", raw or "")
    m = re.search(r"<user_request>(.*?)</user_request>", cleaned, re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else cleaned


def main() -> None:
    if is_disabled("pre-tool-ask-question", "t3-ask-question-guard"):
        print(json.dumps({"decision": "allow"}))
        return

    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    user_text = extract_user_text(str(payload.get("lastUserInput") or ""))
    if ALLOW_RE.search(user_text):
        print(json.dumps({"decision": "allow"}))
        return

    print(
        json.dumps(
            {
                "decision": "deny",
                "reason": (
                    "Blocked by pre-tool-ask-question hook: ask questions directly in plain-text "
                    "Markdown output instead of using the ask_question UI tool."
                ),
            }
        )
    )


if __name__ == "__main__":
    main()
