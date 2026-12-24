from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from black_rain import Input
from night import Night, Record, read_record
from route import MISSIONS
from scene import draw, width
from test_black_rain import advance


class Expedition(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.g = Night(10, folder=self.folder)
        self.g.key('n')

    def mission(self, number, pack=0):
        g = self.g
        g.record = Record(10, number-1)
        g.resume()
        if pack:
            g.pack = pack
            g.spawn()
        return g

    def shoot(self, b):
        self.g.key(('click', round(b.x), round(b.y)))

    def test_checkpoint_choice_retry(self):
        g = self.g
        original = next(self.folder.iterdir())
        before = original.read_bytes()
        while g.mode == 'play':
            self.shoot(g.targets[0])
            advance(g, 12+g.reload)
        self.assertEqual((g.mode, g.record.index, g.record.stars), ('camp', 1, 1))
        second = Night(99, folder=self.folder)
        second.key('n')
        self.assertEqual(second.mode, 'camp')
        second.key(('click', 15, 35))
        self.assertEqual(second.capacity, 6)
        second.key('space')
        second.key('pause')
        advance(second, 200)
        self.assertEqual(second.clock, 0)
        second.key('q')
        new = Night(20, folder=self.folder)
        new.key('n')
        self.assertEqual((new.capacity, new.record.seed, new.shots), (6, 10, 0))
        for _ in range(4):
            advance(new, new.deadline)
        self.assertEqual(new.mode, 'fallen')
        new.key('space')
        self.assertEqual((new.mode, new.record.index, new.lives), ('play', 1, 4))
        self.assertEqual(original.read_bytes(), before)
        (self.folder/'night1-99999999999999999999.json').write_text('bad')
        self.assertEqual(read_record(self.folder), new.record)

    def test_input_and_classic(self):
        self.assertEqual(Input().parse(b'n123te\x1b[<2;11;11M\x1b[<1;22;22M', 0, (80, 24)),
                         list('n123tee')+['r'])
        g = self.g
        g.key('space')
        g.key('r')
        self.assertEqual((g.quick, g.ammo), (1, 4))
        g.key('pause')
        g.key('t')
        g.key('space')
        g.key('space')
        self.assertFalse(g.night)
        self.assertEqual(g.mode, 'clear')

    def test_mirage_cover_order_and_friendly_fire(self):
        g = self.mission(9)
        self.shoot(g.targets[1])
        self.assertEqual((g.hits, g.lives), (0, 3))
        g = self.mission(7)
        x = g.posts[0]
        g.key(('click', x, 33))
        self.assertIn('기둥', g.message)
        g.key('e')
        self.assertFalse(g.blocked(x, 33))
        g = self.mission(15)
        self.shoot(g.targets[1-g.focus])
        self.assertEqual(g.hits, 0)
        advance(g, 10)
        self.shoot(g.targets[g.focus])
        self.assertEqual(g.hits, 1)
        g = self.mission(11)
        advance(g, g.deadline-1)
        g.key(('click', 60, 49))
        self.assertEqual((g.flare, g.elapsed, g.ammo), (False, 0, 3))
        g = self.mission(21)
        g.key(('click', *g.ship))
        self.assertEqual(g.lives, 3)
        advance(g, g.deadline)
        self.assertEqual(g.lives, 2)

    def test_cross_and_weak_point(self):
        g = self.mission(25)
        g.key('e')
        self.shoot(g.targets[0])
        self.assertIn('수문', g.message)
        g = self.mission(17)
        b = g.targets[0]
        g.key(('click', round(b.x)+7, round(b.y)))
        self.assertIn('장갑', g.message)
        advance(g, 10)
        self.shoot(g.targets[0])
        self.assertEqual(g.hits, 1)

    def test_finale(self):
        g = self.mission(40, len(MISSIONS[-1][2].packs)-1)
        for i in (1, 0, 2, 1):
            b = next(b for b in g.targets if b.id == i)
            if g.blocked(round(b.x), round(b.y)):
                g.key('e')
            self.shoot(b)
            if not g.hits:
                self.assertIn('심장', g.message)
            advance(g, 10)
        self.assertEqual((g.mode, g.record.index), ('dawn', 40))
        self.assertEqual(read_record(self.folder), g.record)

    def test_layout(self):
        for number in range(1, 41):
            g = self.mission(number)
            for w, h in ((80, 24), (120, 36)):
                for mode in ('play', 'camp', 'fallen', 'dawn'):
                    g.mode = mode
                    for row in draw(g, w, h).cells():
                        self.assertEqual(sum(width(c[0]) for c in row if c), w)
