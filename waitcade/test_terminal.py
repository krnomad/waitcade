"""Two complete agent turns in one real terminal, with no tmux process."""

import fcntl
import json
import os
import pty
import select
import shlex
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest
from pathlib import Path

from invitation import Invitation
from waitcade_gate import snapshot

ARCADE = Path(__file__).resolve().with_name("arcade.py")


def agent(cli):
    codex = cli == "codex"
    claude = cli == "claude"
    if claude:
        if sys.argv[3:] == ["--version"]:
            print("2.1.104 (Claude Code)")
            return
        if sys.argv[3] != "--settings" or sys.argv[5:] != ["--permission-mode", "plan"]:
            sys.exit(23)
        config = json.loads(sys.argv[4])["hooks"]
        if "Interrupt" in config or Path(".claude").exists():
            sys.exit(24)
    elif codex:
        config = json.loads(Path(".codex/hooks.json").read_text())["hooks"]
        if sys.argv[3:] != ["--no-daemon", "--sandbox", "read-only"]:
            sys.exit(21)
    else:
        config = json.loads(Path(".agents/hooks.json").read_text())["waitcade"]

    def hook(name):
        handler = config[name][0]
        if codex or claude:
            handler = handler["hooks"][0]
            data = {"session_id": "main", "hook_event_name": name}
            if codex:
                data["turn_id"] = str(i)
        else:
            data = {"conversationId": "main", "hookEventName": name}
        answer = subprocess.check_output(
            shlex.split(handler["command"]), input=json.dumps(data), text=True
        )
        if json.loads(answer) != {}:
            sys.exit(22)

    for i in range(2):
        hook("UserPromptSubmit" if codex or claude else "PreInvocation")
        print(f"working-{i}", flush=True)
        while not (Path.home() / f"stop{i}").exists():
            time.sleep(0.03)
        print(f"buffered-answer-{i}", flush=True)
        hook("PermissionRequest" if codex and i else "StopFailure" if claude and i else "Stop")
        if input() != "continue":
            sys.exit(20)
    print("clean-input", flush=True)
    sys.exit(7)


class Terminal(unittest.TestCase):
    def test_claude_session_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.exercise(Path(tmp), "eclipse", "claude")

    def test_two_turns(self):
        for name in ("moonfin", "eclipse"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                self.exercise(Path(tmp), name)

    def test_codex_submit_stop_resume_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.exercise(Path(tmp), "eclipse", "codex")

    def exercise(self, home, name, agent_name="agy"):
        env = dict(
            os.environ,
            HOME=str(home),
            XDG_STATE_HOME=str(home),
            XDG_DATA_HOME=str(home),
            ECLIPSE_HOME=str(home),
            WAITCADE_LANG="en",
            WAITCADE_DELAY=".25",
            TERM="xterm-256color",
        )
        for key in (
            "TMUX",
            "TMUX_PANE",
            "WAITCADE_BRIDGE",
            "WAITCADE_EVENT",
            "WAITCADE_DEMO_SECONDS",
        ):
            env.pop(key, None)
        binary = home / f"{agent_name} fixture"
        binary.write_text(
            "#!/bin/sh\nexec "
            + shlex.join([sys.executable, str(Path(__file__).resolve()), "fixture", agent_name])
            + ' "$@"\n'
        )
        binary.chmod(0o700)
        env["WAITCADE_" + agent_name.upper()] = str(binary)
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
        original = termios.tcgetattr(slave)
        cli = subprocess.Popen(
            [sys.executable, ARCADE, agent_name],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=home,
            env=env,
        )
        received = bytearray()

        def until(word):
            start = time.monotonic()
            while word not in received:
                if time.monotonic() - start > 6 or cli.poll() is not None:
                    self.fail(f"{word!r} missing: {received[-450:]!r}")
                if select.select([master], [], [], 0.1)[0]:
                    received.extend(os.read(master, 65536))
            received.clear()

        previous = None
        try:
            for i in range(2):
                until(f"working-{i}".encode())
                until(b"Resume" if i else b"F9 Games")
                if i and agent_name == "codex":
                    os.write(master, b"\033[19~")
                elif i:
                    banner = Invitation(home / "waitcade", 80, 24)
                    col = banner.buttons["recent"].start + 2
                    os.write(master, f"\x1b[<0;{col};24M\x1b[<0;{col};24m".encode())
                else:
                    os.write(master, b"\033[20~")
                    until(b"MOONFIN")
                if not i and name == "moonfin":
                    os.write(master, b"\033[A")
                    time.sleep(0.08)
                if not i:
                    os.write(master, b"\r")
                until(b"Guide" if name == "moonfin" else b"Guard")
                if not i:
                    os.write(master, b" " if name == "moonfin" else b"x")
                    time.sleep(0.1)
                fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
                (home / f"stop{i}").touch()
                endings = {"codex": b"Approval requested", "claude": b"Session changed"}
                until(endings.get(agent_name, b"response ready") if i else b"response ready")
                state = snapshot(home / "waitcade" / "library" / "slots" / (name + ".json"))[
                    "state"
                ]
                if i:
                    self.assertEqual(previous, state)
                else:
                    previous = state
                    self.assertGreater(
                        state["trip"]["casts"] if name == "moonfin" else state["battle"]["cool"], 0
                    )
                os.write(master, b"\r")
                until(f"buffered-answer-{i}".encode())
                os.write(master, b"continue\r")
            until(b"clean-input")
            self.assertEqual(cli.wait(timeout=3), 7)
            self.assertFalse(list((home / "waitcade").glob("terminal-*.json")))
            self.assertEqual(
                termios.tcgetattr(slave)[3] & (termios.ICANON | termios.ECHO | termios.ISIG),
                original[3] & (termios.ICANON | termios.ECHO | termios.ISIG),
            )
        finally:
            if cli.poll() is None:
                cli.terminate()
                cli.wait(timeout=4)
            os.close(master)
            os.close(slave)


if __name__ == "__main__":
    if sys.argv[1:2] == ["fixture"]:
        agent(sys.argv[2])
    else:
        unittest.main()
