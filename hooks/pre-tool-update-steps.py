#!/usr/bin/env python3
"""Antigravity PreToolUse hook enforcing personal-defaults.md skip of update_steps."""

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
ALLOW_RE = re.compile(
    r"(?i)\b(?:update_steps|checklist|todo\s*list|track\s+steps|show\s+steps|step\s+list)\b"
    r"|(?:步驟清單|步驟列表|進度清單|進度條|待辦清單|任務清單)"
)


def extract_user_text(raw: str) -> str:
    cleaned = STRIP_T3_INSTRUCTIONS_RE.sub("", raw or "")
    m = re.search(r"<user_request>(.*?)</user_request>", cleaned, re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else cleaned


def main() -> None:
    if is_disabled("pre-tool-update-steps", "t3-update-steps-guard"):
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
                    "Blocked by pre-tool-update-steps hook: personal-defaults.md skips update_steps "
                    "unless the user explicitly asks for a live checklist. Proceed directly without it."
                ),
            }
        )
    )


if __name__ == "__main__":
    main()
