"""End-to-end test using real tmux and a fixture in place of a signed-in agent."""

import fcntl
import json
import os
import pty
import select
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest
import uuid
from pathlib import Path

ARCADE = Path(__file__).resolve().with_name("arcade.py")


def fake_agent():
    config = json.loads(Path(".agents/hooks.json").read_text())["waitcade"]

    def hook(event):
        payload = {
            "hookEventName": event,
            "conversationId": "fixture",
            "rootConversationId": "fixture",
        }
        response = subprocess.check_output(
            shlex.split(config[event][0]["command"]), input=json.dumps(payload), text=True
        )
        assert json.loads(response) == {}

    hook("PreInvocation")
    hook("PreInvocation")
    print("Agent-working", flush=True)
    while not Path.home().joinpath("finish").exists():
        time.sleep(0.05)
    hook("Stop")
    print("Agent-ready", flush=True)
    if select.select([sys.stdin], [], [], 1)[0]:
        print("Leaked-input", flush=True)
    else:
        print("Input-clean", flush=True)
    time.sleep(4)


@unittest.skipUnless(shutil.which("tmux"), "tmux unavailable")
class TmuxInvitation(unittest.TestCase):
    def exercise(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(
                os.environ,
                HOME=tmp,
                XDG_STATE_HOME=tmp,
                XDG_DATA_HOME=tmp,
                ECLIPSE_HOME=tmp,
                TERM="xterm-256color",
                WAITCADE_LANG="en",
                WAITCADE_DELAY="0.9" if mode == "fast" else "0.25",
            )
            if mode == "eclipse":
                env.pop("WAITCADE_DELAY")
            for key in ("TMUX", "TMUX_PANE", "WAITCADE_EVENT", "WAITCADE_DEMO_SECONDS"):
                env.pop(key, None)
            tmux = ["tmux", "-L", "waitcade-" + uuid.uuid4().hex]
            master, slave = pty.openpty()
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 100, 0, 0))
            cmd = shlex.join([sys.executable, str(Path(__file__).resolve()), "fixture"])
            binary = Path(tmp) / "mock agy"
            binary.write_text('#!/bin/sh\n[ "$1" = --no-server ] || exit 1\nexec ' + cmd + "\n")
            binary.chmod(0o700)
            env["WAITCADE_AGY"] = str(binary)
            client = subprocess.Popen(
                [*tmux, "-f", "/dev/null", "new-session", sys.executable, str(ARCADE), "agy"],
                cwd=tmp,
                env=env,
                stdin=slave,
                stdout=slave,
                stderr=slave,
            )
            os.close(slave)
            seen = bytearray()

            def until(word, timeout=5):
                start = time.monotonic()
                while word not in seen:
                    if time.monotonic() - start > timeout or client.poll() is not None:
                        self.fail(f"Missing {word!r} in {len(seen)} bytes. Tail {seen[-300:]!r}")
                    if select.select([master], [], [], 0.1)[0]:
                        seen.extend(os.read(master, 65536))

            try:
                until(b"Agent-working")
                if mode != "fast":
                    until(b"F9 Games", timeout=9)
                    self.assertNotIn(b"MOONFIN", seen)
                    if mode == "eclipse":
                        os.write(master, b"\033[19~")
                        until(b"Guard")
                    elif mode != "idle":
                        os.write(master, b"\033[20~")
                        until(b"MOONFIN")
                        if mode == "esc":
                            os.write(master, b"\033")
                            time.sleep(0.2)
                        else:
                            os.write(master, b"\033[A")
                            time.sleep(0.1)
                            os.write(master, b"\r")
                            until(b"Guide")
                Path(tmp, "finish").touch()
                if mode in ("moonfin", "eclipse"):
                    until(b"response ready")
                    if mode == "eclipse":
                        os.write(master, b" ")
                        time.sleep(0.2)
                        os.write(master, b"q")
                    else:
                        os.write(master, b"\r")
                until(b"Input-clean")
                self.assertIn(b"Agent-ready", seen)
                if mode in ("fast", "idle"):
                    self.assertNotIn(b"MOONFIN", seen)
                if mode == "fast":
                    self.assertNotIn(b"F9 Games", seen)
            finally:
                subprocess.run(
                    [*tmux, "kill-server"], env=env, stderr=subprocess.DEVNULL, check=False
                )
                os.close(master)
                client.wait(timeout=5)

    def test_popup(self):
        for mode in ("moonfin", "eclipse", "idle", "fast", "esc"):
            with self.subTest(mode=mode):
                self.exercise(mode)


if __name__ == "__main__":
    if sys.argv[1:] == ["fixture"]:
        fake_agent()
    else:
        unittest.main()
