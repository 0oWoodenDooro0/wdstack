#!/usr/bin/env python3
"""Antigravity Stop hook preventing premature turn-end while background tasks run."""

import json
import os
import sys


def last_tool_was_schedule(transcript_path: str) -> bool:
    if not transcript_path or not os.path.isfile(transcript_path):
        return False
    try:
        with open(transcript_path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - 16384))
            lines = f.read().decode("utf-8", errors="ignore").splitlines()
        for line in reversed(lines):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except Exception:
                continue
            tool_calls = entry.get("tool_calls")
            if isinstance(tool_calls, list) and tool_calls:
                names = [tc.get("name", "") for tc in tool_calls if isinstance(tc, dict)]
                return "schedule" in names
            tool = entry.get("tool") or entry.get("toolName") or ""
            if tool:
                return tool == "schedule"
            if entry.get("type") in ("USER_INPUT", "user"):
                return False
    except Exception:
        return False
    return False


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "stop"}))
        return

    termination_reason = payload.get("terminationReason", "")
    fully_idle = payload.get("fullyIdle", True)
    continuation_active = payload.get("continuationActive", False)
    transcript_path = payload.get("transcriptPath", "")

    if (
        termination_reason == "NO_TOOL_CALL"
        and fully_idle is False
        and not continuation_active
        and not last_tool_was_schedule(transcript_path)
    ):
        print(
            json.dumps(
                {
                    "decision": "continue",
                    "reason": (
                        "A background task is still running (fullyIdle=false). "
                        "Per t3-background-commands.md, do not end the turn with a status message; "
                        "call schedule(DurationSeconds=600, TimerCondition='<task-id>', Prompt='Check <task-id>') "
                        "and wait for wakeup."
                    ),
                }
            )
        )
        return

    print(json.dumps({"decision": "stop"}))


if __name__ == "__main__":
    main()
