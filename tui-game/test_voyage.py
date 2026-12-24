import fcntl
import os
from pathlib import Path
import pty
import re
import select
import struct
import subprocess
import tempfile
import termios
import time
import unittest
from unittest.mock import patch

from art import Canvas, width
from ocean import Logbook
from screens import Game
from simulate import run
from voyage import Watch, ORDERS


class ExpeditionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"log.json"
        self.path.write_text('{"best":123,"counts":[0,0,0,0,1,0,0,0,0]}')
        self.original = self.path.read_bytes()
        self.game = Game(Logbook(self.path))

    def keys(self, *keys):
        for key in keys:
            self.game.key(key)

    def test_checkpoint_and_shared_guide(self):
        self.keys("e","right","space")
        game = self.game
        game.update(5)
        self.assertEqual(game.trip.work, 0)
        self.keys("space")
        game.update(.6)
        self.keys("p","b")
        before = game.trip.work
        game.update(50)
        self.assertEqual(game.trip.work, before)
        self.keys("b","p")
        for i in range(1300):
            if game.mode == "play" and not game.trip.motion:
                self.keys("space")
            game.update(.1)
        self.assertEqual(game.route.stage, 1)
        self.keys("space","space","down","space","q")
        restored = Game(Logbook(self.path))
        restored.key("e")
        restored.key("space")
        self.assertEqual((restored.trip.index, restored.route.gear, restored.trip.work), (1,1,0))
        self.assertEqual(restored.route.counts, game.route.counts)
        self.assertGreater(restored.book.found, 1)
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_failure_retry(self):
        self.keys("e","space")
        self.game.key("down")
        self.game.update(.5)
        self.assertGreater(self.game.trip.work, 0)
        for i in range(310):
            if self.game.mode == "play":
                self.keys("left" if i%2 else "right")
                self.game.update(.2)
        self.assertEqual(self.game.mode, "report")
        self.assertEqual(self.game.route.stage, 0)
        old = self.game.trip
        self.game = Game(Logbook(self.path))
        self.keys("e","space")
        self.assertLess(self.game.trip.goal, old.goal)
        self.assertGreater(self.game.trip.radius, old.radius)
        self.keys("p","m")
        self.assertEqual(self.game.mode, "menu")

    def test_fallback_legend_and_ending(self):
        route = self.game.route
        route.stage = 19
        route.losses = 1
        g = Watch(route)
        for k in [3]*5+[4,6]+[7]*10:
            g.register(k)
        self.assertFalse(g.won)
        g.register(8)
        self.assertFalse(g.won)
        g.work = 46
        for k in [7]*6:
            g.register(k)
        self.assertFalse(g.won)
        g.register(8)
        self.assertTrue(g.won)
        route.settle(g)
        self.game = Game(Logbook(self.path))
        self.keys("e")
        self.assertEqual(self.game.mode, "report")
        self.game.draw(72,24)
        self.keys("n")
        self.assertEqual(self.game.route.stage, 0)
        self.assertEqual(self.game.route.counts[8], 2)

    def test_invalid_preserved(self):
        path = self.game.route.path
        path.write_text('{"stage": -1}')
        self.game = Game(Logbook(self.path))
        self.keys("e","space","space")
        self.game.update(1)
        self.assertTrue(self.game.route.error)
        self.assertEqual(path.read_text(), '{"stage": -1}')

    def test_korean_layout(self):
        draw_text = Canvas.text
        def check(canvas,x,row,text,*args,**kwargs):
            self.assertGreaterEqual(x, 0, text)
            self.assertLessEqual(x+width(text), canvas.w, text)
            self.assertTrue(0 <= row < canvas.h//2)
            draw_text(canvas,x,row,text,*args,**kwargs)
        with patch.object(Canvas, "text", check):
            for w,h in [(72,24),(96,29)]:
                for i in range(len(ORDERS)):
                    self.game.route.stage = i
                    self.game.trip = g = Watch(self.game.route)
                    g.progress = g.needed
                    g.streak = 20
                    g.notice_time, g.notice = 1,"NEW  오로라가오리  +450"
                    for mode in ("menu","chart","play","pause","guide","report"):
                        self.game.mode = mode
                        for row in self.game.draw(w,h).cells():
                            self.assertEqual(sum(width(cell[0]) for cell in row if cell), w)

    def test_full_replays(self):
        for skilled in (False, True):
            stages = run(skilled, False)
            self.assertEqual(len(stages),20)
            self.assertTrue(900 <= sum(t[0] for t in stages) <= 1800)
            self.assertLess(sum(t[1] for t in stages),1800)

    def test_real_tty(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        original = termios.tcgetattr(slave)
        def size(w,h):
            fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",h,w,0,0))
        size(72,24)
        env = dict(os.environ, XDG_DATA_HOME=str(self.path.parent), PYTHONDONTWRITEBYTECODE="1")
        launcher = Path(__file__).resolve().with_name("Moonfin.command")
        proc = subprocess.Popen([str(launcher)], stdin=slave, stdout=slave, stderr=slave, env=env)
        def expect(label):
            buf = b""
            deadline = time.monotonic()+4
            while time.monotonic() < deadline:
                if select.select([master],[],[],.1)[0]:
                    buf += os.read(master,65536)
                    if label.encode() in buf or label.encode() in re.sub(rb"\x1b\[[0-9;?]*[a-zA-Z]",b"",buf):
                        return
            self.fail((label, re.sub(rb"\x1b\[[0-9;?]*[a-zA-Z]",b"",buf)[-200:]))
        try:
            expect("달빛 원정")
            os.write(master,b"e")
            expect("출항")
            os.write(master,b"\x1b[C ")
            expect("감속 미끼")
            os.write(master,b"\x1b[D\x1b[B ")
            expect("중층")
            size(60,20)
            expect("Resize")
            size(96,29)
            expect("달맞이 만")
            os.write(master,b"p")
            expect("잠시 쉬는 중")
            os.write(master,b"b")
            expect("물고기 도감")
            os.write(master,b"bpmq")
            expect("\x1b[?25h\x1b[?1049l")
            self.assertEqual(proc.wait(timeout=3),0)
            # A canonical read clears macOS PENDIN after leaving cbreak.
            os.write(master,b"ok\n")
            self.assertTrue(select.select([slave],[],[],1)[0])
            self.assertEqual(os.read(slave,32),b"ok\n")
            self.assertEqual(termios.tcgetattr(slave),original)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    unittest.main()
