#!/usr/bin/env python3
"""Stage git diff artifacts and classify review scope in one deterministic pass."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TEST_PATTERNS = [
    "*Test.*",
    "*_test.*",
    "test_*.*",
    "*.test.*",
    "*.spec.*",
    "**/src/test/**",
    "src/test/**",
    "tests/**",
    "__tests__/**",
]

STANDARD_CANDIDATES = (
    "CODING_STANDARDS.md",
    "CONTRIBUTING.md",
    "docs/CODING_STANDARDS.md",
    "docs/CONTRIBUTING.md",
)

POLICY_BASENAMES = {
    "AGENTS.md",
    "CLAUDE.md",
    "CODING_STANDARDS.md",
    "CONTRIBUTING.md",
    ".gitlab-ci.yml",
}

POLICY_PREFIXES = (
    ".githooks/",
    ".husky/",
    ".github/workflows/",
)


def run_git(args: list[str], cwd: str | None = None, check: bool = True) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def resolve_base(base_arg: str | None, cwd: str | None) -> str:
    if base_arg:
        return run_git(["rev-parse", "--verify", base_arg], cwd=cwd).strip()
    for ref in ("origin/master", "origin/main", "master", "main"):
        proc = subprocess.run(
            ["git", "merge-base", ref, "HEAD"],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    raise RuntimeError(
        "Could not resolve base ref (tried origin/master, origin/main, master, main); pass --base <ref>."
    )


def is_policy_file(path: str) -> bool:
    norm = path.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return os.path.basename(norm) in POLICY_BASENAMES or any(norm.startswith(p) for p in POLICY_PREFIXES)


def detect_policy_files(diff_args: list[str], cwd: str | None) -> list[str]:
    out = run_git(["diff", "--no-renames", "--name-only", *diff_args], cwd=cwd)
    return sorted({line.strip() for line in out.splitlines() if line.strip() and is_policy_file(line.strip())})


def stage_base_standards(base_sha: str, out_dir: Path, cwd: str | None) -> dict[str, str]:
    base_dir = out_dir / "base-standards"
    if base_dir.exists():
        shutil.rmtree(base_dir)
    staged: dict[str, str] = {}
    for rel in STANDARD_CANDIDATES:
        proc = subprocess.run(
            ["git", "show", f"{base_sha}:{rel}"],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if proc.returncode == 0:
            dest = base_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(proc.stdout, encoding="utf-8")
            staged[rel] = str(dest)
    return staged


def count_numstat(diff_args: list[str], pathspecs: list[str], cwd: str | None) -> tuple[int, int]:
    out = run_git(["diff", "-M", "--numstat", *diff_args, "--", *pathspecs], cwd=cwd)
    files = 0
    lines = 0
    for row in out.splitlines():
        parts = row.split("\t")
        if len(parts) < 3:
            continue
        files += 1
        for col in parts[:2]:
            if col.isdigit():
                lines += int(col)
    return files, lines


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage review diff artifacts into a directory.")
    parser.add_argument("--out", required=True, help="Output directory for staged artifacts.")
    parser.add_argument("--repo", default=None, help="Repository directory (default: cwd).")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--base", default=None, help="Fixed-point base ref/commit.")
    mode_group.add_argument("--wip", action="store_true", help="Diff uncommitted WIP against HEAD.")
    mode_group.add_argument("--incr", default=None, help="Incremental re-check diff from <prev-sha>..HEAD.")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    head_sha = run_git(["rev-parse", "HEAD"], cwd=args.repo).strip()

    if args.incr:
        prev_sha = run_git(["rev-parse", "--verify", args.incr], cwd=args.repo).strip()
        incr_patch = run_git(["diff", "-M", f"{prev_sha}..HEAD"], cwd=args.repo)
        if not incr_patch.strip():
            print(json.dumps({"error": "Empty incremental diff", "prev": prev_sha, "head": head_sha}), file=sys.stderr)
            return 1
        incr_path = out_dir / "review-incr.patch"
        incr_path.write_text(incr_patch, encoding="utf-8")
        stat_text = run_git(["diff", "-M", "--stat", f"{prev_sha}..HEAD"], cwd=args.repo)
        stat_path = out_dir / "review-incr-stat.txt"
        stat_path.write_text(stat_text, encoding="utf-8")
        policy_files = detect_policy_files([f"{prev_sha}..HEAD"], args.repo)
        print(
            json.dumps(
                {
                    "mode": "incremental",
                    "prev": prev_sha,
                    "head": head_sha,
                    "policy_files_modified": policy_files,
                    "artifacts": {
                        "incr_patch": str(incr_path),
                        "incr_stat": str(stat_path),
                    },
                },
                indent=2,
            )
        )
        return 0

    exclude_specs = [f":(exclude){p}" for p in TEST_PATTERNS]

    if args.wip:
        mode = "wip"
        base_sha = head_sha
        diff_range = ["HEAD"]
        commits_text = "WIP (uncommitted changes against HEAD)\n"
    else:
        mode = "committed"
        base_sha = resolve_base(args.base, args.repo)
        diff_range = [f"{base_sha}...HEAD"]
        commits_text = run_git(["log", f"{base_sha}..HEAD", "--oneline"], cwd=args.repo)

    stat_text = run_git(["diff", "-M", "--stat", *diff_range], cwd=args.repo)
    main_patch = run_git(["diff", "-M", *diff_range, "--", *exclude_specs], cwd=args.repo)
    tests_patch = run_git(["diff", "-M", *diff_range, "--", *TEST_PATTERNS], cwd=args.repo)

    if not main_patch.strip() and not tests_patch.strip():
        print(json.dumps({"error": "Empty diff", "mode": mode, "base": base_sha, "head": head_sha}), file=sys.stderr)
        return 1

    commits_path = out_dir / "review-commits.txt"
    stat_path = out_dir / "review-stat.txt"
    main_path = out_dir / "review-main.patch"
    tests_path = out_dir / "review-tests.patch"

    commits_path.write_text(commits_text, encoding="utf-8")
    stat_path.write_text(stat_text, encoding="utf-8")
    main_path.write_text(main_patch, encoding="utf-8")
    tests_path.write_text(tests_patch, encoding="utf-8")

    prod_files, prod_lines = count_numstat(diff_range, exclude_specs, args.repo)
    test_files, test_lines = count_numstat(diff_range, TEST_PATTERNS, args.repo)
    policy_files = detect_policy_files(diff_range, args.repo)
    base_standards = stage_base_standards(base_sha, out_dir, args.repo)
    recommended_mode = "B" if prod_files > 5 else "A"

    print(
        json.dumps(
            {
                "mode": mode,
                "base": base_sha,
                "head": head_sha,
                "prod_files": prod_files,
                "prod_changed_lines": prod_lines,
                "test_files": test_files,
                "test_changed_lines": test_lines,
                "policy_files_modified": policy_files,
                "recommended_review_mode": recommended_mode,
                "artifacts": {
                    "commits": str(commits_path),
                    "stat": str(stat_path),
                    "main_patch": str(main_path),
                    "tests_patch": str(tests_path),
                    "base_standards": base_standards,
                },
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        raise SystemExit(1)
