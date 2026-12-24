"""Deterministic playthroughs, pixel checks and a real POSIX terminal session."""
import fcntl
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import termios
import time
import unittest

from battle import Battle, LIVES, HEALTH, SCENE_TIME
from dragon import joints
from eclipse import Display, ENTER, LEAVE, Keyboard
from pixels import Canvas, width
from playcheck import Screen
from screens import Game


class CombatTests(unittest.TestCase):
    def test_win_by_keyboard_without_demo(self):
        g = Game()
        g.key('space')
        b = g.battle
        actions, phases = set(), set()
        last = None
        for _ in range(1100):
            actions.add(b.action)
            phases.add(b.phase)
            if b.near_fire and not b.guard:
                g.key('space')
            if b.action != last:
                if b.action == 'storm':
                    g.key('left' if b.x > 82 else 'right')
                elif b.action == 'breath':
                    g.key('up' if b.y > 32 else 'down')
            if b.scene:
                self.assertEqual(b.hp, 2)
                self.assertIsNone(b.shot)
                actions.add('eclipse')
            last = b.action
            g.update(.05)
            if g.mode == "results":
                break
        self.assertEqual(phases, {1, 2, 3})
        self.assertTrue({'eclipse','strike','burn','flight'} <= actions)
        self.assertEqual((g.mode, b.result, b.hp, b.life), ('results', 'won', 0, LIVES))
        self.assertEqual(b.returns, HEALTH)
        self.assertEqual(b.dodges, 6)
        g.key('space')
        self.assertEqual((g.mode, g.battle.hp, g.battle.phase), ('play', HEALTH, 1))

    def test_defeat_restart_and_pause(self):
        g = Game()
        g.key("space")
        g.update(.7)
        g.key("esc")
        g.update(40)
        self.assertAlmostEqual(g.battle.t, .7)
        g.key('p')
        g.update(40)
        self.assertEqual((g.mode, g.battle.result, g.battle.life), ('results','lost',0))
        g.key("r")
        self.assertEqual((g.battle.life, g.battle.t), (LIVES, 0))
        g.update(2)
        g.key('p')
        g.key('r')
        self.assertEqual((g.mode, g.battle.t), ('play', 0))
        g.key('m')
        self.assertEqual(g.mode, 'title')
        g.key('q')
        self.assertTrue(g.quit)

    def test_parry_requires_timing_and_return_travel(self):
        b = Battle()
        b.update(1.8)
        b.key('space')
        b.update(.5)
        self.assertFalse(b.guard)
        b.key('space')
        self.assertFalse(b.guard)
        b.update(.85)
        self.assertEqual((b.hp, b.life), (HEALTH, LIVES-1))
        b = Battle()
        b.update(2.5)
        self.assertTrue(b.near_fire)
        b.key('space')
        b.update(.2)
        self.assertTrue(b.shot.reflected)
        self.assertEqual(b.hp, HEALTH)
        b.update(1)
        self.assertEqual((b.hp, b.life, b.returns), (HEALTH-1, LIVES, 1))

    def test_movement_dash_and_invincibility(self):
        b = Battle()
        b.key('left')
        b.update(.2)
        self.assertAlmostEqual(b.x, 83-39*.19)
        b.key('x')
        b.update(.18)
        self.assertAlmostEqual(b.x, 83-39*.19-101*.17)
        b.key('x')
        self.assertEqual(b.dash, 0)
        b.hit()
        self.assertEqual(b.life, LIVES)
        b.update(.2)
        b.hit()
        b.hit()
        self.assertEqual(b.life, LIVES-1)
        for key in ['left','up','up','up','up','up','up']:
            b.key(key)
            b.update(.2)
        self.assertEqual((b.x,b.y), (55,6))

    def test_fire_shield_does_not_stop_storm_or_breath(self):
        for serial in (1, 3):
            b = Battle()
            b.serial = serial
            b.attack()
            b.update(b.timer-.1)
            self.assertTrue(b.hazard)
            b.key('space')
            b.update(.7)
            self.assertEqual(b.life, LIVES-1)
            self.assertFalse(b.returns)


