import unittest

from black_rain import Game, Input, Screen, color
from hunt import FPS, MAG
from scene import draw, width
from shapes import W, H, bodies
from storm import Storm


def advance(g, n):
    for _ in range(n):
        g.tick()


class Physics(unittest.TestCase):
    def test_shared_impact_and_shot_mask(self):
        for stage in range(5):
            for frame in (0, 13, 36, 75, 189, 300):
                targets = bodies(stage, frame/FPS, frame/480, {0, 1}, -1)
                for x in range(W):
                    y = min(b.roof[x] for b in targets)
                    if y < H:
                        self.assertTrue(any(b.has(x, y) for b in targets))
                    self.assertFalse(any(b.has(x, z) for z in range(y) for b in targets))
                storm = Storm(4)
                storm.drops = [(x, -1., 61, 0) for x in range(W)]
                storm.tick(targets)
                self.assertTrue(storm.beads)
                for i, u, v, _, _ in storm.beads:
                    b = targets[i]
                    x, y = round(b.x+u*b.s), round(b.y+v*b.s)
                    self.assertTrue(b.has(x, y))
                    self.assertEqual(storm.roof[x], y)

    def test_shadow_clear_and_runoff(self):
        g = Game(12)
        g.start()
        for _ in range(30):
            g.tick()
            self.assertTrue(all(y < g.storm.roof[x] for x, y, *_ in g.storm.drops))
        storm = Storm(1)
        b = g.targets[0]
        x = round(b.x)+2
        storm.impact(b, x, b.roof[x], False)
        start = storm.beads[0][1:3]
        for _ in range(4):
            storm.flow({0: b})
        self.assertNotEqual(storm.beads[0][1:3], start)
        for _ in range(12):
            storm.flow({0: b})
        self.assertFalse(storm.beads)

    def test_no_body_layer(self):
        g = Game(0)
        for i in range(5):
            g.enter(i)
            g.mode = 'play'
            g.refresh()
            g.storm = Storm(1)
            full = list(draw(g, 80, 24).cells())
            g.targets.clear()
            self.assertEqual(full, list(draw(g, 80, 24).cells()))


class Rules(unittest.TestCase):
    def setUp(self):
        self.g = Game(10)
        self.g.key('space')

    def test_intro(self):
        g = self.g
        for _ in range(5*FPS):
            self.assertTrue(g.targets[0].has(g.x, g.y))
            self.assertTrue(g.storm.spray)
            g.tick()
        g.key('space')
        self.assertEqual(g.hits, 1)

    def test_reload_cooldown_pause(self):
        g = self.g
        for _ in range(MAG):
            g.key(('click', 0, 0))
            g.key('space')
            advance(g, 10)
        self.assertEqual((g.shots, g.hits, g.ammo), (MAG, 0, 0))
        g.key('pause')
        clock = g.clock
        advance(g, 50)
        self.assertEqual(g.clock, clock)
        g.key('pause')
        advance(g, g.reload)
        self.assertEqual(g.ammo, MAG)
        g.key(('click', 60, 30))
        self.assertEqual(g.hits, 1)
        g.key('r')
        advance(g, 45)
        self.assertEqual(g.ammo, MAG)

    def test_twins_overlap_one_per_shot(self):
        g = self.g
        g.enter(3)
        g.key('space')
        self.assertEqual((g.hp, len(g.targets)), (1, 1))
        advance(g, 12)
        b = g.targets[0]
        g.key(('click', round(b.x), round(b.y)))
        self.assertEqual((g.kills, g.mode), (2, 'clear'))

    def test_titan_requires_two_live_shots(self):
        g = self.g
        g.enter(4)
        advance(g, 36)
        self.assertEqual(g.mode, 'flash')
        normal = draw(g, 80, 24)
        g.key('f')
        reduced = draw(g, 80, 24)
        peak = lambda c: max(max(row) for row in c.p[4:-4])
        self.assertLess(peak(reduced), peak(normal))
        for _ in range(9):
            self.assertEqual(g.mode, 'flash')
            g.key('space')
            g.tick()
        self.assertEqual((g.mode, g.shots), ('play', 0))
        advance(g, 50)
        first = g.targets[0]
        g.key(('click', round(first.x), round(first.y)))
        self.assertEqual(g.mode, 'shift')
        advance(g, 60)
        second = g.targets[0]
        self.assertLess((first.x-60)*(second.x-60), 0)
        g.key(('click', round(second.x), round(second.y)))
        advance(g, 27)
        self.assertEqual(g.mode, 'won')

    def test_unattended_and_retry(self):
        g = self.g
        advance(g, FPS*36)
        self.assertEqual((g.mode, g.lives), ('lost', 0))
        g.key('space')
        self.assertEqual((g.mode, g.lives, g.ammo), ('play', 3, MAG))

    def test_demo_replay(self):
        g = self.g
        demo = Game(10)
        demo.key('v')
        dispatch = demo.key

        def relay(key, pilot=False):
            self.assertTrue(pilot)
            g.key(key)
            dispatch(key, pilot)

        demo.key = relay
        for _ in range(FPS*40):
            demo.tick()
            g.tick()
            if g.mode == 'won':
                break
        self.assertEqual((g.mode, g.hits, g.kills), ('won', 9, 6))
        self.assertGreater(g.shots, g.hits)
        self.assertEqual(g.clock, demo.clock)
        self.assertEqual(g.storm.drops, demo.storm.drops)


class Interface(unittest.TestCase):
    def test_inputs(self):
        parser = Input()
        parse = lambda s, t=0: parser.parse(s, t, (80, 24))
        self.assertEqual(parse(b'\x1b['), [])
        self.assertEqual(parse(b'C\x1bOA\x1b[<0;41;'), ['right', 'up'])
        self.assertEqual(parse(b'13M\x1b[<0;41;13m'), [('click', 60, 31)])
        self.assertEqual(parse(b'\x1b[<0;1;1M'), [])
        self.assertEqual(parse(b'\x1b'), [])
        self.assertEqual(parse(b'', .08), ['pause'])

    def test_fit_colors_and_width(self):
        game = Game(0)
        screen = Screen(True)
        self.assertIn(b'80x24', screen.render(game, (45, 16)))
        self.assertEqual(color(0, False), '5;16m')
        for size in ((80, 24), (81, 25), (120, 36), (144, 44)):
            self.assertIn(b'48;2;0;0;0m', screen.render(game, size))
            self.assertEqual(screen.render(game, size), b'')
            for mode in ('title', 'play', 'flash', 'lost', 'won'):
                game.mode = mode
                for row in draw(game, *size).cells():
                    self.assertEqual(sum(width(cell[0]) for cell in row if cell), size[0])


if __name__ == '__main__':
    unittest.main()
