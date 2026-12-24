"""Drive every selection through the real invitation and game PTY."""

import fcntl
import json
import os
import pty
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest
from pathlib import Path

from catalog import GAMES
from waitcade_gate import snapshot

SCRIPT = Path(__file__).with_name("arcade.py").resolve()


class Library(unittest.TestCase):
    def test_click_save_and_return(self):
        for i, (_, filename) in enumerate(GAMES):
            with self.subTest(game=filename), tempfile.TemporaryDirectory() as temp:
                home = Path(temp)
                slot = home / "waitcade" / "library" / "slots" / (Path(filename).stem + ".json")
                state = None
                for turn in range(2):
                    button = f"\033[<0;{24 + i // 5 * 34};{16 + i % 5}M".encode()
                    self.play(home, b"\r" if turn else button)
                    value = snapshot(slot)
                    self.assertIsNotNone(value)
                    if turn:
                        self.assertEqual(state, value["state"])
                    else:
                        state = value["state"]

    def play(self, home, button):
        path = home / "event"

        def event(status):
            tmp = home / "tmp"
            tmp.write_text(json.dumps({"token": "trial", "status": status}))
            tmp.replace(path)

        event("working")
        env = dict(
            os.environ,
            HOME=str(home),
            XDG_STATE_HOME=str(home),
            XDG_DATA_HOME=str(home),
            ECLIPSE_HOME=str(home),
            WAITCADE_LANG="en",
        )
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 100, 0, 0))
        proc = subprocess.Popen(
            [sys.executable, SCRIPT, "offer", path, "trial"],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=env,
        )

        def until(word):
            seen = bytearray()
            end = time.monotonic() + 4
            while word not in seen:
                if select.select([master], [], [], 0.05)[0]:
                    seen.extend(os.read(master, 65536))
                elif proc.poll() is not None or time.monotonic() > end:
                    self.fail(f"Missing {word} in {seen[-400:]!r}")

        try:
            until(b"MOONFIN")
            os.write(master, button)
            until(b"\033[?7l")
            event("finished")
            until(b"Saved")
            os.write(master, b"\r")
            self.assertEqual(proc.wait(timeout=4), 0)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=3)
            os.close(master)
            os.close(slave)


if __name__ == "__main__":
    unittest.main()
