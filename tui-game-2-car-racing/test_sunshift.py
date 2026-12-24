"""Exercise the race independently of the rendering frame rate and terminal."""
from pathlib import Path
import tempfile
import unittest

from art import width
from race import Car, LANE, LENGTHS, MERGE_TIME, OIL, Race, Records, SIGNAL_TIME
from sunshift import Display, Game, Keyboard


class DrivingTests(unittest.TestCase):
    def setUp(self):
        self.r = Race()
        self.r.spawn_at = 10000

    def test_steering_taps_and_curves(self):
        r = self.r
        r.key('right')
        r.update(.7)
        self.assertAlmostEqual(r.x, .34)
        r.key('left')
        for _ in range(21):
            r.update(.033)
        self.assertAlmostEqual(r.x, 0)
        r.distance = 240
        r.speed = 190
        r.update(.5)
        self.assertLess(r.x, -.1)

    def test_cruise_gas_boost_brake(self):
        r = self.r
        r.update(5)
        self.assertEqual(r.speed, 190)
        r.key('up')
        r.update(1)
        self.assertEqual(r.speed, 224)
        r.key('space')
        r.update(.6)
        self.assertEqual((r.speed, r.nitro), (290, 0))
        r.key('down')
        r.update(.4)
        self.assertFalse(r.boost)
        self.assertLess(r.speed, 210)
        r.key('space')
        self.assertFalse(r.boost)

    def test_going_off_road_cancels_boost(self):
        r = self.r
        r.speed = 190
        r.x = .9
        r.key('space')
        r.key('right')
        r.update(1)
        self.assertTrue(r.offroad)
        self.assertEqual((r.speed, r.boost), (88, 0))

    def test_collision_once_even_on_slow_frame(self):
        r = self.r
        r.key('space')
        r.speed = 290
        r.cars = [Car(9, 0, 80, 2)]
        r.update(.4)
        self.assertEqual((r.hits, r.passes, r.boost), (1, 0, 0))
        self.assertLess(r.speed, 150)
        self.assertFalse(r.cars)
        r.nitro = 100
        r.key('space')
        self.assertEqual(r.nitro, 100)
        self.assertFalse(r.boost)

    def test_blink_then_move_one_lane_in_both_directions(self):
        for side in (-1, 1):
            car = Car(78, 0, 90, 1, direction=side)
            car.change_lane(SIGNAL_TIME, 190, [car])
            self.assertEqual((car.signal, car.x), (side, 0))
            car.change_lane(MERGE_TIME/2, 190, [car])
            self.assertAlmostEqual(car.x, side*LANE/2)
            car.change_lane(MERGE_TIME/2+.01, 190, [car])
            self.assertEqual((car.signal, car.x), (0, side*LANE))

    def test_no_merge_into_occupied_lane_or_close_player(self):
        car = Car(75, -LANE, 90, 1, direction=1)
        car.change_lane(.1, 190, [car, Car(79, 0, 88, 2)])
        self.assertFalse(car.signal)
        self.assertEqual(car.x, -LANE)
        car = Car(75, LANE, 90, 1, direction=-1)
        car.change_lane(.2, 190, [car])
        self.assertEqual(car.signal, -1)
        car.gap = 58
        car.change_lane(.2, 290, [car])
        self.assertEqual((car.signal, car.direction, car.x), (0, 0, LANE))

    def test_collision_uses_new_lane(self):
        r = self.r
        r.speed = 190
        r.cars = [Car(80, LANE, 90, 1, direction=-1)]
        r.update(3)
        self.assertEqual((r.hits, r.passes), (1, 0))

    def test_oil_cancels_boost_and_grip_recovers(self):
        r = self.r
        r.distance = OIL[r.road][0][0] - 2
        r.speed = 224
        r.key('space')
        r.update(.12)
        self.assertTrue(r.skid)
        self.assertFalse(r.boost)
        self.assertLess(r.speed, 170)
        r.nitro = 100
        r.key('space')
        self.assertFalse(r.boost)
        before = r.x
        r.key('right')
        r.update(.2)
        self.assertLess(r.x-before, .15)
        r.update(1)
        self.assertEqual((r.skid, r.spills), (0, 1))
        r.key('space')
        self.assertTrue(r.boost)

    def test_oil_warning_and_clean_pass(self):
        r = self.r
        r.distance = OIL[r.road][0][0] - 116
        self.assertIsNone(r.slick)
        r.distance += 2
        self.assertEqual(r.slick, (114, 0))
        r.distance += 110
        r.x = LANE
        r.speed = 190
        r.update(.2)
        self.assertIsNone(r.slick)
        self.assertEqual((r.spills, r.speed), (0, 190))

    def test_overtake_and_close_pass_recharge(self):
        r = self.r
        r.speed = 190
        r.nitro = 0
        r.cars = [Car(3, -.5, 80, 1), Car(20, .65, 80, 2)]
        r.update(.3)
        self.assertEqual((r.passes, r.points, r.nitro), (1, 500, 50))
        r.update(1)
        self.assertEqual((r.passes, r.points, r.nitro), (2, 750, 84))

    def test_both_forks_and_extra_time(self):
        for x, road in ((-.3, '붉은 협곡'), (.3, '네온 항구')):
            r = Race()
            r.speed = 190
            r.x = x
            r.distance = LENGTHS[0] - 2
            self.assertTrue(r.fork)
            r.time = .1
            r.update(.2)
            self.assertEqual((r.road, r.stage), (road, 1))
            self.assertAlmostEqual(r.time, 29.9)
            r.distance = sum(LENGTHS[:2]) - 2
            r.update(.2)
            self.assertEqual((r.road, r.stage), ("새벽 대교", 2))
            self.assertAlmostEqual(r.time, 60.7)

    def test_deadline_before_gate(self):
        r = self.r
        r.distance = LENGTHS[0] - 1
        r.speed = 190
        r.time = .001
        r.update(.25)
        self.assertTrue(r.done)
        self.assertEqual(r.stage, 0)
        self.assertFalse(r.won)


class GameTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'sunshift' / 'records.json'
        self.game = Game(Records(self.path))

    def test_timed_race_with_ordinary_keys(self):
        g = self.game
        g.key('space')
        g.update(2)
        r = g.race
        for i in range(1000):
            if i % 15 == 0:
                g.key('up')
            if not r.steer_time:
                target = 0
                for car in r.cars:
                    if not car.passed and 0 <= car.gap < 60 and car.x == 0:
                        target = -.65 if r.curve() > 0 else .65
                if abs(r.x-target) > .2:
                    g.key('left' if r.x > target else 'right')
            g.update(.1)
            if g.mode == 'results':
                break
        self.assertEqual(g.mode, 'results')
        self.assertTrue(r.won)
        self.assertEqual(r.distance, 4600)
        self.assertGreater(r.passes, 10)
        self.assertEqual(Records(self.path).best, r.score)
        g.key('space')
        self.assertEqual(g.race.score, 0)
        self.assertEqual(g.mode, 'play')

    def test_free_drive_pause_and_menu(self):
        g = self.game
        g.key('f')
        g.update(1)
        self.assertEqual(g.race.elapsed, 0)
        g.key('p')
        g.update(9)
        self.assertEqual(g.countdown, 1)
        g.key('esc')
        g.update(4)
        self.assertAlmostEqual(g.race.elapsed, 3)
        g.key('p')
        g.key('r')
        self.assertTrue(g.race.free)
        g.update(240)
        self.assertTrue(g.race.won)
        self.assertEqual(g.mode, 'results')
        self.assertFalse(self.path.exists())
        g.key('m')
        self.assertEqual(g.mode, 'menu')

    def test_simultaneous_warnings_and_pause_at_minimum_size(self):
        g = self.game
        g.key('f')
        g.update(2)
        r = g.race
        r.distance = OIL[r.road][0][0] - 30
        r.speed = 190
        car = Car(75, LANE, 90, 1, direction=-1)
        r.cars = [car]
        g.update(.1)
        row = list(g.draw(72,24).cells())[3]
        line = ''.join(cell[0] for cell in row if cell)
        self.assertEqual(width(line), 72)
        self.assertIn('앞차 이동 <<<', line)
        self.assertIn('기름 중앙', line)
        g.key('p')
        snapshot = car.change_time, r.slick
        g.update(1)
        self.assertEqual(snapshot, (car.change_time, r.slick))
        g.key('p')
        g.update(.6)
        self.assertEqual(r.spills, 1)

    def test_record_errors(self):
        self.path.parent.mkdir()
        for value in ['{"best":true}', 'null', '{}', '[]', 'bad']:
            self.path.write_text(value)
            self.assertEqual(Records(self.path).best, 0)
        records = Records(self.path)
        records.record(500)
        records.record(100)
        self.assertEqual(Records(self.path).best, 500)
        records = Records(self.path / 'invalid')
        records.record(10)
        self.assertTrue(records.error)

    def test_keyboard(self):
        k = Keyboard()
        self.assertEqual(k.decode(b'\x1b[', 0), [])
        self.assertEqual(k.decode(b'D\x1bOC\x1b[A\x1b[B', .02), ['left','right','up','down'])
        self.assertEqual(k.decode(b'WaSd ', 1), ['up','left','down','right','space'])
        self.assertEqual(k.decode(b'\x1b', 2), [])
        self.assertEqual(k.decode(b'', 2.07), ['esc'])

    def test_render_and_resize(self):
        d = Display()
        g = self.game
        for key in ('', 'space', 'p', 'p'):
            g.key(key)
            if key == 'p' and g.mode == 'play':
                g.update(45)
                self.assertEqual(g.mode, 'results')
            for w,h in ((72,24), (99,31), (144,24), (144,48)):
                d.rgb = w != 72
                for line in g.draw(w,h).cells():
                    self.assertEqual(sum(width(cell[0]) for cell in line if cell), w)
                self.assertIn('48;2;' if d.rgb else '48;5;', d.frame(g,w,h))
                self.assertEqual(d.frame(g,w,h), '')
        self.assertIn('Resize', d.frame(g,60,20))


if __name__ == '__main__':
    unittest.main()
