"""Each adapter is loaded in its own interpreter, exactly as in the launcher."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from catalog import CLASSES


def check(name, home):
    from extra import Session
    from waitcade_gate import Slot

    def snap(s):
        return json.dumps(s.codec.capture(s), sort_keys=True)

    for long in (False, True):
        root = home / str(long)
        slot = Slot(root / "slots", name)
        try:
            first = Session(name, root / "data", long)
            first.draw(80, 24)
            key = {
                "sunshift": "left",
                "shadow_blade": "space",
                "moonshot": "up",
                "skyhook": " ",
                "black_rain": "space",
                "backspace": "right",
                "bungeoppang": "1",
                "pcbang": "enter",
            }[name]
            first.press(key)
            for _ in range(16):
                first.advance(1 / 30)
            first.draw(100, 32)
            assert slot.save(first), name
            second = Session(name, root / "data", False)
            assert slot.restore(second), name
            assert snap(first) == snap(second), name
            first.reset_display()
            second.reset_display()
            assert first.draw(80, 24) == second.draw(80, 24), name
            for s in (first, second):
                for i in range(75):
                    if i == 4:
                        s.press(key)
                    s.advance(1 / 30)
            assert snap(first) == snap(second), name
            assert first.draw(100, 30) == second.draw(100, 30), name
        finally:
            slot.lock.close()


class Collection(unittest.TestCase):
    def test_each_game(self):
        for name in CLASSES:
            with self.subTest(game=name), tempfile.TemporaryDirectory() as tmp:
                subprocess.check_call(
                    [sys.executable, __file__, name, tmp],
                    env=dict(os.environ, HOME=tmp, XDG_DATA_HOME=tmp, XDG_STATE_HOME=tmp),
                )


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in CLASSES:
        assert Path.home() == Path(sys.argv[2])
        check(sys.argv[1], Path.home())
    else:
        unittest.main()
