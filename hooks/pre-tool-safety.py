#!/usr/bin/env python3
"""Antigravity PreToolUse hook for run_command and read_file safety guardrails."""

from __future__ import annotations

import json
import os
import re
import shlex
import sys

HOME = os.path.expanduser("~")

# High-sensitivity credential files: never allow direct read_file without manual handling.
DENY_READ_PREFIXES = (
    os.path.join(HOME, ".t3", "userdata", "secrets") + os.sep,
)
DENY_READ_EXACT = {
    os.path.join(HOME, ".gemini", "oauth_creds.json"),
    os.path.join(HOME, ".gemini", "antigravity", "mcp_oauth_tokens.json"),
}
ASK_READ_EXACT = {
    os.path.join(HOME, ".gemini", ".env"),
    os.path.join(HOME, ".gemini", "config", "mcp_config.json"),
    os.path.join(HOME, ".aws", "credentials"),
    os.path.join(HOME, ".netrc"),
}
SSH_PRIVATE_KEY_RE = re.compile(r"^" + re.escape(os.path.join(HOME, ".ssh", "id_")) + r"[^/]+$")

SENSITIVE_PATH_PATTERN = (
    r"(?:"
    r"oauth_creds\.json"
    r"|mcp_oauth_tokens\.json"
    r"|\.t3/userdata/secrets(?:/|\b)"
    r"|\.gemini/\.env\b"
    r"|\.gemini/config/mcp_config\.json\b"
    r"|\.aws/credentials\b"
    r"|(?:/|~)/\.netrc\b"
    r"|\.ssh/id_[a-zA-Z0-9_-]+(?![a-zA-Z0-9_-]|\.pub\b)"
    r")"
)

RTK_PREFIX = r"(?:rtk(?:\s+(?:-[a-zA-Z0-9-]+|bypass|proxy))*\s+)?"

CMD_RULES = [
    (
        "deny",
        re.compile(rf"(?:^|[;&|(]\s*){RTK_PREFIX}git\s+commit\b[^\n;&|]*(?:--no-verify\b|\s-n\b)"),
        "Blocked by pre-tool-safety hook: do not bypass .githooks with git commit --no-verify / -n.",
    ),
    (
        "deny",
        re.compile(rf"(?:^|[;&|(]\s*){RTK_PREFIX}git\s+push\b[^\n;&|]*--no-verify\b"),
        "Blocked by pre-tool-safety hook: do not bypass .githooks with git push --no-verify.",
    ),
    (
        "deny",
        re.compile(rf"(?:^|[;&|(]\s*){RTK_PREFIX}git\s+worktree\s+prune\b"),
        "Blocked by pre-tool-safety hook: leave T3-managed worktree cleanup to T3 Code.",
    ),
    (
        "deny",
        re.compile(
            rf"(?:^|[;&|(]\s*){RTK_PREFIX}(?:env|printenv)\b[^\n|]*\|\s*{RTK_PREFIX}(?:curl|wget|nc|ncat|socat)\b"
            + rf"|{RTK_PREFIX}(?:curl|wget|nc|ncat|socat)\b[^\n;&|]*"
            + SENSITIVE_PATH_PATTERN
            + r"|"
            + SENSITIVE_PATH_PATTERN
            + rf"[^\n|]*\|\s*{RTK_PREFIX}(?:curl|wget|nc|ncat|socat)\b"
        ),
        "Blocked by pre-tool-safety hook: potential credential exfiltration over network.",
    ),
    (
        "deny",
        re.compile(
            r"<(?:\uff5c[^\s>]{1,40}\uff5c|\|(?:endoftext|im_start|im_end|eot_id|begin_of_text|end_of_text|fim_prefix|fim_middle|fim_suffix)\|)>",
        ),
        "Blocked by pre-tool-safety hook: stray LLM control token detected in shell command; regenerate a clean command.",
    ),
    (
        "force_ask",
        re.compile(rf"(?:^|[;&|(]\s*){RTK_PREFIX}git\s+push\b[^\n;&|]*(?:--force(?:-with-lease)?\b|\s-f\b)"),
        "Force push detected; requires explicit user confirmation.",
    ),
    (
        "force_ask",
        re.compile(
            rf"(?:^|[;&|(]\s*){RTK_PREFIX}git\s+(?:reset\s+--hard\b|clean\s+-[a-zA-Z]*f[a-zA-Z]*d|clean\s+-[a-zA-Z]*d[a-zA-Z]*f)"
        ),
        "Destructive git command detected; requires explicit user confirmation.",
    ),
    (
        "force_ask",
        re.compile(SENSITIVE_PATH_PATTERN),
        "Command references sensitive credential/token file; requires explicit user confirmation.",
    ),
]


