import contextlib
import io
import os
from pathlib import Path
import pty
import select
import subprocess
import tempfile
import termios
import unittest
from unittest.mock import patch

import test_eclipse
from eclipse import LEAVE
from journey import Checkpoint, CHAPTERS, FIELDS, CHOICES, Pilgrimage, load, location, save
from mooncheck import replay, route
from pixels import width
from screens import Game


class MoonTests(unittest.TestCase):
    resize = test_eclipse.TerminalTests.resize
    until = test_eclipse.TerminalTests.until

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = patch.dict(os.environ, ECLIPSE_HOME=home.name)
        env.start()
        self.addCleanup(env.stop)

    def check_screen(self, g, label):
        for w,h in ((72,24),(120,36)):
            canvas = g.draw(w,h)
            lines = []
            for row in canvas.cells():
                line = "".join(cell[0] for cell in row if cell)
                self.assertEqual(width(line),w)
                lines.append(line)
            self.assertIn(label,"\n".join(lines))

    def test_whole_journey(self):
        rendered = set()

        def check(g):
            field = g.battle.field
            if field and field not in rendered:
                self.check_screen(g,FIELDS[field])
                rendered.add(field)

        for fast in (False,True):
            with self.subTest(fast=fast), contextlib.redirect_stdout(io.StringIO()):
                save(Checkpoint())
                totals, seen = replay(fast,check)
                self.assertEqual(len(totals),10)
                self.assertTrue(900 <= sum(a for a,_,_ in totals) <= 1800)
                self.assertLess(sum(c for _,c,_ in totals),1800)
                if fast:
                    self.assertEqual(sum(d for _,_,d in totals),0)
                self.assertTrue(set(FIELDS) <= seen)
                self.assertTrue(load().done)
                g = Game()
                g.key("j")
                self.check_screen(g,"달의 귀환")
                g.key("n")
                g.key("esc")
                self.assertTrue(load().done)
                g.key("n")
                g.key("space")
                self.assertEqual(load(),Checkpoint())
        self.assertEqual(rendered,set(FIELDS))

    def test_all_fields_from_edges_without_upgrades(self):
        for f in FIELDS:
            for x in (55,83,84,114):
                for y in (6,31,32,58):
                    for fast in (False,True):
                        with self.subTest(field=f,x=x,y=y,fast=fast):
                            b = Pilgrimage(Checkpoint())
                            b.x,b.y = x,y
                            b.queue = f
                            b.attack()
                            plan = route(b,fast)
                            for tick in range(210):
                                while plan and tick >= round(plan[0][0]*30):
                                    b.key(plan.pop(0)[1])
                                if b.near_fire:
                                    b.key("space")
                                b.update(1/30)
                                if not b.field:
                                    break
                            self.assertFalse(b.field)
                            self.assertEqual(b.life,6)
                            if f == "V":
                                self.assertEqual(b.bonus,fast)
                            if f == "F":
                                self.assertEqual(b.returns,1)

    def test_checkpoint_retry_and_reward(self):
        cp = Checkpoint(4,(),4)
        save(cp)
        g = Game()
        g.key("j")
        self.check_screen(g,"축복")
        g.key("m")
        g.key("j")
        g.key("2")
        self.assertEqual(load(),Checkpoint(4,("샘",),7))
        self.check_screen(g,"붉은 베틀")
        g.key("space")
        g.key("p")
        self.check_screen(g,"일시정지")
        g.update(20)
        self.assertEqual(g.battle.t,0)
        g.key("p")
        for _ in range(120):
            g.update(.5)
            if g.journey.mode == "lost":
                break
        self.check_screen(g,"재도전")
        g.key("space")
        self.assertEqual(g.battle.life,7)
        g.update(1)
        g.key("r")
        self.assertEqual(g.battle.t,0)
        g.key("q")
        other = Game()
        other.key("j")
        self.assertEqual(other.battle.cp,load())
        self.assertEqual(other.battle.cp.seal,4)
        self.assertEqual(other.battle.cp.advance(2).life,5)

    def test_stacked_gifts_and_pending_choice(self):
        cp = Checkpoint(3,(),1).advance(1)
        self.assertTrue(cp.reward)
        cp = cp.choose(0)
        self.assertEqual(cp.life,6)
        for chapter, choice in ((2,1),(3,1),(4,1),(5,0)):
            cp = Checkpoint(4*chapter,cp.gifts,4).choose(choice)
        save(cp)
        b = Pilgrimage(load())
        self.assertEqual(b.life,7)
        b.key("space")
        self.assertAlmostEqual(b.guard,.46)
        b.update(.5)
        b.key("x")
        self.assertAlmostEqual(b.cool,.7)

    def test_danger_and_new_run(self):
        for f in FIELDS:
            with self.subTest(field=f):
                b = Pilgrimage(Checkpoint())
                b.queue = f
                b.attack()
                b.update(b.duration+.3)
                self.assertLess(b.life,6)
        save(Checkpoint(40,tuple(pair[0] for pair in CHOICES)))
        g = Game()
        for key in ("j","n","space"):
            g.key(key)
        self.assertEqual(g.battle.cp,Checkpoint())
        self.check_screen(g,"구름의 문")

    def test_corrupt_save_protected(self):
        for bad in ("{", "[39,[],6]", "[41,[],0]", "[4,[123],4]"):
            location().write_text(bad)
            g = Game()
            g.key("j")
            self.check_screen(g,"원본 보호")
            g.journey.checkpoint(Checkpoint(1))
            self.assertEqual(location().read_text(),bad)

    def test_chapter_panels(self):
        g = Game()
        for i,(title,lesson,_,scores) in enumerate(CHAPTERS):
            self.assertLessEqual(width(lesson),58,lesson)
            self.assertEqual(len(scores),4)
            for score in scores:
                self.assertEqual(len(score.split(".")),4)
            save(Checkpoint(i*4,tuple(p[0] for p in CHOICES[:i])))
            g.key("m")
            g.key("j")
            self.check_screen(g,title)
            g.key("space")
            self.check_screen(g,"남은 반사")

    def test_terminal(self):
        self.master,self.slave = pty.openpty()
        self.addCleanup(os.close,self.master)
        self.addCleanup(os.close,self.slave)
        old = termios.tcgetattr(self.slave)
        launcher = Path(__file__).resolve().with_name("Eclipse.command")
        for args in ([],["--journey","--color","256"]):
            self.resize(72,24)
            proc = subprocess.Popen([str(launcher),*args],stdin=self.slave,
                                    stdout=self.slave,stderr=self.slave)
            try:
                if not args:
                    self.until("J 여정".encode())
                    os.write(self.master,b"j")
                self.until("수호신 여정".encode())
                os.write(self.master,b" ")
                self.until("남은 반사".encode())
                os.write(self.master,b"\033[Ax")
                self.until(b"0.")
                os.write(self.master,b"p")
                self.until("일시정지".encode())
                self.resize(60,20)
                self.until(b"Resize")
                self.resize(120,36)
                self.until("일시정지".encode())
                os.write(self.master,b"r")
                self.until("남은 반사".encode())
                self.until(b"SPACE !",5)
                os.write(self.master,b" ")
                self.until("반사 성공".encode())
                os.write(self.master,b"q")
                self.until(LEAVE.encode())
                self.assertEqual(proc.wait(2),0)
                select.select([self.slave],[],[],0)
                self.assertEqual(termios.tcgetattr(self.slave),old)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
