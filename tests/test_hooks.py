#!/usr/bin/env python3
"""Offline regression tests for wdstack Antigravity ACP hooks, hooks.json, and doctor.py."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_DIR / "hooks"
HOOKS_JSON = REPO_DIR / "hooks.json"
DOCTOR_PY = REPO_DIR / "doctor.py"


def run_hook(
    script_name: str,
    payload: dict | str,
    *,
    env_overrides: dict[str, str] | None = None,
    cwd: Path | None = None,
) -> tuple[int, dict | str]:
    env = os.environ.copy()
    for key in ("WDSTACK_DISABLED_HOOKS", "WDSTACK_HOOKS_ENABLED"):
        env.pop(key, None)
    if env_overrides:
        env.update(env_overrides)

    stdin_text = payload if isinstance(payload, str) else json.dumps(payload)
    proc = subprocess.run(
        [sys.executable, str(HOOKS_DIR / script_name)],
        input=stdin_text,
        capture_output=True,
        text=True,
        env=env,
        cwd=str(cwd) if cwd else None,
        timeout=10,
        check=False,
    )
    stdout = proc.stdout.strip()
    try:
        parsed: dict | str = json.loads(stdout) if stdout else {}
    except json.JSONDecodeError:
        parsed = stdout
    return proc.returncode, parsed


class HooksJsonContractTests(unittest.TestCase):
    def test_hooks_json_is_valid_portable_and_references_existing_scripts(self) -> None:
        data = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)

        safety_matchers = [
            entry["matcher"]
            for entry in data["t3-safety-gate"]["PreToolUse"]
        ]
        combined_matcher = "|".join(safety_matchers)
        for tool in ("run_command", "read_file", "edit_file", "write_file"):
            self.assertIn(tool, combined_matcher)

        commands: list[str] = []
        for hook_spec in data.values():
            for event_name, entries in hook_spec.items():
                if event_name == "enabled":
                    continue
                for entry in entries:
                    if "hooks" in entry:
                        for handler in entry["hooks"]:
                            commands.append(handler["command"])
                    elif "command" in entry:
                        commands.append(entry["command"])

        self.assertGreater(len(commands), 0)
        for cmd in commands:
            self.assertNotRegex(
                cmd,
                r"/home/[^/\s]+/",
                f"hooks.json command should use $HOME instead of hardcoded path: {cmd}",
            )
            m = re.search(r"\$HOME/\.gemini/config/hooks/([A-Za-z0-9._-]+\.py)", cmd)
            if m:
                self.assertTrue(
                    (HOOKS_DIR / m.group(1)).is_file(),
                    f"Referenced hook script missing: {m.group(1)}",
                )


class PreToolSafetyTests(unittest.TestCase):
    def test_allows_safe_command(self) -> None:
        rc, out = run_hook(
            "pre-tool-safety.py",
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_denies_git_no_verify_including_rtk_prefix(self) -> None:
        for cmd in (
            "git commit --no-verify -m test",
            "rtk git commit -n -m test",
            "git push --no-verify origin main",
        ):
            with self.subTest(cmd=cmd):
                rc, out = run_hook(
                    "pre-tool-safety.py",
                    {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
                )
                self.assertEqual(rc, 0)
                self.assertEqual(out.get("decision"), "deny")

    def test_denies_t3_worktree_remove_but_allows_tmp_worktree(self) -> None:
        rc, out = run_hook(
            "pre-tool-safety.py",
            {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "git worktree remove $HOME/.t3/worktrees/foo"},
                }
            },
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "deny")

        rc, out = run_hook(
            "pre-tool-safety.py",
            {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "WT=$(mktemp -d) && git worktree remove $WT"},
                }
            },
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_denies_gh_view_redirect_without_json(self) -> None:
        rc, out = run_hook(
            "pre-tool-safety.py",
            {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "gh issue view 42 > issue.md"},
                }
            },
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "deny")

        rc, out = run_hook(
            "pre-tool-safety.py",
            {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "gh issue view 42 --json body --jq .body > issue.md"},
                }
            },
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_force_ask_on_force_push_and_reset_hard(self) -> None:
        for cmd in ("git push --force origin feat", "git reset --hard HEAD~1"):
            with self.subTest(cmd=cmd):
                rc, out = run_hook(
                    "pre-tool-safety.py",
                    {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
                )
                self.assertEqual(rc, 0)
                self.assertEqual(out.get("decision"), "force_ask")

    def test_read_file_credential_guards(self) -> None:
        home = os.path.expanduser("~")
        rc, out = run_hook(
            "pre-tool-safety.py",
            {
                "toolCall": {
                    "name": "read_file",
                    "args": {"Path": os.path.join(home, ".gemini", "oauth_creds.json")},
                }
            },
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "deny")

        rc, out = run_hook(
            "pre-tool-safety.py",
            {
                "toolCall": {
                    "name": "read_file",
                    "args": {"Path": os.path.join(home, ".ssh", "id_ed25519")},
                }
            },
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "force_ask")

        rc, out = run_hook(
            "pre-tool-safety.py",
            {
                "toolCall": {
                    "name": "read_file",
                    "args": {"Path": os.path.join(home, ".ssh", "id_ed25519.pub")},
                }
            },
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_config_protection_allows_new_file_and_asks_on_existing_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # First-time creation of linter config is allowed
            new_cfg = tmp_path / "ruff.toml"
            rc, out = run_hook(
                "pre-tool-safety.py",
                {
                    "cwd": tmp,
                    "toolCall": {"name": "write_file", "args": {"Path": str(new_cfg)}},
                },
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out, {"decision": "allow"})

            # Modifying an existing linter/formatter/ignore config triggers force_ask
            for name in (".eslintrc.json", "biome.json", "ruff.toml", ".prettierignore", "rustfmt.toml"):
                cfg = tmp_path / name
                cfg.write_text("{}\n", encoding="utf-8")
                with self.subTest(config=name):
                    rc, out = run_hook(
                        "pre-tool-safety.py",
                        {
                            "cwd": tmp,
                            "toolCall": {"name": "edit_file", "args": {"Path": str(cfg)}},
                        },
                    )
                    self.assertEqual(rc, 0)
                    self.assertEqual(out.get("decision"), "force_ask")
                    self.assertIn(name, out.get("reason", ""))

            # Relative path resolution against payload cwd
            rc, out = run_hook(
                "pre-tool-safety.py",
                {
                    "cwd": tmp,
                    "toolCall": {"name": "edit_file", "args": {"Path": "biome.json"}},
                },
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out.get("decision"), "force_ask")

            # Dangling symlink at protected config path is treated as existing (lstat fail-closed)
            dangling = tmp_path / ".eslintignore"
            dangling.symlink_to(tmp_path / "nonexistent-target")
            rc, out = run_hook(
                "pre-tool-safety.py",
                {
                    "cwd": tmp,
                    "toolCall": {"name": "write_file", "args": {"Path": str(dangling)}},
                },
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out.get("decision"), "force_ask")

            # Alias symlink pointing to an existing protected config must also trigger force_ask
            alias = tmp_path / "alias.json"
            alias.symlink_to(tmp_path / ".eslintrc.json")
            rc, out = run_hook(
                "pre-tool-safety.py",
                {
                    "cwd": tmp,
                    "toolCall": {"name": "edit_file", "args": {"Path": str(alias)}},
                },
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out.get("decision"), "force_ask")

            # Trailing slash on absolute path to protected config must still match
            rc, out = run_hook(
                "pre-tool-safety.py",
                {
                    "cwd": tmp,
                    "toolCall": {"name": "edit_file", "args": {"Path": str(tmp_path / "ruff.toml") + "/"}},
                },
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out.get("decision"), "force_ask")

            # Non-linter project manifests stay allowed to avoid friction
            for allowed_name in ("package.json", "pyproject.toml", "tsconfig.json", "main.py"):
                f = tmp_path / allowed_name
                f.write_text("{}\n", encoding="utf-8")
                with self.subTest(allowed=allowed_name):
                    rc, out = run_hook(
                        "pre-tool-safety.py",
                        {
                            "cwd": tmp,
                            "toolCall": {"name": "edit_file", "args": {"Path": str(f)}},
                        },
                    )
                    self.assertEqual(rc, 0)
                    self.assertEqual(out, {"decision": "allow"})

    def test_config_protection_can_be_disabled_independently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "ruff.toml"
            cfg.write_text("line-length = 100\n", encoding="utf-8")

            # Disabling config-protection allows editing ruff.toml...
            rc, out = run_hook(
                "pre-tool-safety.py",
                {"cwd": tmp, "toolCall": {"name": "edit_file", "args": {"Path": str(cfg)}}},
                env_overrides={"WDSTACK_DISABLED_HOOKS": "config-protection"},
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out, {"decision": "allow"})

            # ...while command safety rules remain active
            rc, out = run_hook(
                "pre-tool-safety.py",
                {"toolCall": {"name": "run_command", "args": {"CommandLine": "git commit --no-verify"}}},
                env_overrides={"WDSTACK_DISABLED_HOOKS": "config-protection"},
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out.get("decision"), "deny")

    def test_disabled_hooks_env_bypasses_entire_hook(self) -> None:
        rc, out = run_hook(
            "pre-tool-safety.py",
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "git commit --no-verify"}}},
            env_overrides={"WDSTACK_DISABLED_HOOKS": "pre-tool-safety"},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_invalid_json_stdin_fails_safe_with_force_ask(self) -> None:
        for bad_input in (
            "{not json",
            "[]",
            "",
            json.dumps({"toolCall": "not-a-dict"}),
            json.dumps({"toolCall": {"name": "run_command", "args": ["not-a-dict"]}}),
        ):
            with self.subTest(bad_input=bad_input):
                rc, out = run_hook("pre-tool-safety.py", bad_input)
                self.assertEqual(rc, 0)
                self.assertEqual(out.get("decision"), "force_ask")

    def test_hooks_work_under_pythonsafepath(self) -> None:
        rc, out = run_hook(
            "pre-tool-safety.py",
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}},
            env_overrides={"PYTHONSAFEPATH": "1"},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})


class PostEditLintTests(unittest.TestCase):
    def test_post_tool_use_records_syntax_error_and_pre_invocation_injects_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            art_dir = tmp_path / "artifacts"
            bad_json = tmp_path / "broken.json"
            bad_json.write_text("{bad json", encoding="utf-8")

            rc, out = run_hook(
                "post-edit-lint.py",
                {
                    "hookEventName": "PostToolUse",
                    "artifactDirectoryPath": str(art_dir),
                    "cwd": tmp,
                    "toolCall": {"name": "write_file", "args": {"Path": str(bad_json)}},
                },
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out, {})

            state_file = art_dir / "scratch" / ".post_edit_lint.json"
            self.assertTrue(state_file.is_file())

            rc, out = run_hook(
                "post-edit-lint.py",
                {
                    "hookEventName": "PreInvocation",
                    "artifactDirectoryPath": str(art_dir),
                },
            )
            self.assertEqual(rc, 0)
            steps = out.get("injectSteps", [])
            self.assertEqual(len(steps), 1)
            msg = steps[0]["systemMessage"]["systemMessage"]
            self.assertIn("broken.json", msg)
            self.assertIn("JSONDecodeError", msg)
            self.assertFalse(state_file.exists())

    def test_post_edit_lint_respects_disabled_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            art_dir = tmp_path / "artifacts"
            bad_json = tmp_path / "broken.json"
            bad_json.write_text("{bad json", encoding="utf-8")

            rc, out = run_hook(
                "post-edit-lint.py",
                {
                    "hookEventName": "PostToolUse",
                    "artifactDirectoryPath": str(art_dir),
                    "cwd": tmp,
                    "toolCall": {"name": "write_file", "args": {"Path": str(bad_json)}},
                },
                env_overrides={"WDSTACK_DISABLED_HOOKS": "post-edit-lint"},
            )
            self.assertEqual(rc, 0)
            self.assertEqual(out, {})
            self.assertFalse((art_dir / "scratch" / ".post_edit_lint.json").exists())


class OtherHooksTests(unittest.TestCase):
    def test_ask_question_guard_blocks_by_default_and_respects_disable(self) -> None:
        rc, out = run_hook("pre-tool-ask-question.py", {"lastUserInput": "fix this bug"})
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "deny")

        rc, out = run_hook(
            "pre-tool-ask-question.py",
            {"lastUserInput": "fix this bug"},
            env_overrides={"WDSTACK_DISABLED_HOOKS": "pre-tool-ask-question"},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_update_steps_guard_respects_disable(self) -> None:
        rc, out = run_hook("pre-tool-update-steps.py", {"lastUserInput": "refactor foo"})
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "deny")

        rc, out = run_hook(
            "pre-tool-update-steps.py",
            {"lastUserInput": "refactor foo"},
            env_overrides={"WDSTACK_DISABLED_HOOKS": "t3-update-steps-guard"},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_delegate_target_guard_blocks_missing_target_and_respects_disable(self) -> None:
        payload = {
            "toolCall": {
                "name": "call_mcp_tool",
                "args": {
                    "ServerName": "t3-code",
                    "ToolName": "delegate_task",
                    "Arguments": {"task": "do x", "target": None},
                },
            }
        }
        rc, out = run_hook("pre-tool-delegate-target.py", payload)
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "deny")

        rc, out = run_hook(
            "pre-tool-delegate-target.py",
            payload,
            env_overrides={"WDSTACK_HOOKS_ENABLED": "0"},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "allow"})

    def test_stop_bg_guard_continues_when_busy_and_respects_disable(self) -> None:
        payload = {
            "terminationReason": "NO_TOOL_CALL",
            "fullyIdle": False,
            "continuationActive": False,
            "transcriptPath": "",
        }
        rc, out = run_hook("stop-bg-guard.py", payload)
        self.assertEqual(rc, 0)
        self.assertEqual(out.get("decision"), "continue")

        rc, out = run_hook(
            "stop-bg-guard.py",
            payload,
            env_overrides={"WDSTACK_DISABLED_HOOKS": "stop-bg-guard"},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(out, {"decision": "stop"})

    def test_stop_bg_guard_allows_stop_when_earlier_schedule_still_active(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td) / "transcript.jsonl"
            # Earlier turn scheduled task-203 watching task-192; a sibling delegate woke the
            # thread and we ran read_file before ending turn (task-203 is still active).
            lines = [
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [
                            {
                                "name": "schedule",
                                "args": {"TimerCondition": '"conv/task-192"', "DurationSeconds": "600"},
                            }
                        ],
                    }
                ),
                json.dumps(
                    {
                        "type": "GENERIC",
                        "status": "RUNNING",
                        "content": "Tool is running as a background task with task id: conv/task-203\nTask Description: Timer: 10m",
                    }
                ),
                json.dumps({"type": "USER_INPUT", "content": "Delegated task completed"}),
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "read_file", "args": {"Path": "/tmp/a.py"}}],
                    }
                ),
                json.dumps({"type": "PLANNER_RESPONSE", "tool_calls": []}),
            ]
            tp.write_text("\n".join(lines) + "\n", encoding="utf-8")
            payload = {
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": False,
                "continuationActive": False,
                "transcriptPath": str(tp),
            }
            rc, out = run_hook("stop-bg-guard.py", payload)
            self.assertEqual(rc, 0)
            self.assertEqual(out, {"decision": "stop"})

            # Once task-203 is cancelled, stopping while fullyIdle=False must be blocked again.
            lines.append(
                json.dumps(
                    {
                        "type": "GENERIC",
                        "status": "DONE",
                        "content": 'Task "conv/task-203" cancelled.',
                    }
                )
            )
            tp.write_text("\n".join(lines) + "\n", encoding="utf-8")
            rc, out = run_hook("stop-bg-guard.py", payload)
            self.assertEqual(rc, 0)
            self.assertEqual(out.get("decision"), "continue")


class DoctorTests(unittest.TestCase):
    def _build_fake_home(self, fake_home: Path) -> None:
        gemini_cfg = fake_home / ".gemini" / "config"
        gemini_cfg.mkdir(parents=True)
        for item in ("skills", "rules", "hooks", "hooks.json"):
            (gemini_cfg / item).symlink_to(REPO_DIR / item)
        (gemini_cfg / "friction-log.md").write_text("# Friction Log\n", encoding="utf-8")

        agents_dir = fake_home / ".agents"
        agents_dir.mkdir(parents=True)
        (agents_dir / "skills").symlink_to(gemini_cfg / "skills")

        t3_cfg = fake_home / ".t3" / "userdata" / "providers" / "antigravity" / "abc123" / "config"
        t3_cfg.mkdir(parents=True)
        (t3_cfg / "hooks.json").symlink_to(gemini_cfg / "hooks.json")
        (t3_cfg / "rules").symlink_to(gemini_cfg / "rules")
        (t3_cfg / "skills.json").write_text(
            json.dumps({"entries": [{"path": str(gemini_cfg / "skills")}]}),
            encoding="utf-8",
        )

    def test_doctor_passes_on_healthy_home_and_t3_bridge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            self._build_fake_home(fake_home)
            proc = subprocess.run(
                [sys.executable, str(DOCTOR_PY), "--home", str(fake_home), "--json"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
            report = json.loads(proc.stdout)
            self.assertEqual(report["summary"]["errors"], 0)

    def test_doctor_flags_broken_symlink_and_symlinked_friction_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            self._build_fake_home(fake_home)

            gemini_cfg = fake_home / ".gemini" / "config"
            # Break hooks.json symlink
            (gemini_cfg / "hooks.json").unlink()
            (gemini_cfg / "hooks.json").symlink_to(fake_home / "does-not-exist.json")
            # Violate local-only friction-log rule by symlinking it
            (gemini_cfg / "friction-log.md").unlink()
            (gemini_cfg / "friction-log.md").symlink_to(REPO_DIR / "friction-log.md")

            proc = subprocess.run(
                [sys.executable, str(DOCTOR_PY), "--home", str(fake_home), "--json"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            report = json.loads(proc.stdout)
            codes = {item["code"] for item in report["issues"]}
            self.assertIn("BROKEN_LINK", codes)
            self.assertIn("FRICTION_LOG_SYMLINKED", codes)

    def test_doctor_warns_not_errors_when_secondary_t3_provider_unbridged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            self._build_fake_home(fake_home)
            gemini_cfg = fake_home / ".gemini" / "config"

            # Secondary provider with legacy skills symlink only
            secondary = fake_home / ".t3" / "userdata" / "providers" / "antigravity" / "old999" / "config"
            secondary.mkdir(parents=True)
            (secondary / "skills").symlink_to(gemini_cfg / "skills")

            proc = subprocess.run(
                [sys.executable, str(DOCTOR_PY), "--home", str(fake_home), "--json"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
            report = json.loads(proc.stdout)
            self.assertEqual(report["summary"]["errors"], 0)
            codes = {item["code"] for item in report["issues"]}
            self.assertIn("T3_PARTIAL_BRIDGE", codes)


if __name__ == "__main__":
    unittest.main()