WORKTREE_REMOVE_RE = re.compile(rf"(?:^|[;&|(]\s*){RTK_PREFIX}git\s+worktree\s+remove\b([^\n;&|)]*)")
MKTEMP_VAR_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)=\$\(\s*mktemp\s+-d\s*\)")
CMD_SEGMENT_SPLIT_RE = re.compile(r"(?:&&|\|\||[;\n|])")
GH_VIEW_CMD_RE = re.compile(rf"^\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*{RTK_PREFIX}gh\s+(?:issue|pr)\s+view\b")
STDOUT_REDIRECT_RE = re.compile(r"(?:^|[^0-9>])(?:1|&)?>>?(?!&)")


def check_gh_view_redirect(cmd: str) -> dict | None:
    """Block `gh issue|pr view ... > file` without `--json` (0-byte non-TTY stdout bug)."""
    for segment in CMD_SEGMENT_SPLIT_RE.split(cmd):
        if not GH_VIEW_CMD_RE.search(segment):
            continue
        if STDOUT_REDIRECT_RE.search(segment) and not re.search(r"(?:^|\s)--json(?:\s|=|$)", segment):
            return {
                "decision": "deny",
                "reason": (
                    "Blocked by pre-tool-safety hook: `gh issue|pr view` redirected without `--json` "
                    "can write 0 bytes in non-TTY shells. Pass `--json <fields> --jq ...` or use `read_issue`."
                ),
            }
    return None


def _is_safe_tmp_worktree_target(target: str, mktemp_vars: set[str]) -> bool:
    if not target:
        return False
    # Allow explicit /tmp/<subpath> with no parent traversal.
    if target.startswith("/tmp/"):
        parts = [p for p in target.split("/") if p]
        return len(parts) >= 2 and ".." not in parts
    # Allow $VAR / ${VAR} created via VAR=$(mktemp -d) in the same command.
    m = re.fullmatch(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", target)
    return bool(m and m.group(1) in mktemp_vars)


def check_worktree_remove(cmd: str) -> dict | None:
    mktemp_vars = set(MKTEMP_VAR_RE.findall(cmd))
    for match in WORKTREE_REMOVE_RE.finditer(cmd):
        tail = match.group(1)
        try:
            tokens = shlex.split(tail)
        except ValueError:
            tokens = tail.split()
        # Strip flags like -f / --force; git worktree remove takes a single path argument.
        positional = [t for t in tokens if not t.startswith("-")]
        if len(positional) != 1 or not _is_safe_tmp_worktree_target(positional[0], mktemp_vars):
            return {
                "decision": "deny",
                "reason": (
                    "Blocked by pre-tool-safety hook: leave T3-managed worktree cleanup to T3 Code "
                    "(only temporary /tmp/ worktrees may be removed)."
                ),
            }
    return None


def check_read_file(args: dict) -> dict | None:
    raw = args.get("Path") or args.get("path") or ""
    if not isinstance(raw, str) or not raw.strip():
        return None
    norm = os.path.realpath(os.path.expanduser(raw))

    if norm in DENY_READ_EXACT or any(norm.startswith(p) for p in DENY_READ_PREFIXES):
        return {
            "decision": "deny",
            "reason": f"Blocked by pre-tool-safety hook: direct read of credential store ({os.path.basename(norm)}) is denied.",
        }

    if norm in ASK_READ_EXACT or (SSH_PRIVATE_KEY_RE.match(norm) and not norm.endswith(".pub")):
        return {
            "decision": "force_ask",
            "reason": f"Reading sensitive credential file ({raw}); requires explicit user confirmation.",
        }

    return None


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    tool_call = payload.get("toolCall") or {}
    name = str(tool_call.get("name") or "")
    args = tool_call.get("args") or {}

    if name == "read_file":
        res = check_read_file(args)
        print(json.dumps(res or {"decision": "allow"}))
        return

    cmd = args.get("CommandLine") or args.get("command") or ""
    wt_res = check_worktree_remove(cmd)
    if wt_res is not None:
        print(json.dumps(wt_res))
        return
    gh_res = check_gh_view_redirect(cmd)
    if gh_res is not None:
        print(json.dumps(gh_res))
        return
    for decision, pattern, reason in CMD_RULES:
        if pattern.search(cmd):
            print(json.dumps({"decision": decision, "reason": reason}))
            return

    print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
