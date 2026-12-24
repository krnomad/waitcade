import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from backspace import Keyboard
from campaign import Campaign, load, save_path, ROUTES
from engine import DIR, add, inside
from network_check import outline, bridge, simulate
from screen import render, span
from test_backspace import text


def tap(g,key):
    g.press(key)
    for _ in range(5):
        g.step()


class Network(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ,BACKSPACE_SAVE=tmp.name+'/slot')
        env.start()
        self.addCleanup(env.stop)

    def test_walls_escape_and_rewind(self):
        g = Campaign(5,'1')
        x,y = min(g.walls)
        g.path = [(x-1,y)]
        tap(g,'right')
        self.assertEqual(g.pos,(x-1,y))
        tap(g,'left')
        tap(g,'bs')
        self.assertEqual(g.pos,(x-1,y))
        tap(g,'right')
        tap(g,'tab')
        self.assertGreater(g.pos[0],x)
        self.assertNotIn(g.pos,g.walls)
        self.assertEqual(len(g.path),1)

    def test_all_patrol_envelopes(self):
        for stage in range(len(ROUTES)):
            g = Campaign(stage)
            rings = [(outline(stage,k),k) for k in g.links if k not in g.pair]
            if g.pair:
                rings.append((bridge(*(outline(stage,k) for k in g.pair)),g.pair))
            for ring,labels in rings:
                area = inside(ring)
                self.assertTrue(all(g.valid(p) for p in ring))
                self.assertFalse(g.keep & area)
                self.assertTrue(not g.limit or len(area)<=g.limit)
                for k in labels:
                    for points,_,_ in g.links[k]:
                        self.assertTrue(set(points)<=area)
                self.assertEqual(len(ring),len(set(ring)))

    def test_pair_order_and_limit(self):
        g = Campaign(29,'11111')
        a,d,b = (inside(outline(29,k)) for k in 'ADB')
        self.assertFalse(g.eligible(a))
        self.assertFalse(g.eligible(d))
        self.assertFalse(g.eligible(b))
        self.assertEqual(g.eligible(a|d),['A','D'])
        g = Campaign(15,'111')
        self.assertFalse(g.eligible({(x,y) for x in range(12) for y in range(8)}))

    def test_failure_retry_and_pause(self):
        g = Campaign(10,'12',False,200,500)
        g.checkpoint()
        x,y = min(g.keep)
        for _ in range(5):
            g.path = [(x-1,y-1)]
            for key in DIR:
                tap(g,key)
                tap(g,key)
        self.assertEqual(g.mode,'lost')
        self.assertIn('재도전',text(g))
        g.retry()
        self.assertEqual((g.mode,g.stage,g.hp,g.score,g.elapsed),('play',10,5,500,200))
        tap(g,'pause')
        tap(g,'right')
        self.assertEqual(g.elapsed,200)
        self.assertEqual(load().choices,'12')

    def test_reward_save_restore_and_invalid(self):
        g = Campaign(5,'',True,333,900)
        g.checkpoint()
        g = load()
        self.assertEqual(g.mode,'reward')
        tap(g,'1')
        g = load()
        self.assertEqual((g.mode,g.choices,g.elapsed),('play','1',333))
        tap(g,'space')
        self.assertEqual(g.ward[1],144)
        save_path().write_text('{"stage": 999}')
        self.assertIsNone(load())
        self.assertEqual(save_path().read_text(),'{"stage": 999}')

    def test_beam_dodge(self):
        for action,hp in (([],4),(['space'],5),(['left','up'],5)):
            g = Campaign(29,'11111')
            g.next_beam=1
            g.step()
            self.assertIn(g.pos,g.beam)
            for key in action:
                tap(g,key)
            while g.warning:
                g.step()
            self.assertEqual(g.hp,hp)

    def test_hud_and_keys(self):
        self.assertEqual(Keyboard().read(b'cx12',0),['campaign','cut','1','2'])
        for w,h in ((80,24),(120,36)):
            for stage in range(30):
                g = Campaign(stage)
                for row in render(g,w,h).rows:
                    self.assertEqual(sum(span(c[0]) for c in row if c),w)
                self.assertIn(f'{stage+1:02}/30',text(g,w,h))
                self.assertIn('X 선 끊기',text(g,w,h))
            self.assertIn('복구 완료',text(Campaign(30,'11111'),w,h))

    def test_walkthroughs(self):
        normal,fast = simulate(5),simulate(4)
        self.assertTrue(900<=sum(normal)<=1800)
        self.assertLess(sum(fast),sum(normal))
