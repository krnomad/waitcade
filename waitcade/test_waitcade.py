import ast
import os
import runpy
import string
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import arcade

HERE = Path(__file__).resolve().parent


class Localization(unittest.TestCase):
    def test_catalogs(self):
        def fields(s):
            return sorted(f for _, f, _, _ in string.Formatter().parse(s) if f is not None)

        for game, _ in arcade.GAMES[:2]:
            root = HERE.parent / game
            catalog = runpy.run_path(str(root / "texts_en.py"))["MESSAGES"]
            for file in root.glob("*.py"):
                for n in ast.walk(ast.parse(file.read_text())):
                    if (
                        isinstance(n, ast.Call)
                        and isinstance(n.func, ast.Name)
                        and n.func.id == "tr"
                        and isinstance(n.args[0], ast.Constant)
                    ):
                        self.assertIn(n.args[0].value, catalog)
            for key, value in catalog.items():
                self.assertTrue(value)
                self.assertEqual(fields(key), fields(value), key)

    def test_resume(self):
        for directory, filename in arcade.GAMES[:2]:
            for lang in ("ko", "en"):
                with self.subTest(game=directory, lang=lang), tempfile.TemporaryDirectory() as home:
                    env = dict(
                        os.environ,
                        HOME=home,
                        XDG_DATA_HOME=home,
                        ECLIPSE_HOME=home,
                        WAITCADE_LANG=lang,
                    )
                    subprocess.check_call(
                        [sys.executable, HERE / "check_resume.py", Path(filename).stem, home],
                        cwd=HERE.parent / directory,
                        env=env,
                    )

    def test_cross_language(self):
        for game in ("tui-game", "tui-game-3-eclipse", "tui-game-8-moonshot"):
            with self.subTest(game=game), tempfile.TemporaryDirectory() as home:
                outputs = []
                for lang in ("ko", "en"):
                    env = dict(
                        os.environ,
                        HOME=home,
                        XDG_DATA_HOME=home,
                        ECLIPSE_HOME=home,
                        WAITCADE_LANG=lang,
                        XDG_STATE_HOME=home,
                    )
                    outputs.append(
                        subprocess.check_output(
                            [sys.executable, HERE / "check_game.py"],
                            cwd=HERE.parent / game,
                            env=env,
                        )
                    )
                self.assertEqual(*outputs)


class Hooks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, XDG_STATE_HOME=tmp.name, TMUX="", TMUX_PANE="")
        env.start()
        self.addCleanup(env.stop)
        self.folder = Path(tmp.name) / "waitcade"

    def files(self):
        return list(self.folder.glob("*.json"))

    def test_claude_interrupt_compatibility(self):
        self.assertNotIn("Interrupt", arcade.config("claude", (2, 1, 104))["hooks"])
        self.assertIn("Interrupt", arcade.config("claude", (2, 1, 335))["hooks"])
        event = {"session_id": "main", "hook_event_name": "UserPromptSubmit"}
        arcade.handle("claude", event)
        (path,) = self.files()
        token = arcade.current(path)["token"]
        # Old versions may cancel a turn without firing Stop.
        arcade.handle("claude", event)
        self.assertFalse(arcade.active(path, token))
        arcade.handle("claude", dict(event, hook_event_name="Interrupt"))
        self.assertEqual(arcade.current(path)["status"], "interrupted")

    def test_ownership(self):
        for agent in ("codex", "claude"):
            event = {
                "session_id": "first",
                "hook_event_name": "UserPromptSubmit",
                "prompt": "secret",
                "turn_id": "a" if agent == "codex" else "",
            }
            arcade.handle(agent, event)
            path = next(p for p in self.files() if arcade.current(p)["status"] == "working")
            state = arcade.current(path)
            self.assertNotIn("secret", path.read_text())
            arcade.handle(agent, dict(event, session_id="other", hook_event_name="Stop"))
            arcade.handle(agent, dict(event, agent_id="child", hook_event_name="Stop"))
            arcade.handle(agent, dict(event, turn_id="stale", hook_event_name="Stop"))
            self.assertEqual(state, arcade.current(path))
            arcade.handle(agent, dict(event, hook_event_name="PermissionRequest"))
            self.assertEqual("attention", arcade.current(path)["status"])

    def test_aggregation(self):
        event = {
            "conversationId": "main",
            "rootConversationId": "main",
            "hookEventName": "PreInvocation",
            "lastUserInput": "secret",
        }
        arcade.handle("agy", dict(event, conversationId="child"))
        self.assertFalse(self.files())
        arcade.handle("agy", event)
        (path,) = self.files()
        self.assertNotIn("secret", path.read_text())
        first = arcade.current(path)["token"]
        arcade.handle("agy", event)
        self.assertTrue(arcade.active(path, first))
        arcade.handle("agy", dict(event, hookEventName="Stop"))
        self.assertFalse(arcade.active(path, first))
        arcade.handle("agy", event)
        self.assertNotEqual(first, arcade.current(path)["token"])


class Workspace(unittest.TestCase):
    def test_codex_prepare(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, XDG_STATE_HOME=tmp, WAITCADE_CODEX=sys.executable),
            patch("arcade.launch") as launch,
            patch("builtins.print"),
        ):
            root = Path(tmp) / "waitcade/codex-playground"
            hooks = root / ".codex/hooks.json"
            arcade.playground(agent="codex", prepare=True)
            self.assertEqual(arcade.current(hooks), arcade.config("codex"))
            before = hooks.stat().st_mtime_ns
            arcade.playground(agent="codex", prepare=True)
            self.assertEqual(hooks.stat().st_mtime_ns, before)
            hooks.write_text('{"hooks":{"Stop":[]}}')
            with self.assertRaises(SystemExit):
                arcade.playground(agent="codex", prepare=True)
            self.assertEqual(hooks.read_text(), '{"hooks":{"Stop":[]}}')
            hooks.unlink()
            target = root / "outside"
            hooks.symlink_to(target)
            with self.assertRaises(SystemExit):
                arcade.playground(agent="codex", prepare=True)
            self.assertFalse(target.exists())
            launch.assert_not_called()

    def test_local_hook_scope(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, TMUX=""),
            patch("arcade.shutil.which", return_value="/path/to/agy"),
            patch("arcade.launch") as launch,
            patch("arcade.os.chdir"),
        ):
            root = Path(tmp)
            hooks = root / ".agents/hooks.json"
            arcade.playground(root)
            self.assertEqual(arcade.current(hooks), arcade.config("agy"))
            launch.assert_called_once_with(
                ["/path/to/agy", "--no-server", "--settings", '{"altScreenMode":"always"}']
            )
            launch.reset_mock()
            hooks.write_text('{"another-plugin": {}}')
            with self.assertRaises(SystemExit):
                arcade.playground(root)
            self.assertEqual(hooks.read_text(), '{"another-plugin": {}}')
            launch.assert_not_called()
