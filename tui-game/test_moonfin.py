import tempfile
import unittest
from pathlib import Path

from moonfin import Display, Game, Keyboard
from ocean import Fish, Logbook, Trip
from art import width


class GameTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test" / "log.json"
        self.book = Logbook(self.path)
        self.game = Game(self.book)
        self.trip = Trip(self.book, seed=91)

    def test_first_cast(self):
        self.trip.cast()
        self.trip.update(.6)
        self.assertEqual(self.trip.score, 10)
        self.assertEqual(self.trip.new, {0})
        self.assertEqual(Logbook(self.path).counts[0], 1)
        self.trip.finish()
        self.assertEqual(Logbook(self.path).best, 10)

    def test_streak_cap_fever_and_miss(self):
        g = self.trip
        for _ in range(6):
            g.school = [Fish(0, g.x, 0)]
            g.cast()
            g.update(.6)
        self.assertEqual(g.score, 200)
        g.elapsed = 46
        g.school = [Fish(0, g.x, 0)]
        g.cast()
        g.update(.6)
        self.assertEqual(g.score, 300)
        g.school = []
        g.cast()
        g.update(2.1)
        self.assertEqual(g.streak, 0)
        self.assertEqual(g.longest, 7)
        self.assertEqual(g.motion, 0)

    def test_reel_early(self):
        self.trip.cast()
        self.trip.update(.1)
        self.trip.cast()
        self.trip.update(.2)
        self.assertEqual(self.trip.motion, 0)
        self.assertEqual(self.trip.score, 0)

    def test_last_cast_counts(self):
        g = self.trip
        g.elapsed = 59.9
        g.cast()
        g.update(.15)
        self.assertFalse(g.done)
        g.update(.5)
        self.assertTrue(g.done)
        self.assertEqual(Logbook(self.path).best, 20)

    def test_full_round_and_replay(self):
        g = self.game
        g.key('space')
        for i in range(620):
            if g.mode == 'play' and not g.trip.motion:
                g.key('space')
            g.update(.1)
        self.assertEqual(g.mode, 'results')
        self.assertGreater(g.trip.score, 0)
        self.assertEqual(g.trip.score, Logbook(self.path).best)
        self.assertEqual(g.trip.haul, Logbook(self.path).counts)
        g.key('space')
        self.assertEqual(g.trip.score, 0)
        self.assertEqual(g.mode, 'play')

    def test_calm_guide_and_pause(self):
        g = self.game
        g.key('f')
        g.key('space')
        g.update(70)
        self.assertEqual(g.mode, 'play')
        self.assertFalse(g.trip.fever)
        for key in ['p', 'b', 'left', 'b']:
            g.key(key)
            g.update(3)
        self.assertEqual(g.selected, 8)
        self.assertEqual(g.trip.elapsed, 70)
        g.key('m')
        self.assertEqual(g.mode, 'results')
        self.assertEqual(Logbook(self.path).best, 0)
        self.assertEqual(Logbook(self.path).found, 1)

    def test_broken_save(self):
        self.path.parent.mkdir()
        self.path.write_text('{"counts": [false], "best": 3}')
        self.assertEqual(Logbook(self.path).best, 0)
        book = Logbook(self.path / "not-a-directory")
        book.save()
        self.assertTrue(book.error)

    def test_arrow_sequences(self):
        k = Keyboard()
        self.assertEqual(k.decode(b'\x1b[', 0), [])
        self.assertEqual(k.decode(b'Ca D', .02), ['right', 'left', 'space', 'right'])
        self.assertEqual(k.decode(b'\x1b', .03), [])
        self.assertEqual(k.decode(b'', .10), ['esc'])

    def test_render_and_resize(self):
        d = Display()
        d.rgb = False
        for key in ['', 'space', 'p', 'b', 'b', 'm']:
            self.game.key(key)
            for w, h in [(72,24), (99,31), (144,48)]:
                c = self.game.draw(w,h)
                for row in c.cells():
                    self.assertEqual(sum(width(cell[0]) for cell in row if cell), w)
                self.assertIn('48;5;', d.frame(self.game,w,h))
                self.assertEqual(d.frame(self.game,w,h), '')
        self.assertIn('Resize', d.frame(self.game, 60, 20))


if __name__ == '__main__':
    unittest.main()
