"""The invitation must leave AGY input ownership unchanged until an explicit action."""

import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from invitation import Invitation, Router, library
from terminal import agent_size


class PassiveBar(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(os.environ, WAITCADE_LANG="ko"):
            self.bar = Invitation(Path(tmp.name), 80, 24)
        self.router = Router()

    def test_latest_playable_save_or_eclipse(self):
        self.assertEqual(self.bar.index, 1)
        saved = {"moonfin": {"time": 2}, "eclipse": {"time": 1}, "sunshift": {"time": 3}}
        with patch("invitation.snapshot", side_effect=lambda p: saved.get(p.stem)):
            self.assertEqual(library(Path("slots"), 80)[1], 2)
            self.assertEqual(library(Path("slots"), 79)[1], 0)

    def test_no_terminal_mode_switch(self):
        self.assertNotIn(b"\x1b[?", self.bar.show + self.bar.clear)
        self.assertIn("기다리는 동안 한 판?".encode(), self.bar.show)
        self.assertEqual(
            agent_size(struct.pack("HHHH", 30, 90, 0, 0)), struct.pack("HHHH", 29, 90, 0, 0)
        )

    def test_drag_scroll_focus_and_paste(self):
        data = (
            b"abc\r\033[A\033[I\033[O\033[<64;30;8M\033[<65;30;8M"
            b"\033[<0;5;8M\033[<32;36;24M\033[<0;36;24m"
            b"\033[200~\033[20~\033[<0;35;24M\033[201~\033[<2;30;24M"
        )
        data += "에이전트에 입력할 문장".encode()
        received = bytearray()
        for piece in data:
            kept, action = self.router.feed(bytes([piece]), 1, self.bar)
            self.assertIsNone(action)
            received.extend(kept)
        self.assertEqual(bytes(received), data)

    def test_click_split_and_release(self):
        for choice, span in self.bar.buttons.items():
            seq = f"\x1b[<0;{span.start};24".encode()
            self.assertEqual(self.router.feed(seq[:5], 0, self.bar), (b"", None))
            self.assertEqual(self.router.feed(seq[5:] + b"M", 0.01, self.bar), (b"", choice))
            self.assertEqual(self.router.feed(seq + b"m", 0.02, None), (b"", None))
            self.assertEqual(self.router.feed(seq + b"M", 0.03, None), (seq + b"M", None))

    def test_no_intercepts_when_hidden(self):
        data = b"\033[19~\033[20~\033[<0;30;24M"
        self.assertEqual(self.router.feed(data, 0, None), (data, None))
        self.assertEqual(self.router.feed(b"\033", 1, self.bar), (b"", None))
        self.assertEqual(self.router.feed(b"", 1.1, self.bar), (b"\033", None))


if __name__ == "__main__":
    unittest.main()
