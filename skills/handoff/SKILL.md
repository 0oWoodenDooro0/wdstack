---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

Write a structured handoff document summarising the current conversation so a fresh agent can continue the work without guessing what is verified vs assumed. Save to the temporary directory of the user's OS (`$TMPDIR`, else `/tmp`; `%TEMP%` on Windows) - not the current workspace.

Use these sections (omit empty ones only if genuinely N/A):
- **Confirmed Facts & Evidence**: verified state backed by commits, command/test outputs, or `file:line`.
- **Assumptions & Uncertainties**: open questions, unverified hypotheses, or blockers.
- **Decisions & Rejected Options**: key choices made and why alternatives were dropped.
- **Artifact Pointers**: paths or URLs to specs, plans, ADRs, issues, commits, or diffs (do not duplicate their content).
- **Next Action & Verification Target**: concrete next step and how to verify it succeeded.
- **Suggested Skills**: skills the next agent should read and follow.

Redact any sensitive information, such as API keys, passwords, or personally identifiable information.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
