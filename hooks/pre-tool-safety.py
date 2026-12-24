#!/usr/bin/env python3
"""Antigravity PreToolUse hook for run_command, read_file, and edit/write safety guardrails."""

from __future__ import annotations

import errno
import json
import os
import re
import shlex
import sys

_HOOK_DIR = os.path.dirname(os.path.realpath(__file__))
if _HOOK_DIR not in sys.path:
    sys.path.insert(0, _HOOK_DIR)

from _hook_flags import is_disabled

HOME = os.path.expanduser("~")

# Dedicated linter/formatter/ignore config files: allow first-time creation,
# but require explicit confirmation before modifying existing rules.
PROTECTED_CONFIG_FILES = frozenset(
    {
        # JS / TS linters & formatters
        ".eslintrc",
        ".eslintrc.js",
        ".eslintrc.cjs",
        ".eslintrc.mjs",
        ".eslintrc.json",
        ".eslintrc.yml",
        ".eslintrc.yaml",
        "eslint.config.js",
        "eslint.config.mjs",
        "eslint.config.cjs",
        "eslint.config.ts",
        "eslint.config.mts",
        "eslint.config.cts",
        ".prettierrc",
        ".prettierrc.js",
        ".prettierrc.cjs",
        ".prettierrc.mjs",
        ".prettierrc.json",
        ".prettierrc.yml",
        ".prettierrc.yaml",
        ".prettierrc.toml",
        "prettier.config.js",
        "prettier.config.cjs",
        "prettier.config.mjs",
        "prettier.config.ts",
        "biome.json",
        "biome.jsonc",
        ".oxlintrc.json",
        "oxlint.config.ts",
        "oxlint.config.mjs",
        "oxlint.config.js",
        ".stylelintrc",
        ".stylelintrc.json",
        ".stylelintrc.yml",
        ".stylelintrc.yaml",
        ".stylelintrc.js",
        "stylelint.config.js",
        "stylelint.config.mjs",
        ".markdownlint.json",
        ".markdownlint.jsonc",
        ".markdownlint.yaml",
        ".markdownlint.yml",
        ".markdownlint-cli2.jsonc",
        ".markdownlint-cli2.yaml",
        ".markdownlint-cli2.cjs",
        ".markdownlint-cli2.mjs",
        # Ignore files that silently bypass checks
        ".eslintignore",
        ".prettierignore",
        ".stylelintignore",
        ".markdownlintignore",
        ".ruffignore",
        # Python / Rust / Go lint & format configs
        "ruff.toml",
        ".ruff.toml",
        ".flake8",
        ".pylintrc",
        "pylintrc",
        "mypy.ini",
        ".mypy.ini",
        "rustfmt.toml",
        ".rustfmt.toml",
        "clippy.toml",
        ".clippy.toml",
        ".golangci.yml",
        ".golangci.yaml",
    }
)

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


def _path_exists_fail_closed(path: str) -> bool:
    try:
        os.lstat(path)
        return True
    except OSError as exc:
        return exc.errno != errno.ENOENT


def check_config_protection(args: dict, cwd: str) -> dict | None:
    """Require confirmation before modifying an existing linter/formatter/ignore config."""
    if is_disabled("config-protection"):
        return None
    raw = args.get("Path") or args.get("path") or ""
    if not isinstance(raw, str) or not raw.strip():
        return None
    expanded = os.path.expanduser(raw)
    target = os.path.abspath(expanded if os.path.isabs(expanded) else os.path.join(cwd, expanded))
    resolved = os.path.realpath(target)

    matched_path: str | None = None
    matched_basename = ""
    for candidate in (target, resolved):
        base = os.path.basename(candidate)
        if base.lower() in PROTECTED_CONFIG_FILES:
            matched_path = candidate
            matched_basename = base
            break

    if matched_path is None:
        return None

    # Allow first-time creation (ENOENT); fail closed on any other lstat error or dangling symlink.
    if not _path_exists_fail_closed(target) and not _path_exists_fail_closed(matched_path):
        return None

    return {
        "decision": "force_ask",
        "reason": (
            f"Modifying existing linter/formatter config ({matched_basename}); fix source code to satisfy "
            "rules instead, or confirm if this config change is intentional."
        ),
    }


def _emit_force_ask(reason: str) -> None:
    print(json.dumps({"decision": "force_ask", "reason": reason}))


def main() -> None:
    if is_disabled("pre-tool-safety", "t3-safety-gate"):
        print(json.dumps({"decision": "allow"}))
        return

    try:
        payload = json.load(sys.stdin)
    except Exception:
        _emit_force_ask("pre-tool-safety hook could not parse tool payload; confirm before proceeding.")
        return

    if not isinstance(payload, dict):
        _emit_force_ask("pre-tool-safety hook received non-object tool payload; confirm before proceeding.")
        return

    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        _emit_force_ask("pre-tool-safety hook received malformed toolCall; confirm before proceeding.")
        return
    name = str(tool_call.get("name") or "")
    args = tool_call.get("args")
    if args is None:
        args = {}
    if not isinstance(args, dict):
        _emit_force_ask("pre-tool-safety hook received malformed toolCall.args; confirm before proceeding.")
        return

    if name == "read_file":
        res = check_read_file(args)
        print(json.dumps(res or {"decision": "allow"}))
        return

    if name in ("edit_file", "write_file"):
        cwd = str(payload.get("cwd") or os.getcwd())
        res = check_config_protection(args, cwd)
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
