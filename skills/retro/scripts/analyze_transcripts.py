#!/usr/bin/env python3
"""Analyze Antigravity transcript.jsonl files for harness/workflow telemetry."""

from __future__ import annotations

import argparse
from collections import Counter
import glob
import json
import os
import re
import statistics
from typing import Any

HOME_DIR = os.path.expanduser("~")
DEFAULT_BRAIN_GLOB = os.path.join(
    HOME_DIR, ".t3", "userdata", "providers", "antigravity", "*", "antigravity-acp", "brain"
)
DEFAULT_SKILLS_DIR = os.path.join(HOME_DIR, ".gemini", "config", "skills")
DEFAULT_FRICTION_LOG = os.path.join(HOME_DIR, ".gemini", "config", "friction-log.md")
SKILL_PATH_RE = re.compile(r"/skills/([a-zA-Z0-9][a-zA-Z0-9_-]*)/SKILL\.md")


def find_default_brain_dir() -> str:
    matches = sorted(glob.glob(DEFAULT_BRAIN_GLOB), key=os.path.getmtime, reverse=True)
    if not matches:
        raise SystemExit("No Antigravity brain directory found; pass --brain-dir or --session.")
    return matches[0]


def unquote_arg(val: Any) -> str:
    if not isinstance(val, str):
        return str(val or "")
    s = val.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            return json.loads(s)
        except Exception:
            return s[1:-1]
    return s


def is_delegate_call(name: str, args: dict[str, Any]) -> bool:
    if name in ("mcp_t3-code_delegate_task", "invoke_subagent"):
        return True
    if name == "call_mcp_tool":
        srv = unquote_arg(args.get("ServerName") or args.get("serverName"))
        tool = unquote_arg(args.get("ToolName") or args.get("toolName"))
        return srv == "t3-code" and tool == "delegate_task"
    if name == "mcp_t3-code_tool_call":
        target = unquote_arg(args.get("name"))
        return target == "delegate_task"
    return False


def analyze_file(path: str) -> dict[str, Any]:
    session_id = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(path))))
    turns = 0
    user_turns = 0
    turn1_prompt_tokens = 0
    uncached_in = 0
    cache_read = 0
    out_tokens = 0
    tools: Counter[str] = Counter()
    models: Counter[str] = Counter()
    skills_read: set[str] = set()
    delegates = 0
    mcp_other = 0
    started_at = ""

    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except Exception:
                continue

            if not started_at and entry.get("created_at"):
                started_at = str(entry["created_at"])

            etype = entry.get("type")
            if etype == "USER_INPUT" and entry.get("source") == "USER_EXPLICIT":
                user_turns += 1
                continue

            if etype != "PLANNER_RESPONSE":
                continue

            turns += 1
            in_tok = int(entry.get("input_tokens") or 0)
            cr_tok = int(entry.get("cache_read_tokens") or 0)
            o_tok = int(entry.get("output_tokens") or 0)
            if turns == 1:
                turn1_prompt_tokens = in_tok + cr_tok
            uncached_in += in_tok
            cache_read += cr_tok
            out_tokens += o_tok
            if entry.get("model"):
                models[str(entry["model"])] += 1

            for tc in entry.get("tool_calls") or []:
                if not isinstance(tc, dict):
                    continue
                name = str(tc.get("name") or "unknown")
                tools[name] += 1
                args = tc.get("args") or {}
                if isinstance(args, dict):
                    if is_delegate_call(name, args):
                        delegates += 1
                    elif name.startswith("mcp_") or name == "call_mcp_tool":
                        mcp_other += 1

                    if name == "read_file":
                        p = unquote_arg(args.get("Path") or args.get("path"))
                        m = SKILL_PATH_RE.search(p)
                        if m:
                            skills_read.add(m.group(1))
                    elif name == "run_command":
                        cmd = unquote_arg(args.get("CommandLine") or args.get("command"))
                        for m in SKILL_PATH_RE.finditer(cmd):
                            skills_read.add(m.group(1))
                else:
                    if name in ("mcp_t3-code_delegate_task", "invoke_subagent"):
                        delegates += 1
                    elif name.startswith("mcp_") or name == "call_mcp_tool":
                        mcp_other += 1

    total_in = uncached_in + cache_read
    cache_pct = (cache_read / total_in * 100.0) if total_in else 0.0
    total_tool_calls = sum(tools.values())

    return {
        "session_id": session_id,
        "started_at": started_at[:19],
        "model": models.most_common(1)[0][0] if models else "",
        "user_turns": user_turns,
        "turns": turns,
        "turn1_tokens": turn1_prompt_tokens,
        "uncached_in": uncached_in,
        "cache_read": cache_read,
        "cache_hit_pct": round(cache_pct, 1),
        "out_tokens": out_tokens,
        "tool_calls": total_tool_calls,
        "run_command": tools["run_command"],
        "file_tools": tools["read_file"] + tools["edit_file"] + tools["write_file"],
        "update_steps": tools["update_steps"],
        "delegates": delegates,
        "mcp_other": mcp_other,
        "skills_read": sorted(skills_read),
        "all_tools": dict(tools),
        "top_tools": dict(tools.most_common(8)),
    }


