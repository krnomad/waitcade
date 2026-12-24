"""Python-only regression tests. See playcheck.py for the real-time PTY run."""
from copy import deepcopy
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from art import width
from flight import Flight, DT, G, LAST, STARS, FINISH, DECK, FLOOR, pilot
from probe import trial
from skyhook import Input, Screen, Game


def advance(f, condition, limit=600):
    for _ in range(limit):
        if condition():
            return
        f.step()
    raise AssertionError((f.mode, f.i, f.x, f.y))


def opening():
    f = Flight()
    f.tap()
    advance(f, lambda: f.delta>=0)
    return f


def demo(fps, path=None):
    game = Game(True, path)
    seen = set()
    for _ in range(fps*55):
        game.update(1/fps)
        f = game.f
        seen.add((f.ring.stage,f.mode))
        if f.over:
            return f, seen
    raise AssertionError('demo timed out')


class Physics(unittest.TestCase):
    def test_rope_and_velocity(self):
        f = Flight()
        f.tap()
        angle = f.angle
        while f.delta<0:
            f.step()
            self.assertGreater(f.angle,angle)
            angle = f.angle
            x,y = f.x-f.ring.x,f.y-f.ring.y
            self.assertAlmostEqual(hypot(x,y),f.length)
            self.assertAlmostEqual(x*f.vx+y*f.vy,-f.length*f.reel)
        self.assertLess(f.t,1.5)
        self.assertLess(f.vy,0)
        before = f.vx,f.vy
        f.tap()
        self.assertEqual(before,(f.vx,f.vy))
        for _ in range(24):
            f.step()
        self.assertGreater(f.vx,before[0])
        self.assertAlmostEqual(f.vy,before[1]+24*G*DT)
        self.assertEqual(f.perfect,1)

    def test_different_arcs(self):
        a = opening()
        b = deepcopy(a)
        a.tap()
        advance(b,lambda: b.delta>14)
        b.tap()
        self.assertEqual((a.grade,b.grade),('PERFECT','GOOD'))
        self.assertGreater(a.vx,b.vx)
        self.assertGreater(a.vy,b.vy)
        advance(a,lambda: a.target)
        b = deepcopy(a)
        a.tap()
        for _ in range(28):
            b.step()
        b.tap()
        self.assertNotAlmostEqual(a.length,b.length)
        self.assertNotAlmostEqual(a.spin,b.spin)

    def test_miss_hold_and_buffer(self):
        f = opening()
        late = deepcopy(f)
        advance(late,lambda: late.over)
        self.assertIn('지나쳤',late.reason)
        f.tap()
        advance(f,lambda: f.ring.x-f.x < f.reach+2)
        self.assertFalse(f.target)
        miss = deepcopy(f)
        f.tap()
        advance(f,lambda: f.mode=='swing',16)
        advance(miss,lambda: miss.over)
        self.assertIn('놓쳤',miss.reason)

    def test_break_combo(self):
        f = opening()
        f.tap()
        advance(f,lambda: f.target)
        f.tap()
        advance(f,lambda: f.delta>27)
        f.tap()
        self.assertEqual((f.combo,f.best_combo),(0,1))

    def test_last_gate(self):
        f = Flight()
        for _ in range(6000):
            if f.i==LAST and f.mode=='swing':
                break
            if pilot(f,6):
                f.tap()
            f.step()
        for offset in (-25,-19,0,18,24):
            g = deepcopy(f)
            advance(g,lambda: g.delta>=offset)
            before = g.vx,g.vy
            g.tap()
            self.assertEqual((g.vx,g.vy),before)
            if abs(offset)>21:
                self.assertIn('마지막',g.reason)
                continue
            advance(g,lambda: g.rate<.5)
            self.assertLess(g.y,0)
            self.assertGreater(g.peak,f.peak)
            advance(g,lambda: g.mode=='run')
            self.assertEqual(g.y,FLOOR)
            self.assertTrue(DECK<=g.x<FINISH)
            advance(g,lambda: g.over)
            self.assertEqual(g.mode,'won')

    def test_bamboo_reaction_times(self):
        # Late catches used to shorten the next two swings so much that
        # these players lost at rings 5-7 despite clearing the rooftops.
        for catch,release in ((.30,.35),(.35,.30),(.32,.32),(.35,.40)):
            with self.subTest(catch=catch,release=release):
                f = trial(catch,release)
                self.assertGreaterEqual(f.ring.stage,2)

    def test_timing_matrix(self):
        a,b = trial(.1,.12),trial(.2,.2)
        self.assertEqual((a.mode,b.mode),('won','won'))
        self.assertNotEqual(a.stars,b.stars)
        self.assertLess(a.t,b.t)
        self.assertEqual(trial(.42,.46).mode,'lost')
        f,g = trial(jitter=.1,seed=9),trial(jitter=.1,seed=9)
        self.assertEqual(vars(f),vars(g))


