"""python3 -m unittest -v"""
import unittest

from backspace import Display, Keyboard
from engine import FIRST, DIR, QUOTA, Game, Enemy, add, inside
from pilot import Pilot
from screen import render, size, span


def line(start, keys):
    points = [start]
    for key in keys:
        points.append(add(points[-1], DIR[key]))
    return points


def play(wave=2):
    g = Game(seed=11)
    while g.wave < wave:
        g.start_wave()
    g.enemies.clear()
    g.grace = 0
    return g


def text(g, w=80, h=24):
    return '\n'.join(''.join(cell[0] for cell in row if cell)
                     for row in render(g,w,h).rows)


class Geometry(unittest.TestCase):
    def test_concave_both_windings(self):
        keys = (['right']*5+['down']*2+['left']*3+['down']*3+
                ['left']*2+['up']*5)
        loop = line((0,0),keys)[:-1]
        sites = {(1,i) for i in range(1,5)} | {(i,1) for i in range(1,5)}
        self.assertEqual(inside(loop),sites)
        self.assertEqual(inside(loop[::-1]),sites)
        self.assertFalse(inside(loop).intersection(loop))

    def test_no_interior(self):
        self.assertFalse(inside([(1,1),(2,1),(2,2),(1,2)]))

    def test_stem_boundary_and_word(self):
        g = play()
        g.path = line((0,1),['right']+FIRST[:-1])
        g.enemies = [Enemy('@',3,2,1),Enemy('NULL',1,2,1),Enemy('@',4,2,1)]
        self.assertEqual(g.opportunity(),(1,'up',{(2,2)}))
        g.move('up')
        self.assertEqual(g.path,[(0,1),(1,1)])
        self.assertEqual([e.x for e in g.enemies],[3,4])
        self.assertEqual(g.kills,1)

    def test_shortest_and_reverse(self):
        g = play()
        p = g.pos
        g.move('up')
        g.move('down')
        self.assertEqual(g.path,[p])
        self.assertFalse(g.effects)

    def test_area_and_combo(self):
        g,h = play(),play()
        for f,n in ((g,2),(h,7)):
            f.enemies = [Enemy('@',f.pos[0]+1,f.pos[1]+1,99)]
            for key in DIR:
                for _ in range(n):
                    f.move(key)
            self.assertEqual(f.kills,1)
        self.assertGreater(h.score,g.score)
        h.enemies = [Enemy('@',1,1,1)]
        h.erase(h.enemies[:],0)
        self.assertEqual(h.combo,2)
        h.next_spawn = 500
        for _ in range(120):
            h.step()
        self.assertEqual(h.combo,0)