def audit_repos(repos_dir: str) -> dict[str, Any]:
    missing_guardrails: list[dict[str, Any]] = []
    protected: list[str] = []
    if not os.path.isdir(repos_dir):
        return {"repos_dir": repos_dir, "error": "directory not found"}

    for name in sorted(os.listdir(repos_dir)):
        pp = os.path.join(repos_dir, name)
        if not os.path.isdir(pp) or not os.path.exists(os.path.join(pp, ".git")):
            continue
        has_agents = os.path.exists(os.path.join(pp, "AGENTS.md"))
        has_hooks = os.path.isdir(os.path.join(pp, ".githooks")) or os.path.isdir(
            os.path.join(pp, ".husky")
        )
        has_ci = os.path.isdir(os.path.join(pp, ".github", "workflows"))
        hooks_wired = False
        gcfg = os.path.join(pp, ".git", "config")
        if os.path.isfile(gcfg):
            with open(gcfg, errors="ignore") as f:
                hooks_wired = "hooksPath" in f.read()
        if has_hooks and hooks_wired:
            protected.append(name)
        else:
            missing = []
            if not has_agents:
                missing.append("AGENTS.md")
            if not has_hooks:
                missing.append(".githooks")
            elif not hooks_wired:
                missing.append("core.hooksPath")
            if not has_ci:
                missing.append("CI")
            missing_guardrails.append({"repo": name, "missing": missing})

    return {
        "repos_dir": repos_dir,
        "protected_repos": protected,
        "missing_guardrails": missing_guardrails,
    }


