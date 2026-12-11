---
trigger: always_on
---
# Long-Running Commands in T3 Code (Antigravity ACP)

Ending a turn while a backgrounded `run_command` (>10s) is still running marks the T3 thread completed and fails to wake on finish (enforced by `stop-bg-guard.py`).

- Run verification/builds directly in this thread first (combine lint/checks/tests into one command with `WaitMsBeforeAsync: 10000`; don't spawn a `delegate_task` just to wrap a shell command).
- If it backgrounds and no independent work remains, call `schedule(DurationSeconds: 600, TimerCondition: "<task-id>", Prompt: "Check <task-id>")` as your final tool call and end the turn with a brief waiting line. Read output via `manage_task(Action: "status")` on wakeup.
- Use `delegate_task` (`mode: "async"`) for builds/tests only for parallel worktrees or heavy-output offload.
