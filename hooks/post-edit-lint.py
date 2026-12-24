#!/usr/bin/env python3
"""Two-stage fast deterministic lint hook for Antigravity (PostToolUse + PreInvocation).

PostToolUse (edit_file|write_file):
  Runs fast single-file syntax/lint checks and stores concise diagnostics in
  <artifactDirectoryPath>/scratch/.post_edit_lint.json without overwriting tool output.

PreInvocation:
  If pending lint diagnostics exist, injects them once as a systemMessage and clears the file.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any

_HOOK_DIR = os.path.dirname(os.path.realpath(__file__))
if _HOOK_DIR not in sys.path:
    sys.path.insert(0, _HOOK_DIR)

from _hook_flags import is_disabled

SKIP_PATH_PARTS = ("/.system_generated/", "/brain/", "/scratch/", "/.git/", "/node_modules/")
JSONC_NAMES = ("tsconfig", "jsconfig")
MAX_FILE_BYTES = 512 * 1024
MAX_ERR_LINES = 12
MAX_ERR_CHARS = 1200


def state_file_path(payload: dict[str, Any]) -> str | None:
    art_dir = payload.get("artifactDirectoryPath") or ""
    if not art_dir:
        return None
    return os.path.join(art_dir, "scratch", ".post_edit_lint.json")


def find_upward(start_dir: str, rel_candidates: tuple[str, ...], max_levels: int = 6) -> str | None:
    cur = os.path.abspath(start_dir)
    for _ in range(max_levels):
        for rel in rel_candidates:
            cand = os.path.join(cur, rel)
            if os.path.isfile(cand) and os.access(cand, os.X_OK):
                return cand
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return None


def detect_rust_edition(file_path: str) -> str:
    cur = os.path.dirname(os.path.abspath(file_path))
    for _ in range(6):
        cargo = os.path.join(cur, "Cargo.toml")
        if os.path.isfile(cargo):
            try:
                with open(cargo, encoding="utf-8", errors="ignore") as f:
                    m = re.search(r'^\s*edition\s*=\s*"(\d{4})"', f.read(), re.MULTILINE)
                if m:
                    return m.group(1)
            except Exception:
                pass
            break
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return "2021"


def truncate_output(text: str) -> str:
    lines = [ln.rstrip() for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) > MAX_ERR_LINES:
        lines = lines[:MAX_ERR_LINES] + [f"... (+{len(lines) - MAX_ERR_LINES} more lines)"]
    out = "\n".join(lines)
    if len(out) > MAX_ERR_CHARS:
        out = out[:MAX_ERR_CHARS] + "..."
    return out


def run_cmd(cmd: list[str], cwd: str | None, timeout: float) -> str | None:
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except Exception:
        return None
    if proc.returncode == 0:
        return None
    combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part and part.strip())
    return truncate_output(combined or f"{os.path.basename(cmd[0])} exited with code {proc.returncode}")


def check_file(path: str) -> str | None:
    norm = path.replace("\\", "/")
    if any(part in norm for part in SKIP_PATH_PARTS):
        return None
    if not os.path.isfile(path):
        return None
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
    except OSError:
        return None

    base = os.path.basename(path)
    _, ext = os.path.splitext(base.lower())
    fdir = os.path.dirname(os.path.abspath(path))

    if ext == ".py":
        ruff = find_upward(fdir, (".venv/bin/ruff", "venv/bin/ruff")) or shutil.which("ruff")
        if ruff:
            return run_cmd([ruff, "check", "--output-format", "concise", "--no-fix", path], fdir, 2.0)
        try:
            with open(path, encoding="utf-8") as f:
                compile(f.read(), path, "exec")
            return None
        except SyntaxError as exc:
            return f"SyntaxError: {exc.msg} (line {exc.lineno})"
        except Exception:
            return None

    if ext == ".json":
        if any(base.lower().startswith(p) for p in JSONC_NAMES) or "/.vscode/" in norm:
            return None
        try:
            with open(path, encoding="utf-8") as f:
                json.load(f)
            return None
        except json.JSONDecodeError as exc:
            return f"JSONDecodeError: {exc.msg} (line {exc.lineno}, col {exc.colno})"
        except Exception:
            return None

    if ext in (".sh", ".bash"):
        bash = shutil.which("bash")
        if bash:
            return run_cmd([bash, "-n", path], fdir, 1.5)
        return None

    if ext == ".rs":
        rustfmt = shutil.which("rustfmt")
        if rustfmt:
            edition = detect_rust_edition(path)
            err = run_cmd([rustfmt, "--check", "--edition", edition, path], fdir, 2.5)
            if err:
                return f"rustfmt --check failed:\n{err}"
        return None

    if ext in (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"):
        oxlint = find_upward(fdir, ("node_modules/.bin/oxlint",)) or shutil.which("oxlint")
        if oxlint:
            return run_cmd([oxlint, "--format", "unix", path], fdir, 2.0)
        biome = find_upward(fdir, ("node_modules/.bin/biome",)) or shutil.which("biome")
        if biome:
            return run_cmd(
                [biome, "lint", "--no-errors-on-unmatched", "--diagnostic-level=error", path],
                fdir,
                2.0,
            )
        if ext in (".js", ".mjs", ".cjs"):
            node = shutil.which("node")
            if node:
                return run_cmd([node, "--check", path], fdir, 1.5)
        return None

    return None


def handle_post_tool_use(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("error"):
        return {}
    state_path = state_file_path(payload)
    if not state_path:
        return {}

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    raw_path = args.get("Path") or args.get("path") or ""
    if not isinstance(raw_path, str) or not raw_path.strip():
        return {}

    cwd = payload.get("cwd") or os.getcwd()
    path = raw_path if os.path.isabs(raw_path) else os.path.abspath(os.path.join(cwd, raw_path))

    err = check_file(path)

    existing: dict[str, str] = {}
    if os.path.isfile(state_path):
        try:
            with open(state_path, encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    existing = {str(k): str(v) for k, v in loaded.items()}
        except Exception:
            existing = {}

    if err:
        existing[path] = err
        os.makedirs(os.path.dirname(state_path), exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
    elif path in existing:
        existing.pop(path, None)
        if existing:
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(existing, f, ensure_ascii=False, indent=2)
        else:
            try:
                os.remove(state_path)
            except OSError:
                pass

    return {}


def handle_pre_invocation(payload: dict[str, Any]) -> dict[str, Any]:
    state_path = state_file_path(payload)
    if not state_path or not os.path.isfile(state_path):
        return {}

    try:
        with open(state_path, encoding="utf-8") as f:
            issues = json.load(f)
    except Exception:
        issues = {}
    finally:
        try:
            os.remove(state_path)
        except OSError:
            pass

    if not isinstance(issues, dict) or not issues:
        return {}

    blocks = [f"- {path}\n{msg}" for path, msg in list(issues.items())[:5]]
    body = (
        "[post-edit-lint] Fast deterministic check found issues in recently edited file(s); "
        "fix them before finishing:\n" + "\n".join(blocks)
    )
    if len(body) > 2500:
        body = body[:2500] + "\n..."

    return {
        "injectSteps": [{"systemMessage": {"systemMessage": body}}],
        "terminationBehavior": "",
    }


def main() -> None:
    if is_disabled("post-edit-lint", "t3-post-edit-lint"):
        print("{}")
        return

    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    event = payload.get("hookEventName") or ""
    if event == "PostToolUse":
        out = handle_post_tool_use(payload)
    elif event == "PreInvocation":
        out = handle_pre_invocation(payload)
    else:
        out = {}

    print(json.dumps(out))


if __name__ == "__main__":
    main()
