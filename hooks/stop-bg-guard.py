#!/usr/bin/env python3
"""Antigravity Stop hook preventing premature turn-end while background tasks run."""

import json
import os
import re
import sys

_HOOK_DIR = os.path.dirname(os.path.realpath(__file__))
if _HOOK_DIR not in sys.path:
    sys.path.insert(0, _HOOK_DIR)

from _hook_flags import is_disabled

_TASK_ID_RE = re.compile(r"background task with task id:\s*([^\s\"']+)")
_CANCELLED_RE = re.compile(r'Task\s+"([^"]+)"\s+cancelled\.')
_FINISHED_RE = re.compile(r'Task id\s+"([^"]+)"\s+finished')
_SENDER_RE = re.compile(r"\bsender=([^\s]+)")


def _strip_quotes(val: object) -> str:
    if not isinstance(val, str):
        return ""
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        return s[1:-1]
    return s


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


def has_active_schedule(transcript_path: str) -> bool:
    """Return True when the last tool was schedule or an earlier schedule timer is still active."""
    if last_tool_was_schedule(transcript_path):
        return True
    if not transcript_path or not os.path.isfile(transcript_path):
        return False
    try:
        with open(transcript_path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - 131072))
            lines = f.read().decode("utf-8", errors="ignore").splitlines()
    except Exception:
        return False

    active_schedules: dict[str, str] = {}
    pending_cond: str | None = None

    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        try:
            entry = json.loads(raw)
        except Exception:
            continue

        tool_calls = entry.get("tool_calls")
        if isinstance(tool_calls, list) and tool_calls:
            for tc in tool_calls:
                if isinstance(tc, dict) and tc.get("name") == "schedule":
                    args = tc.get("args") or {}
                    pending_cond = _strip_quotes(args.get("TimerCondition", ""))
                    break

        content = entry.get("content")
        if not isinstance(content, str) or not content:
            continue

        if pending_cond is not None:
            if entry.get("status") == "RUNNING":
                m = _TASK_ID_RE.search(content)
                if m:
                    active_schedules[m.group(1)] = pending_cond
                    pending_cond = None
                    continue
            elif entry.get("status") == "ERROR" or "Wait cancelled" in content:
                pending_cond = None

        for m in _CANCELLED_RE.finditer(content):
            active_schedules.pop(m.group(1), None)

        finished_ids = {m.group(1) for m in _FINISHED_RE.finditer(content)}
        finished_ids.update(m.group(1) for m in _SENDER_RE.finditer(content))
        if finished_ids:
            for sched_id in list(active_schedules):
                cond = active_schedules[sched_id]
                if sched_id in finished_ids or (
                    cond and cond not in ("never", "any") and cond in finished_ids
                ):
                    active_schedules.pop(sched_id, None)

    return bool(active_schedules)


def main() -> None:
    if is_disabled("stop-bg-guard", "t3-background-stop-guard"):
        print(json.dumps({"decision": "stop"}))
        return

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
        and not has_active_schedule(transcript_path)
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
