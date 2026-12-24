"""User hooks and shell integration operate only in isolated homes."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import integration

SCRIPT = Path(__file__).resolve().with_name("arcade.py")


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="wc user's home ")
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        self.env = dict(
            os.environ,
            HOME=str(home),
            PATH=str(home) + ":" + os.environ["PATH"],
            XDG_STATE_HOME=str(home),
            SHELL="/bin/bash",
        )
        for key in ("CODEX_HOME", "ZDOTDIR", "WAITCADE_BRIDGE", "WAITCADE_OFF"):
            self.env.pop(key, None)
        for name in integration.AGENTS:
            binary = home / name
            binary.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            binary.chmod(0o700)
        self.rc = home / ".bashrc"
        self.co = home / ".codex/hooks.json"
        self.ag = home / ".gemini/config/hooks.json"
        self.state = home / ".config/waitcade/enabled.json"

    def cli(self, *args, fail=False):
        run = subprocess.run(
            [sys.executable, SCRIPT, *args],
            check=False,
            cwd=self.home,
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(run.returncode != 0, fail, run.stderr + run.stdout)
        return run.stderr if fail else run.stdout

    def test_reversible(self):
        self.co.parent.mkdir()
        other = {"hooks": [{"type": "command", "command": "echo custom"}]}
        self.co.write_text(
            json.dumps({"hooks": {"Stop": [other], "SessionStart": []}, "other": 42})
        )
        self.co.chmod(0o640)
        self.ag.parent.mkdir(parents=True)
        self.ag.write_text('{"other":{}}')
        self.rc.write_bytes(b"export KEEP=1")
        save = self.home / "waitcade/library/slots/moonfin.json"
        save.parent.mkdir(parents=True)
        save.write_bytes(b"keep")
        self.cli("enable", "--dry-run")
        self.assertFalse(self.state.exists())
        self.assertEqual(self.rc.read_bytes(), b"export KEEP=1")
        self.cli("enable")
        stamps = [p.stat().st_mtime_ns for p in (self.co, self.ag, self.rc, self.state)]
        self.cli("enable")
        self.assertEqual(
            stamps, [p.stat().st_mtime_ns for p in (self.co, self.ag, self.rc, self.state)]
        )
        self.assertEqual(self.co.stat().st_mode & 0o777, 0o640)
        self.assertEqual(self.rc.read_text().count(integration.BEGIN), 1)
        self.assertFalse((self.home / ".claude/settings.json").exists())
        self.assertIn("configured", self.cli("status"))
        obj = json.loads(self.co.read_text())
        self.assertEqual(obj["hooks"]["Stop"][0], other)
        cmd = obj["hooks"]["Stop"][1]["hooks"][0]["command"]
        out = subprocess.check_output(cmd, shell=True, env=self.env, input=b"{}")
        self.assertEqual(json.loads(out), {})
        self.assertFalse((self.home / "waitcade/events.lock").exists())
        obj["hooks"]["UserPromptSubmit"].append(other)
        self.co.write_text(json.dumps(obj))
        self.cli("disable", "--dry-run")
        self.assertTrue(self.state.exists())
        self.cli("disable")
        self.cli("disable")
        self.assertEqual(
            json.loads(self.co.read_text()),
            {
                "hooks": {"Stop": [other], "UserPromptSubmit": [other], "SessionStart": []},
                "other": 42,
            },
        )
        self.assertEqual(json.loads(self.ag.read_text()), {"other": {}})
        self.assertEqual(self.rc.read_bytes(), b"export KEEP=1")
        self.assertFalse((self.home / ".bash_profile").exists())
        self.assertEqual(save.read_bytes(), b"keep")
        self.assertIn("disabled", self.cli("status"))

    def test_conflicts_do_not_apply_partial_changes(self):
        self.ag.parent.mkdir(parents=True)
        for content in ('{"waitcade":{}}', "broken", '{"a":1,"a":2}'):
            self.ag.write_text(content)
            self.cli("enable", fail=True)
            self.assertEqual(self.ag.read_text(), content)
            self.assertFalse(self.co.exists())
            self.assertFalse(self.rc.exists())
        self.ag.unlink()
        self.rc.symlink_to(self.home / "target")
        self.cli("enable", fail=True)
        self.assertFalse((self.home / "target").exists())

    def test_shell_selection_and_custom_homes(self):
        self.env["CODEX_HOME"] = str(self.home / "my codex")
        self.env["ZDOTDIR"] = str(self.home / "my zsh")
        self.cli("enable", "--shell", "zsh", "codex")
        self.assertFalse(self.ag.exists())
        self.assertFalse(self.rc.exists())
        self.assertFalse(self.co.exists())
        rc = self.home / "my zsh/.zshrc"
        self.assertTrue(rc.exists())
        self.assertTrue((self.home / "my codex/hooks.json").exists())
        if shutil.which("zsh"):
            self.assertEqual(
                subprocess.check_output(
                    ["zsh", "-ic", "whence -w codex"], env=self.env, text=True
                ).strip(),
                "codex: function",
            )
        rc.write_text(rc.read_text() + "# later\n")
        self.env.pop("CODEX_HOME")
        self.cli("status", fail=True)
        self.cli("disable")
        self.assertEqual(rc.read_text(), "# later\n")
        self.assertFalse((self.home / "my codex/hooks.json").exists())

    def test_shell_fallback_and_cleanup(self):
        self.rc.write_text("alias agy='echo my-alias'\nfunction claude { echo custom; }\n")
        self.cli("enable")

        def shell():
            return subprocess.check_output(
                ["bash", "-ic", "type -t agy; claude; type -t codex; codex exec 'a b'"],
                env=self.env,
                text=True,
                stderr=subprocess.DEVNULL,
            ).splitlines()

        self.assertEqual(shell(), ["alias", "custom", "function", "exec", "a b"])
        self.cli("disable")
        self.assertEqual(shell(), ["alias", "custom", "file", "exec", "a b"])

    def test_bypass(self):
        with (
            patch("sys.stdin.isatty", return_value=True),
            patch("sys.stdout.isatty", return_value=True),
        ):
            for name, args in (
                ("codex", ["-m", "model", "exec", "hello"]),
                ("claude", ["-p", "hello"]),
                ("agy", ["--print=hello"]),
                ("codex", ["--version"]),
                ("claude", ["--settings", "a.json"]),
            ):
                self.assertFalse(integration.interactive(name, args))
            self.assertTrue(integration.interactive("codex", ["resume", "--last"]))
            self.assertTrue(integration.interactive("agy", ["--model", "value"]))

    def test_write_failure_rolls_back(self):
        first = self.home / "first"
        first.write_bytes(b"before")
        second = self.home / "second"
        changes = integration.Changes()
        for path in (first, second):
            changes.get(path)
            changes.result[path] = b"after"
        real = integration.write

        def fail(path, data):
            if path == second:
                raise OSError("simulated write failure")
            real(path, data)

        with patch("integration.write", fail), patch("builtins.print"), self.assertRaises(OSError):
            changes.apply(False)
        self.assertEqual(first.read_bytes(), b"before")
        self.assertFalse(second.exists())
