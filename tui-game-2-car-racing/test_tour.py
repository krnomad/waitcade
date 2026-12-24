"""Tour regression tests with isolated records and checkpoint paths."""
import fcntl
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import tempfile
import termios
import time
import unittest

from art import width
from race import Records
from simulate import play
from sunshift import ENTER, LEAVE, Game
from tour import END, Progress, Tour


class TourTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"records.json"
        self.path.write_text('{"best":1234}')
        self.g = Game(Records(self.path))

    def tearDown(self):
        self.assertEqual(self.path.read_text(), '{"best":1234}')

    def test_gate_and_restore(self):
        for x in (-.48, .48):
            g = self.g
            g.key('t')
            g.update(2)
            r = g.race
            r.distance = r.length-1
            r.elapsed = 45
            r.speed = 194
            r.x = x
            r.passes = r.target
            g.key('space')
            g.update(.1)
            self.assertEqual(g.race.progress.branch, -1 if x < 0 else 1)
            self.assertEqual(g.race.boost, r.boost)
            self.assertEqual(g.race.speed, r.speed)
            g.update(6)
            g.key('q')
            new = Game(Records(self.path))
            new.key('t')
            self.assertEqual(new.race.progress, g.race.progress)
            self.assertEqual(new.race.distance, 0)
            self.assertEqual(new.race.turns, g.race.turns)
            g.mode = 'menu'
            g.save.progress = Progress()

    def test_goals_retry_pause(self):
        g = self.g
        for index in (0,1,5,23):
            p = Progress(index=index, branch=1, tune=1)
            g.save.save(p)
            g.resume()
            g.update(2)
            r = g.race
            r.distance = r.length-1
            r.elapsed = 90
            r.speed = 190
            if index == 1:
                r.time = .001
            if index == 23:
                r.passes = r.target
            g.update(.2)
            self.assertEqual(g.mode, 'retry')
            self.assertEqual(Game(Records(self.path)).save.progress, p)
            g.key('space')
            self.assertEqual(g.race.distance, 0)
            g.update(3)
            g.key('p')
            g.update(100)
            self.assertAlmostEqual(g.race.elapsed, 1)
            g.key('r')
            self.assertEqual(g.race.progress, p)
            self.assertEqual(g.race.elapsed, 0)

    def test_bonus_and_final_requirements(self):
        for side in (-1,1):
            r = Tour(Progress(index=23, branch=side))
            d, lane = r.gates[0]
            r.distance = d-1
            r.x = lane*side*.6
            r.speed = 190
            r.update(.1)
            self.assertAlmostEqual(r.time, 62.9+(4 if side > 0 else 0))
            self.assertEqual(len(r.gates), 1)
            r.elapsed = 55
            r.passes = r.target-1
            r.checkpoint()
            self.assertFalse(r.won)
            r.passes += 1
            r.checkpoint()
            self.assertTrue(r.won)
            self.assertEqual(r.advance().index, END)

    def test_pit_and_tunes(self):
        for key in '123':
            self.g.save.save(Progress(index=3, points=22))
            g = Game(Records(self.path))
            g.key('t')
            self.assertEqual(g.mode, 'pit')
            g.key(key)
            other = Game(Records(self.path))
            other.key('t')
            self.assertEqual(other.mode, 'play')
            self.assertEqual(other.race.progress.tune, int(key))
            self.assertEqual(other.race.progress.points, 22)
            self.assertEqual(other.race.progress.rank, 3)

    def test_bad_save_preserved(self):
        for data in ('bad', '{}', '{"index":999}', '[]'):
            self.g.save.path.write_text(data)
            g = Game(Records(self.path))
            g.key('t')
            g.save.save(Progress(index=1))
            self.assertTrue(g.save.error)
            self.assertEqual(g.save.path.read_text(), data)

    def test_hud_width_and_labels(self):
        g = self.g
        for w,h in ((72,24),(96,29)):
            for i in range(END):
                g.save.progress = Progress(index=i, tune=2, branch=-1, points=227)
                g.resume()
                g.countdown = 0
                r = g.race
                r.distance = r.length-100
                for mode in ('play','pause','retry','pit' if i < END-3 else 'ending'):
                    g.mode = mode
                    lines = [''.join(cell[0] for cell in row if cell)
                             for row in g.draw(w,h).cells()]
                    self.assertTrue(all(width(row)==w for row in lines))
                    if mode == 'play':
                        self.assertIn(r.name, lines[0])
                        self.assertIn(r.objective, lines[0])
                        self.assertIn("다음", lines[-2])
                        self.assertIn("부스트", lines[-1])

    def test_full_runs(self):
        times = []
        for expert in (False, True):
            rows, p = play(expert)
            self.assertEqual(len(rows), END)
            self.assertEqual(p.index, END)
            self.assertAlmostEqual(p.seconds, sum(row[2] for row in rows))
            self.assertTrue(900 <= p.seconds <= 1800)
            times.append(p.seconds)
        self.assertLess(times[1], times[0])

    def test_terminal(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        original = termios.tcgetattr(slave)
        def resize(w,h):
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH',h,w,0,0))
        def until(label):
            buf = bytearray()
            deadline = time.monotonic()+6
            while time.monotonic() < deadline:
                if select.select([master], [], [], .15)[0]:
                    buf.extend(os.read(master,65536))
                    if label.encode() in buf:
                        return buf
            self.fail(f"Missing {label!r} in PTY, tail {buf[-160:]!r}")
        resize(72,24)
        proc = subprocess.Popen(['./Sunshift.command'], cwd=Path(__file__).resolve().parent,
                                env=dict(os.environ, XDG_DATA_HOME=str(self.path.parent),
                                         PYTHONDONTWRITEBYTECODE="1"),
                                stdin=slave, stdout=slave, stderr=slave)
        try:
            self.assertIn(ENTER.encode(), until('챔피언십'))
            os.write(master,b't')
            self.assertIn('귤빛'.encode(), until('부스트'))
            resize(60,20)
            until('Resize')
            resize(96,29)
            self.assertIn('추월'.encode(), until('조향'))
            until('자동 가속')
            os.write(master,b'\x1b[Cw ')
            until('BOOST')
            os.write(master,b'p')
            until('일시정지')
            os.write(master,b'm')
            until('챔피언십')
            os.write(master,b'q')
            until(LEAVE)
            self.assertEqual(proc.wait(timeout=3), 0)
            # macOS sets PENDIN on restoration until the next canonical input.
            os.write(master, b"ok\n")
            self.assertTrue(select.select([slave], [], [], 1)[0])
            self.assertEqual(os.read(slave, 10), b"ok\n")
            self.assertEqual(termios.tcgetattr(slave), original)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


if __name__ == '__main__':
    unittest.main()
