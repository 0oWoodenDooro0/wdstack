#!/usr/bin/env python3
"""Health check for wdstack repository integrity, ~/.gemini/config symlinks, and T3 ACP bridge."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_DIR = Path(__file__).resolve().parent
HARDCODED_HOME_RE = re.compile(r"/home/[^/\s]+/")
HOOK_SCRIPT_RE = re.compile(r"\$HOME/\.gemini/config/hooks/([A-Za-z0-9._-]+\.py)")
FRONTMATTER_RE = re.compile(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n")


def add_issue(issues: list[dict[str, str]], severity: str, code: str, message: str) -> None:
    issues.append({"severity": severity, "code": code, "message": message})


def check_repo(repo_dir: Path, issues: list[dict[str, str]]) -> None:
    hooks_json = repo_dir / "hooks.json"
    if not hooks_json.is_file():
        add_issue(issues, "error", "MISSING_HOOKS_JSON", f"Missing {hooks_json}")
    else:
        try:
            data = json.loads(hooks_json.read_text(encoding="utf-8"))
        except Exception as exc:
            add_issue(issues, "error", "INVALID_HOOKS_JSON", f"Invalid hooks.json: {exc}")
            data = None

        if isinstance(data, dict):
            for hook_name, spec in data.items():
                if not isinstance(spec, dict):
                    continue
                for event_name, entries in spec.items():
                    if event_name == "enabled" or not isinstance(entries, list):
                        continue
                    for entry in entries:
                        if not isinstance(entry, dict):
                            continue
                        handlers = entry.get("hooks") if isinstance(entry.get("hooks"), list) else [entry]
                        for handler in handlers:
                            if not isinstance(handler, dict):
                                continue
                            cmd = str(handler.get("command") or "")
                            if HARDCODED_HOME_RE.search(cmd):
                                add_issue(
                                    issues,
                                    "error",
                                    "HARDCODED_HOME_PATH",
                                    f"hooks.json ({hook_name}) has hardcoded /home/<user> path: {cmd}",
                                )
                            m = HOOK_SCRIPT_RE.search(cmd)
                            if m:
                                script = repo_dir / "hooks" / m.group(1)
                                if not script.is_file():
                                    add_issue(
                                        issues,
                                        "error",
                                        "MISSING_HOOK_SCRIPT",
                                        f"hooks.json ({hook_name}) references missing script: {script}",
                                    )

    rules_dir = repo_dir / "rules"
    if rules_dir.is_dir():
        for rule_file in sorted(rules_dir.glob("*.md")):
            text = rule_file.read_text(encoding="utf-8")
            m = FRONTMATTER_RE.match(text)
            if not m or not re.search(r"^\s*trigger\s*:", m.group(1), re.MULTILINE):
                add_issue(
                    issues,
                    "warning",
                    "RULE_MISSING_TRIGGER",
                    f"Rule {rule_file.name} is missing YAML frontmatter 'trigger:'",
                )

    skills_dir = repo_dir / "skills"
    if skills_dir.is_dir():
        for entry in sorted(skills_dir.iterdir()):
            if entry.is_dir() and not (entry / "SKILL.md").is_file():
                add_issue(
                    issues,
                    "error",
                    "SKILL_MISSING_MD",
                    f"Skill directory missing SKILL.md: {entry}",
                )

    if (repo_dir / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "-C", str(repo_dir), "config", "--get", "core.hooksPath"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0 or proc.stdout.strip() != ".githooks":
                add_issue(
                    issues,
                    "warning",
                    "GIT_HOOKS_PATH",
                    f"git core.hooksPath is {proc.stdout.strip()!r} (expected '.githooks')",
                )
        except OSError as exc:
            add_issue(
                issues,
                "warning",
                "GIT_UNAVAILABLE",
                f"Unable to check git core.hooksPath: {exc}",
            )


def check_symlink(path: Path, expected_name: str, issues: list[dict[str, str]]) -> None:
    if not path.is_symlink():
        if not path.exists():
            add_issue(issues, "error", "MISSING_LINK", f"Missing symlink: {path}")
        else:
            add_issue(issues, "warning", "NOT_SYMLINK", f"Expected symlink at {path} (found regular file/dir)")
        return
    if not path.exists():
        target = os.readlink(path)
        add_issue(issues, "error", "BROKEN_LINK", f"Broken symlink: {path} -> {target}")
        return
    resolved = path.resolve()
    if resolved.name != expected_name:
        add_issue(
            issues,
            "warning",
            "UNEXPECTED_LINK_TARGET",
            f"Symlink {path} resolves to {resolved} (expected basename {expected_name})",
        )


def check_home_and_t3(home_dir: Path, issues: list[dict[str, str]]) -> None:
    gemini_cfg = home_dir / ".gemini" / "config"
    for item in ("skills", "rules", "hooks", "hooks.json"):
        check_symlink(gemini_cfg / item, item, issues)

    friction_log = gemini_cfg / "friction-log.md"
    if friction_log.is_symlink():
        add_issue(
            issues,
            "error",
            "FRICTION_LOG_SYMLINKED",
            f"{friction_log} must be a local-only file, not a symlink",
        )
    elif not friction_log.is_file():
        add_issue(
            issues,
            "warning",
            "MISSING_FRICTION_LOG",
            f"Local friction log missing: {friction_log} (run ./install.sh to seed)",
        )

    agents_skills = home_dir / ".agents" / "skills"
    check_symlink(agents_skills, "skills", issues)

    # Check T3 Code Antigravity ACP provider bridges if present
    t3_providers = home_dir / ".t3" / "userdata" / "providers" / "antigravity"
    if t3_providers.is_dir():
        expected_skills = os.path.normpath(str(gemini_cfg / "skills"))
        cfg_dirs = [d for d in sorted(t3_providers.glob("*/config")) if d.is_dir()]
        bridged_count = 0
        unbridged_providers: list[str] = []

        for cfg_dir in cfg_dirs:
            provider_id = cfg_dir.parent.name[:12]

            # Validate any symlinks that exist in this provider config (broken links are errors)
            for item in ("hooks.json", "rules", "skills", "mcp_config.json"):
                candidate = cfg_dir / item
                if candidate.is_symlink():
                    check_symlink(candidate, item, issues)

            has_hooks = (cfg_dir / "hooks.json").exists()
            has_rules = (cfg_dir / "rules").exists()
            if has_hooks and has_rules:
                bridged_count += 1
            else:
                missing = [k for k, ok in (("hooks.json", has_hooks), ("rules", has_rules)) if not ok]
                unbridged_providers.append(f"{provider_id} (missing {', '.join(missing)})")

            skills_json = cfg_dir / "skills.json"
            skills_link = cfg_dir / "skills"
            if skills_json.is_file():
                try:
                    sdata = json.loads(skills_json.read_text(encoding="utf-8"))
                    entries = sdata.get("entries") if isinstance(sdata, dict) else []
                    paths = [
                        os.path.normpath(os.path.expanduser(str(e.get("path", ""))))
                        for e in (entries or [])
                        if isinstance(e, dict) and e.get("path")
                    ]
                    if expected_skills not in paths:
                        add_issue(
                            issues,
                            "warning",
                            "T3_SKILLS_BRIDGE_MISSING",
                            f"{skills_json} does not list {expected_skills}",
                        )
                except Exception as exc:
                    add_issue(
                        issues,
                        "error",
                        "T3_SKILLS_JSON_INVALID",
                        f"Invalid {skills_json}: {exc}",
                    )
            elif not skills_link.exists():
                add_issue(
                    issues,
                    "warning",
                    "T3_SKILLS_BRIDGE_MISSING",
                    f"Provider {provider_id} has neither skills.json nor skills symlink",
                )

        if cfg_dirs and bridged_count == 0:
            add_issue(
                issues,
                "error",
                "T3_NO_BRIDGED_PROVIDER",
                "No T3 Antigravity provider config has hooks.json and rules bridged",
            )
        elif unbridged_providers:
            add_issue(
                issues,
                "warning",
                "T3_PARTIAL_BRIDGE",
                "Other T3 Antigravity provider configs without hooks/rules bridge: "
                + "; ".join(unbridged_providers),
            )


def check_optional_tools(issues: list[dict[str, str]]) -> None:
    if not shutil.which("rtk"):
        add_issue(
            issues,
            "warning",
            "OPTIONAL_RTK_MISSING",
            "Optional 'rtk' CLI not found in PATH (t3-rtk-rewrite will fail open)",
        )


def build_report(repo_dir: Path, home_dir: Path) -> dict[str, Any]:
    issues: list[dict[str, str]] = []
    check_repo(repo_dir, issues)
    check_home_and_t3(home_dir, issues)
    check_optional_tools(issues)

    errors = sum(1 for i in issues if i["severity"] == "error")
    warnings = sum(1 for i in issues if i["severity"] == "warning")
    status = "error" if errors else ("warning" if warnings else "ok")
    return {
        "status": status,
        "repo": str(repo_dir),
        "home": str(home_dir),
        "summary": {"errors": errors, "warnings": warnings},
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnose wdstack repo, symlinks, and T3 ACP bridge health")
    parser.add_argument("--home", default=str(Path.home()), help="Override HOME directory (for testing)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
    args = parser.parse_args()

    report = build_report(REPO_DIR, Path(args.home))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"wdstack doctor: {report['status'].upper()} (errors={report['summary']['errors']}, warnings={report['summary']['warnings']})")
        for issue in report["issues"]:
            print(f"  [{issue['severity']}] {issue['code']}: {issue['message']}")

    if report["summary"]["errors"] > 0:
        return 1
    if args.strict and report["summary"]["warnings"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
