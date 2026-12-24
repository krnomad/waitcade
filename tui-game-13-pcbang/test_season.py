from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from art import width
from leaguecheck import run
from season import Season, save, resume
from ui import draw


class SeasonTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(temp.cleanup)
        folder = patch('season.SAVE_DIR',Path(temp.name))
        folder.start()
        self.addCleanup(folder.stop)

    def test_save_cursor_pause_and_new_slot(self):
        g = Season(13)
        g.key('right')
        g.key('enter')
        for _ in range(31):
            g.tick()
        g.key('s')
        g.key('left')
        self.assertTrue(save(g))
        prior = g.path.read_bytes()
        other = resume()
        self.assertTrue(other.paused)
        other.tick()
        other.key('p')
        for attr in ('t','bill','preview','future','queue','visits'):
            self.assertEqual(getattr(g,attr),getattr(other,attr))
        new = Season(3)
        self.assertTrue(save(new))
        self.assertNotEqual(new.path,g.path)
        self.assertEqual(g.path.read_bytes(),prior)

    def test_loss_retry_debt_and_loan(self):
        g = Season(41)
        for day in range(1,21):
            self.assertEqual(g.day,day)
            self.assertTrue(g.wait_start)
            self.assertEqual(g.capacity,7 if day in (10,15,20) else 4)
            if day in (5,20):
                before = g.cash
                g.key('enter')
                while g.mode=='play':
                    g.tick()
                self.assertEqual(g.mode,'retry')
                draw(g,80,24)
                self.assertTrue(save(g))
                g = resume()
                g.key('r')
                self.assertEqual((g.cash,g.t,len(g.history)),(before,0,day-1))
            g.key('enter')
            while g.mode=='play':
                if g.selected and g.selected.kind=='대회' and g.required:
                    self.assertTrue(g.preview)
                    g.key('enter')
                g.tick()
            if day<20:
                self.assertEqual(g.mode,'shop')
                if day==4:
                    self.assertLess(g.cash,0)
                g.key('enter')
        self.assertEqual(g.mode,'result')
        self.assertEqual(g.spent,0)

    def test_broadcast_and_contract(self):
        g = Season(13)
        g.day = 15
        g.open()
        g.key('enter')
        g.key('b')
        g.key('b')
        self.assertEqual(g.fans,2)
        for _ in range(600):
            g.tick()
        g.cash = 15000
        g.key('f')
        self.assertEqual(g.cash,0)
        g.key('f')
        self.assertEqual(g.cash,15000)
        g.key('f')
        g.key('right')
        g.key('enter')
        self.assertEqual((g.goal[2],g.reward,g.plan),(12,40000,1))

    def test_complete_and_render(self):
        def inspect(g):
            if g.mode=='play' and g.t not in (0,200,450,550):
                return
            for w,h in ((80,24),(120,36)):
                for row in draw(g,w,h).cells():
                    self.assertEqual(sum(width(cell[0]) for cell in row if cell),w)
        for expert in (False,True):
            g,times = run(13,expert,inspect)
            self.assertEqual((g.mode,len(g.history),g.matches),('result',20,2))
            self.assertEqual(g.total+g.bonus,g.cash+g.spent)
            self.assertTrue(900<=sum(times)<=1200)
            self.assertTrue(save(g))
            restored = resume()
            for attr in ('history','cash','spent','stars','fans','premium','mode'):
                self.assertEqual(getattr(restored,attr),getattr(g,attr))
            if expert:
                self.assertEqual(len(g.premium),8)
                self.assertTrue(g.auto and g.staff and g.kitchen)
                self.assertGreater(g.final_fans,0)
                self.assertGreater(g.spent,46000+52000+sum(48000+26000*i for i in range(8))
                                   +64000+58000+82000+8*15000)