class FrameTests(unittest.TestCase):
    def test_incremental_reader_consumes_processed_bytes(self):
        screen = Screen()
        g, display = Game(), Display()
        for key in ('', 'space', 'p', 'r'):
            g.key(key)
            stream = display.frame(g, 120, 36).encode()
            # Split both UTF-8 glyphs and ANSI sequences across reads.
            for i in range(0, len(stream), 37):
                screen.read(stream[i:i+37])
                self.assertLess(len(screen.pending), 25)
            self.assertEqual(screen.pending, '')
            for row, line in enumerate(g.draw(120, 36).cells()):
                self.assertEqual(''.join(screen.lines[row]),
                                 ''.join(cell[0] for cell in line if cell))

    def test_controls(self):
        k = Keyboard()
        self.assertEqual(k.decode(b'\x1b[', 0), [])
        self.assertEqual(k.decode(b'A\x1bOB\x1b[1;2D\x1b[C', .02),
                         ['up', 'down', 'left', 'right'])
        self.assertEqual(k.decode(b'WsaDx ', .03), ['up','down','left','right','x','space'])
        self.assertEqual(k.decode(b'\x1b', .1), [])
        self.assertEqual(k.decode(b'', .2), ['esc'])

    def test_width_and_incremental_display(self):
        g = Game()
        for key in ('', 'h', 'space', 'p', 'r'):
            g.key(key)
            for w, h in ((72,24), (96,29), (120,36), (160,52), (144,24)):
                c = g.draw(w,h)
                for row in c.cells():
                    self.assertEqual(sum(width(v[0]) for v in row if v), w)
                d = Display(w != 72)
                out = d.frame(g,w,h)
                self.assertIn('38;2;' if d.rgb else '38;5;', out)
                self.assertIn('▀', out)
                self.assertEqual(d.frame(g,w,h), '')
                self.assertIn('Resize', d.frame(g,55,18))
                self.assertIn('▀', d.frame(g,w,h))

    def test_chain_and_scene(self):
        g = Game()
        g.key("space")
        b = g.battle
        c = Canvas(120,36)
        first = joints(c, b)
        self.assertGreater(len(first), 100)
        b.update(.4)
        self.assertNotEqual(first[105], joints(c,b)[105])
        b.update(19.7, True)
        self.assertTrue(b.scene)
        before = b.x, b.y
        g.key("left")
        b.update(1.82-b.scene)
        self.assertEqual((b.x,b.y), before)
        dark = g.draw(120,36)
        self.assertFalse(dark.labels)
        self.assertFalse(any(map(any, dark.p)))
        b.update(.87)
        eyes = g.draw(120,36)
        self.assertGreater(eyes.p[35][40], 0)
        self.assertLess(eyes.p[35][60], 0x080000)
        self.assertGreater(eyes.p[35][80], 0xA00000)
        b.update(.32)
        flash = g.draw(120,36)
        self.assertGreater(sum(v > 0x606060 for row in flash.p for v in row), 1500)
        self.assertGreater(sum(v < 0x201F40 for row in flash.p for v in row), 1200)
        b.update(SCENE_TIME-b.scene+.08)
        self.assertEqual(b.phase, 3)

    def test_reel_and_takeover(self):
        g = Game()
        g.key('v')
        stages = set()
        for i in range(405):
            g.update(.05)
            b = g.battle
            if b.scene > 2.95 and i < 200:
                stages.add('lightning')
            if b.result:
                stages.add(b.result)
            stages.add(b.phase)
        self.assertTrue({1, 2, 3, 'lightning','won'} <= stages)
        self.assertEqual(g.battle.phase, 1)
        g.key('space')
        self.assertEqual((g.demo, g.mode, g.battle.t), (False, 'play', 0))


class TerminalTests(unittest.TestCase):
    def resize(self, w, h):
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack('HHHH', h, w, 0, 0))

    def until(self, expected, seconds=3):
        output = bytearray()
        deadline = time.monotonic()+seconds
        while expected not in output:
            remaining = deadline-time.monotonic()
            if remaining <= 0 or not select.select([self.master], [], [], remaining)[0]:
                self.fail(f"missing {expected!r}, tail {output[-100:]!r}")
            output.extend(os.read(self.master, 65536))
        return bytes(output)

    def test_startup_modes(self):
        self.master, self.slave = pty.openpty()
        self.addCleanup(os.close, self.master)
        self.addCleanup(os.close, self.slave)
        self.resize(96,29)
        launcher = Path(__file__).resolve().with_name('Eclipse.command')
        for args, label in [((), '연전 1/4'), (('--rush',), '연전 1/4'),
                            (('--menu',), '출격'), (('--demo',), 'DEMO')]:
            with self.subTest(args=args):
                proc = subprocess.Popen([str(launcher), *args], stdin=self.slave,
                                        stdout=self.slave, stderr=self.slave)
                try:
                    self.until(label.encode())
                    os.write(self.master, b'q')
                    self.until(LEAVE.encode())
                    self.assertEqual(proc.wait(2), 0)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()

    def test_launcher_keys_resize_and_restore(self):
        self.master, self.slave = pty.openpty()
        self.addCleanup(os.close, self.master)
        self.addCleanup(os.close, self.slave)
        self.resize(60,20)
        old = termios.tcgetattr(self.slave)
        launcher = Path(__file__).resolve().with_name('Eclipse.command')
        proc = subprocess.Popen([str(launcher),'--color','truecolor'],
                                stdin=self.slave, stdout=self.slave, stderr=self.slave)
        try:
            self.assertIn(ENTER.encode(), self.until(b'Resize'))
            self.assertFalse(termios.tcgetattr(self.slave)[3] & termios.ECHO)
            self.resize(120,36)
            self.until('연전 1/4'.encode())
            os.write(self.master,b'm')
            self.assertIn('▀'.encode(), self.until('출격'.encode()))
            os.write(self.master,b' ')
            self.until(b'PHASE 01')
            os.write(self.master,b'\033[Ax')
            self.until(b'0.')
            os.write(self.master,b'p')
            self.until(b'P A U S E')
            self.resize(50,17)
            self.until(b'Resize')
            self.resize(80,24)
            self.until(b'P A U S E')
            os.write(self.master,b'r')
            self.until(b'PHASE 01')
            os.write(self.master,b'q')
            self.until(LEAVE.encode())
            self.assertEqual(proc.wait(2), 0)
            # Darwin sets PENDIN when restoring ICANON, until the next read poll.
            select.select([self.slave], [], [], 0)
            self.assertEqual(termios.tcgetattr(self.slave), old)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


if __name__ == '__main__':
    unittest.main()
