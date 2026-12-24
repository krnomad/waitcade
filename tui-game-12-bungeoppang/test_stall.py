from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bungeoppang as app
from pixels import width
from screens import draw
from simulate import run, check
from stall import Game, Cake, Order, TIMES, DURATION, GOAL, schedule
import random


class Sales(unittest.TestCase):
    def setUp(self):
        self.g = Game(7)

    def bake(self, a=2, b=2, key="1"):
        g = self.g
        for dt in (0,a,b):
            g.step(dt)
            g.key(key)

    def test_first_sale(self):
        g = self.g
        g.step(100)
        self.assertEqual(g.t,0)
        self.bake(1,1,"2")
        self.assertEqual((g.t,g.fans,g.cash,g.book.tips),(2,1,850,300))
        self.assertGreater(g.faces[3][0],0)

    def test_grace(self):
        g = self.g
        g.key("1")
        g.step(.3)
        g.key("1")
        self.assertFalse(g.pans[0].side)
        g.step(2.1)
        g.key("1")
        g.step(2.4)
        g.key("1")
        self.assertEqual((g.cash,g.book.tips),(550,0))

    def test_underdone(self):
        g = self.g
        g.book.baked = 1
        self.bake(.5,2)
        self.assertEqual((g.fans,g.cash,g.book.poor),(0,-150,1))
        self.assertLess(g.faces[3][0],0)

    def test_burn(self):
        g = self.g
        g.key("1")
        g.step(5)
        self.assertEqual(g.stage(g.pans[0]),"burn")
        g.key("1")
        self.assertEqual((g.book.waste,g.cash),(1,-350))
        self.assertLess(g.faces[3][0],0)
        self.bake()
        self.assertEqual(g.fans,1)

    def test_both_sides(self):
        g = self.g
        self.bake(1,2.5)
        self.assertEqual(g.book.crisp,0)
        self.assertEqual(g.book.sales,800)

    def test_fifo_and_preparation(self):
        g = self.g
        g.future = []
        g.queue = [Order(0,10,1,1,0), Order(0,10,0,2,1), Order(0,10,0,1,2)]
        self.bake(1,1)
        self.assertEqual([o.need for o in g.queue],[1,1,1])
        g.flavor = 1
        self.bake()
        self.assertEqual([o.face for o in g.queue],[1,2])
        self.assertEqual(g.book.sales,1800)
        self.assertEqual(g.book.cost,600)

    def test_shelf(self):
        for age,price,fans in [(1,800,1),(4,400,0),(8,0,0)]:
            g = Game()
            g.mode = "open"
            g.future = [Order(age,age+8,0,1,2)]
            g.queue = []
            g.stock = [Cake(0,0,False)]
            g.step(age)
            self.assertEqual((g.book.sales,g.fans),(price,fans))
            self.assertEqual(g.book.waste,age==8)
            self.assertEqual(g.book.tips,400 if age==1 else 0)

    def test_festival_refuses_then_recovers(self):
        g = self.g
        g.queue = [Order(0,14,0,8,2,True)]
        g.stock = [Cake(0,0,False,1,0)]+[Cake(0,0,False) for _ in range(7)]
        g.assign()
        self.assertFalse(g.festival)
        self.assertEqual((g.book.waste,g.queue[0].need),(1,1))
        self.bake()
        self.assertTrue(g.festival)
        self.assertFalse(g.won)

    def test_investments(self):
        for i in range(3):
            g = Game(1)
            g.key("1")
            g.step(48)
            g.key(str(i+1))
            self.assertFalse(g.gear)
            g.book.sales = 20000
            g.key(str(i+1))
            g.key(str((i+1)%3+1))
            self.assertEqual(g.gear,{i})
            old = g.cash
            g.step(100)
            self.assertEqual(g.mode,"shop")
            g.key(" ")
            self.assertEqual(g.cash,old)
            self.assertEqual(len(g.pans),3+(i==0))
            self.assertEqual(g.shelf,(9,15) if i==2 else (4,8))
            g.key("1")
            g.key("f")
            self.assertEqual((g.pans[0].flavor,g.flavor),(1,0))
            g.step(4)
            self.assertEqual(g.stage(g.pans[0])=="burn",i!=1)

    def test_pause_and_restart(self):
        g = self.g
        g.key("1")
        for day in range(4):
            g.key("p")
            g.step(60)
            self.assertEqual(g.t,0)
            g.key("p")
            g.step(DURATION)
            check(g)
            if day<3:
                g.key(" ")
        self.assertFalse(g.won)
        self.assertEqual(g.mode,"result")
        g.key("r")
        self.assertEqual((g.mode,g.day,g.fans,g.cash),("ready",1,0,0))

    def test_score_file(self):
        with tempfile.TemporaryDirectory(dir=".") as d:
            with patch.object(app,"RECORD",Path(d)/".best"):
                app.RECORD.write_text("oops")
                self.assertEqual(app.read_best(),0)
                self.assertTrue(app.write_best(89100))
                app.write_best(5)
                self.assertEqual(app.read_best(),89100)

    def test_schedules(self):
        for seed in range(100):
            rng = random.Random(seed)
            for day in range(1,5):
                orders = schedule(day,rng)
                for o in orders:
                    self.assertGreaterEqual(o.end-o.at,6 if not o.group else 14)
                    self.assertLessEqual(o.end,DURATION)
                    self.assertLessEqual(o.flavor,int(day>1))
                    self.assertLessEqual(sum(a.at<=o.at<a.end for a in orders),4)
        self.assertEqual(sum(map(len,TIMES)),40)
        self.assertLess(GOAL,40)

    def test_demo_same_economy(self):
        for seed in range(5):
            g = Game(seed,True)
            for _ in range(210*24):
                g.step(1/24)
                if g.mode == "result":
                    break
            self.assertTrue(g.won)
            check(g)
            self.assertEqual(g.best,0)
            self.assertEqual(g.score,sum(b.profit for b in g.books)+500*g.fans+10000)
            g.key(" ")
            self.assertEqual(g.mode,"ready")
            self.assertFalse(g.demo)

    def test_difficulty(self):
        for seed in range(5):
            self.assertTrue(run(seed,"ahead").won)
            self.assertFalse(run(seed,"spam").won)


class Art(unittest.TestCase):
    def assert_frame(self,g):
        for w,h in ((80,24),(81,25),(99,30),(120,36),(132,40)):
            c = draw(g,w,h)
            lines = list(c.rows())
            self.assertEqual(len(lines),h)
            for line in lines:
                self.assertEqual(width("".join(cell[0] for cell in line if cell)),w)

    def test_scenes(self):
        g = Game(1)
        self.assert_frame(g)
        g.key("v")
        for i in range(205*10):
            g.step(.1)
            if i in (20,485,650,1130,1890,2030):
                self.assert_frame(g)
        g.key("p")
        self.assert_frame(g)

    def test_small_pane(self):
        d = app.Display()
        g = Game()
        self.assertIn("80x24",d.render(g,30,20))
        self.assertIn("첫 손님",d.render(g,80,24))
        self.assertIn("80x24",d.render(g,120,16))
        self.assertIn("첫 손님",d.render(g,120,36))


if __name__=="__main__":
    unittest.main()