def count_friction_entries(path: str) -> int:
    if not os.path.isfile(path):
        return 0
    with open(path, encoding="utf-8", errors="ignore") as f:
        return sum(1 for line in f if line.lstrip().startswith("- 20"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--brain-dir", help="Antigravity brain directory")
    ap.add_argument("--session", help="Specific conversation ID or path to transcript.jsonl")
    ap.add_argument("--last", type=int, default=15, help="Analyze N most recent sessions (default: 15)")
    ap.add_argument("--min-turns", type=int, default=2, help="Skip sessions with fewer planner turns (default: 2)")
    ap.add_argument("--audit-repos", help="Directory of git repos to audit for guardrails")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args()

    paths: list[str] = []
    if args.session:
        if os.path.isfile(args.session):
            paths = [args.session]
        else:
            bdir = args.brain_dir or find_default_brain_dir()
            p = os.path.join(bdir, args.session, ".system_generated", "logs", "transcript.jsonl")
            if not os.path.isfile(p):
                raise SystemExit(f"Transcript not found: {p}")
            paths = [p]
    else:
        bdir = args.brain_dir or find_default_brain_dir()
        candidates = sorted(
            glob.glob(os.path.join(bdir, "*", ".system_generated", "logs", "transcript.jsonl")),
            key=os.path.getmtime,
            reverse=True,
        )
        paths = candidates

    rows: list[dict[str, Any]] = []
    for p in paths:
        r = analyze_file(p)
        if not args.session and r["turns"] < args.min_turns:
            continue
        rows.append(r)
        if not args.session and len(rows) >= args.last:
            break

    if not rows:
        print("No matching transcripts found.")
        return

    agg_tools: Counter[str] = Counter()
    agg_skills: Counter[str] = Counter()
    model_stats: dict[str, dict[str, int]] = {}
    for r in rows:
        agg_tools.update(r.pop("all_tools", r["top_tools"]))
        agg_skills.update(r["skills_read"])
        m = r["model"] or "unknown"
        ms = model_stats.setdefault(m, {"sessions": 0, "turns": 0, "tokens": 0})
        ms["sessions"] += 1
        ms["turns"] += r["turns"]
        ms["tokens"] += r["uncached_in"] + r["cache_read"] + r["out_tokens"]

    unused_skills: list[str] = []
    if os.path.isdir(DEFAULT_SKILLS_DIR):
        all_custom = sorted(
            d
            for d in os.listdir(DEFAULT_SKILLS_DIR)
            if os.path.isfile(os.path.join(DEFAULT_SKILLS_DIR, d, "SKILL.md"))
        )
        unused_skills = [sk for sk in all_custom if sk not in agg_skills]

    summary: dict[str, Any] = {
        "sessions": len(rows),
        "total_user_turns": sum(r["user_turns"] for r in rows),
        "median_turns": round(statistics.median(r["turns"] for r in rows), 1),
        "mean_turns": round(statistics.mean(r["turns"] for r in rows), 1),
        "median_turn1_tokens": int(statistics.median(r["turn1_tokens"] for r in rows)),
        "mean_cache_hit_pct": round(statistics.mean(r["cache_hit_pct"] for r in rows), 1),
        "total_tool_calls": sum(r["tool_calls"] for r in rows),
        "run_command_calls": sum(r["run_command"] for r in rows),
        "file_tool_calls": sum(r["file_tools"] for r in rows),
        "update_steps_calls": sum(r["update_steps"] for r in rows),
        "delegate_calls": sum(r["delegates"] for r in rows),
        "avg_skills_read": round(statistics.mean(len(r["skills_read"]) for r in rows), 2),
        "top_tools": dict(agg_tools.most_common(10)),
        "top_skills": dict(agg_skills.most_common(10)),
        "unused_custom_skills": unused_skills,
        "models": model_stats,
        "global_friction_entries": count_friction_entries(DEFAULT_FRICTION_LOG),
    }
    if args.audit_repos:
        summary["repo_audit"] = audit_repos(args.audit_repos)

    if args.json:
        print(json.dumps({"summary": summary, "sessions": rows}, indent=2))
        return

    print(
        f"{'Session':10s} {'Started':19s} {'Usr':>3s} {'Turns':>5s} {'T1Tok':>7s} {'Cache%':>6s} "
        f"{'Tools':>5s} {'Bash':>4s} {'File':>4s} {'Step':>4s} {'Dlg':>3s} {'Skills':>6s}  Model"
    )
    print("-" * 108)
    for r in rows:
        print(
            f"{r['session_id'][:8]:10s} {r['started_at']:19s} {r['user_turns']:3d} {r['turns']:5d} "
            f"{r['turn1_tokens']:7d} {r['cache_hit_pct']:5.1f}% {r['tool_calls']:5d} {r['run_command']:4d} "
            f"{r['file_tools']:4d} {r['update_steps']:4d} {r['delegates']:3d} {len(r['skills_read']):6d}  {r['model']}"
        )
    print("-" * 108)
    print(
        f"Summary ({summary['sessions']} sessions, {summary['total_user_turns']} user turns): "
        f"median turns={summary['median_turns']} (mean {summary['mean_turns']}), "
        f"median T1 prompt={summary['median_turn1_tokens']} tok, "
        f"mean cache={summary['mean_cache_hit_pct']}%, "
        f"bash={summary['run_command_calls']} vs file={summary['file_tool_calls']} vs "
        f"update_steps={summary['update_steps_calls']} vs delegates={summary['delegate_calls']}, "
        f"avg skills read={summary['avg_skills_read']}"
    )
    print("Top tools:", ", ".join(f"{k}={v}" for k, v in summary["top_tools"].items()))
    model_parts = [
        f"{m}({v['sessions']}s/{v['turns']}t/{v['tokens']/1e6:.2f}M)"
        for m, v in sorted(model_stats.items(), key=lambda kv: kv[1]["tokens"], reverse=True)
    ]
    print("Models:", ", ".join(model_parts))
    print(
        f"Global friction log ({DEFAULT_FRICTION_LOG}): {summary['global_friction_entries']} entries"
    )
    if args.audit_repos and "repo_audit" in summary:
        ra = summary["repo_audit"]
        print(
            f"Repo guardrails ({ra.get('repos_dir')}): "
            f"{len(ra.get('protected_repos', []))} protected, "
            f"{len(ra.get('missing_guardrails', []))} missing"
        )
        for item in ra.get("missing_guardrails", []):
            print(f"  - {item['repo']}: missing {', '.join(item['missing'])}")


if __name__ == "__main__":
    main()