class TerminalAndSession(unittest.TestCase):
    def test_clock_and_demo(self):
        a,seen = demo(16)
        b,_ = demo(37)
        self.assertEqual((a.t,a.score,a.x),(b.t,b.score,b.x))
        self.assertTrue(all((s,'swing') in seen for s in range(5)))
        self.assertEqual((a.mode,a.perfect,a.best_combo),('won',22,22))
        self.assertEqual(a.stars,set(STARS))

    def test_repeat_guard(self):
        game, kb = Game(), Input()
        for i in range(32):
            if i==0 or i>=15:
                for k in kb.decode(b'   ',i/30):
                    game.key(k)
            game.update(1/30)
        self.assertEqual(game.f.mode,'swing')
        game.update(.17)
        for k in kb.decode(b' ',1.24):
            game.key(k)
        self.assertEqual(game.f.mode,'air')
        self.assertEqual(list(kb.decode(b'\x1b',2)),[])
        self.assertEqual(list(kb.decode(b'[A',2.02)),[])
        self.assertEqual(list(kb.decode(b'\x1b',3)),[])
        self.assertEqual(list(kb.decode(b'',3.05)),['p'])

    def test_transition_output(self):
        # Measure actual ANSI, independent of CPU speed or terminal buffering.
        for rgb,limit in ((True,22000),(False,14500)):
            game = Game(True)
            screen = Screen(rgb)
            game.update(5)
            screen.frame(game,120,36)
            sizes = []
            while game.f.x<280:
                game.update(1/30)
                data = screen.frame(game,120,36).encode()
                if game.f.i==4:
                    sizes.append(len(data))
                    self.assertNotIn(b'\x1b[2J',data)
            self.assertGreater(len(sizes),15)
            self.assertLess(sum(sizes)/len(sizes),limit)

    def test_pause_resize_and_color(self):
        game = Game()
        screen = Screen(True)
        self.assertIn('80x24',screen.frame(game,60,20))
        game.key(' ')
        game.update(.4)
        game.key('p')
        game.update(5)
        self.assertAlmostEqual(game.f.t,.4)
        for w,h in ((80,24),(96,29),(120,36),(190,60)):
            frame = screen.frame(game,w,h)
            self.assertIn('38;2;',frame)
            self.assertIn('일시정지',frame)
            self.assertIn('▀',frame)
            self.assertEqual(screen.frame(game,w,h),'')
        self.assertIn('38;5;',Screen(False).frame(game,80,24))
        game.key('r')
        self.assertEqual(game.f.t,0)
        game.key('m')
        self.assertEqual(game.screen,'title')

    def test_next_ring_is_visible(self):
        # Catch at the furthest allowed distance for the widest framing.
        game = Game()
        game.key(' ')
        f = game.f
        checked = set()
        for _ in range(6000):
            if pilot(f):
                f.tap()
            if f.mode=='swing' and f.i<LAST and f.i not in checked:
                for w,h in ((80,24),(120,36)):
                    with patch('art.ring') as draw:
                        game.draw(w,h)
                        active = next(call.args[1] for call in draw.call_args_list if call.args[4])
                        ahead = [call.args[1:3] for call in draw.call_args_list if call.args[1]>active]
                        self.assertTrue(ahead,f.i)
                        x,y = ahead[0]
                        self.assertTrue(0<x<w and 4<y<2*h-6,(f.i,w,x,y))
                checked.add(f.i)
            f.step()
            if f.over:
                break
        self.assertEqual(len(checked),LAST)

    def test_all_scenes(self):
        game = Game(True)
        for i in range(170):
            game.update(.24)
            for w,h in ((80,24),(120,36)):
                c = game.draw(w,h)
                self.assertEqual(len(c.p),2*h)
                self.assertTrue(all(len(row)==w for row in c.p))
                self.assertTrue(all(0<=x<w and 0<=y<h for x,y in c.labels))
                for (x,y),label in c.labels.items():
                    if label and width(label[0])==2:
                        self.assertIsNone(c.labels[x+1,y])
                self.assertIn('Q 종료',''.join(v[0] for v in c.labels.values() if v))
        self.assertEqual(game.f.mode,'won')

    def test_records(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder)/'score.json'
            demo(30,path)
            self.assertFalse(path.exists())
            path.write_text('{"score":true,"combo":9000}')
            game = Game(records=path)
            self.assertEqual(game.best,0)
            game.key(' ')
            game.update(1.)
            game.key(' ')
            game.update(2.)
            self.assertTrue(game.record)
            self.assertEqual(Game(records=path).best,game.f.score)
            game.key(' ')
            self.assertEqual((game.f.combo,game.chain),(0,1))
            self.assertFalse(game.record)
            game = Game(records=path/'bad')
            game.key(' ')
            game.update(3)
            self.assertTrue(game.save_error)


if __name__=='__main__':
    unittest.main()