class Actions(unittest.TestCase):
    def test_tutorial_real_keys(self):
        g = Game()
        for key in FIRST:
            g.press(key)
        for _ in range(15):
            g.step()
        self.assertEqual(g.mode,'next')
        self.assertIn('첫 포획 성공',text(g))
        self.assertEqual(g.captures,1)
        self.assertFalse(g.enemies)

    def test_locked_and_backspace(self):
        g = play()
        g.press('tab')
        self.assertEqual(g.cd['tab'],0)
        for _ in range(15):
            g.move('left')
        g.press('bs')
        for _ in range(10):
            g.step()
        self.assertEqual(len(g.path),6)
        g.press('bs')
        self.assertEqual(g.rewind,0)
        self.assertGreater(g.grace,0)

    def test_row_no_free_pass(self):
        g = play(3)
        g.enemies = [Enemy('###',0,g.pos[1],30) for _ in range(QUOTA[3])]
        g.enemies.append(Enemy('@',0,0,30))
        g.press('enter')
        g.press('clear')
        g.step()
        self.assertEqual(g.mode,'play')
        self.assertEqual(len(g.enemies),1)
        self.assertEqual(g.kills,QUOTA[3])
        self.assertFalse(g.caught)
        g.enemies.append(Enemy('@',2,g.pos[1],30))
        g.press('enter')
        self.assertEqual(len(g.enemies),2)

    def test_tab_and_ward(self):
        g = play(4)
        g.move('left')
        start = g.pos
        g.enemies = [Enemy('NULL',start[0]-9,start[1],1)]
        g.press('tab')
        self.assertNotEqual(g.pos,start)
        self.assertNotIn(g.pos,g.enemies[0].cells())
        self.assertEqual(len(g.path),1)
        g.enemies = [Enemy('@',*g.pos,1)]
        g.press('space')
        for _ in range(40):
            g.step()
        self.assertEqual(g.hp,5)
        self.assertTrue(g.safe(g.pos))
        self.assertEqual(g.enemies[0].wait,1)

    def test_warning_grace_and_death(self):
        g = play()
        g.enemies = [Enemy('@',*g.pos,90),Enemy('@',*add(g.pos,(1,0)),90)]
        for _ in range(5):
            g.step()
        self.assertEqual(g.hp,5)
        g.step()
        self.assertEqual(g.hp,4)
        g.move('right')
        g.step()
        self.assertEqual(g.contact,0)
        g.grace,g.hp = 0,1
        for _ in range(6):
            g.step()
        self.assertEqual(g.mode,'lost')
        self.assertIn('MEMORY EXHAUSTED.',text(g))

    def test_telegraphs(self):
        g = play(5)
        e = Enemy('NULL',1,1,1)
        g.advance(e)
        self.assertEqual(e.target,g.pos)
        self.assertGreater(e.wait,25)
        g.move('up')
        g.advance(e)
        self.assertNotEqual((e.x,e.y),g.pos)
        e = Enemy('ERROR',0,0,1)
        g.advance(e)
        self.assertEqual(e.x,0)
        self.assertGreater(e.wait,25)
        g.advance(e)
        self.assertEqual(e.x,1)

    def test_pause(self):
        g = play()
        g.press('pause')
        g.press('left')
        g.step()
        self.assertIn('PAUSED',text(g))
        self.assertEqual(g.tick,0)
        g.press('esc')
        g.step()
        self.assertEqual(g.tick,1)
        self.assertEqual(len(g.path),1)

    def test_purge(self):
        g = play(6)
        g.kills,g.caught = 10,True
        g.enemies = [Enemy('ERROR',1,1,1)]
        g.step()
        self.assertIn('Ctrl+L',text(g))
        g.press('clear')
        self.assertFalse(g.enemies)
        for i in range(1,140):
            g.step()
            if i==58:
                self.assertEqual(text(g).strip(),'█')
            elif i==132:
                self.assertIn('SYSTEM RESTORED.',text(g))
                self.assertIn('WAVE 07_',text(g))
        self.assertEqual(g.wave,7)
        self.assertEqual(g.purges,1)


class Terminal(unittest.TestCase):
    def test_keyboard(self):
        k = Keyboard()
        self.assertEqual(k.read(b'\x1b[',0),[])
        self.assertEqual(k.read(b'C\x1bOD\x1b[1;5A',.01),['right','left','up'])
        self.assertEqual(k.read(b'\x7f\x08\x0c\t\r ',.02),
                         ['bs','bs','clear','tab','enter','space'])
        self.assertEqual(k.read(b'\x1b',.03),[])
        self.assertEqual(k.read(b'',.12),['esc'])
        self.assertEqual(k.read(b'\x1b[<0;19;17M',1),[])

    def test_color_diff_and_resize(self):
        d = Display()
        g = Game()
        self.assertIn(b'48;2;0;0;0m',d.draw(g,80,24))
        self.assertFalse(d.draw(g,80,24))
        self.assertIn(b'80x24',d.draw(g,72,18))
        self.assertIn(b'48;5;16m',Display(False).draw(g,120,36))
        self.assertIn('█',text(g,120,36))
        g = Game(58,30)
        g.press('up')
        g.path = [(57,29)]
        self.assertIn('█',text(g))

    def test_full_demo(self):
        for dims in ((80,24),(120,36)):
            pilot,g = Pilot(),Game(*size(*dims),seed=11)
            for frame in range(4500):
                key = pilot.key(g)
                if key:
                    g.press(key)
                g.step()
                self.assertTrue(g.valid(g.pos))
                self.assertEqual(len(g.path),len(set(g.path)))
                cells = [p for e in g.enemies for p in e.cells()]
                self.assertTrue(all(g.valid(p) for p in cells))
                self.assertEqual(len(cells),len(set(cells)))
                if frame%39==0:
                    for row in render(g,*dims,True).rows:
                        self.assertEqual(sum(span(c[0]) for c in row if c),dims[0])
                if g.mode in ('won','lost'):
                    break
            self.assertEqual(g.mode,'won')
            self.assertEqual(g.purges,3)
            self.assertGreaterEqual(g.captures,7)


if __name__ == '__main__':
    unittest.main()
