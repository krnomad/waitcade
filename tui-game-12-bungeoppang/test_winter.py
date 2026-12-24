from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pixels import Canvas, width
from screens import draw
from season_check import play, action
from stall import Cake, Order
from winter import Winter, save, restore, counts, ITEMS


class Season(unittest.TestCase):
    def test_campaign(self):
        for expert in (False,True):
            for seed in (0,7,19):
                g,stats = play(seed,expert)
                self.assertTrue(g.won)
                self.assertEqual(g.mode,"result")
                self.assertEqual(len(stats),20)
                self.assertTrue(900<=sum(row[0] for row in stats)<=1200)
                self.assertEqual(sum(b.spent for b in g.books),sum(ITEMS[i][1] for i in g.gear))
                self.assertEqual(g.best,0)

    def test_mid_shift(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"save.json"
            g = Winter(4,123)
            g.key("1")
            g.step(1)
            g.key("1")
            g.key("2")
            g.step(.5)
            save(g,path)
            h = restore(path,123)
            h.step(50)
            self.assertEqual(h.t,g.t)
            self.assertEqual(h.pans,g.pans)
            h.key("p")
            while g.mode=="open":
                key = action(g,True)
                for game in (g,h):
                    if key:
                        game.key(key)
                    game.step(.2)
            self.assertEqual(h.books,g.books)
            self.assertEqual(h.best,123)
            h.key("1")
            h.key("2")
            self.assertEqual(h.gear,{0})
            save(h,path)
            h = restore(path)
            self.assertEqual(h.gear,{0})
            h.key(" ")
            self.assertEqual(len(h.pans),4)

    def test_final_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"final.json"
            def visit(g):
                if g.day==19:
                    save(g,path)
            play(8,True,visit)
            g = restore(path)
            g.key("d")
            g.key(" ")
            cash,stamps = g.cash,g.stamps
            original = g.future[:]
            self.assertEqual(counts(g.booking),(5,5))
            while g.t<33:
                key = action(g,True)
                if key:
                    g.key(key)
                g.step(.2)
            self.assertGreaterEqual(g.book.fans,g.quota)
            g.step(60)
            self.assertEqual(g.mode,"retry")
            save(g,path)
            g = restore(path)
            g.key("r")
            self.assertEqual((g.cash,g.stamps,g.plan),(cash,stamps,2))
            self.assertEqual(g.future[-1].at,original[-1].at)
            while g.mode=="open":
                key = action(g,True)
                if key:
                    g.key(key)
                g.step(.2)
            self.assertTrue(g.won)
            save(g,path)
            self.assertTrue(restore(path).won)

    def test_burn_and_retry(self):
        g = Winter(2)
        g.key("1")
        g.step(6)
        g.key("1")
        self.assertEqual(g.book.waste,1)
        g.step(54)
        self.assertEqual(g.mode,"retry")
        g.key(" ")
        self.assertEqual((g.t,g.day,g.cash),(0,1,0))

    def test_mixed_booking(self):
        g = Winter(9)
        o = Order(0,10,0,3,6,True,other=1)
        g.queue = [o]
        g.stock = [Cake(1,0,False), Cake(1,0,False), Cake(0,0,False,quality=0)]
        g.assign()
        self.assertEqual(counts(o),(2,0))
        self.assertEqual((g.book.waste,len(g.stock)),(1,1))
        g.stock.extend([Cake(0,0,False),Cake(0,0,False)])
        g.assign()
        self.assertTrue(g.festival)
        self.assertEqual(g.book.fans,1)
        self.assertEqual(g.stock[0].flavor,1)

    def test_weather_and_plans(self):
        g = Winter(5)
        for _ in range(7):
            g.start_day()
        cake = Cake(0,0,False)
        order = g.queue[0]
        g.plan = 1
        self.assertAlmostEqual(g.limits(cake)[-1],2.65)
        self.assertEqual(g.bonus(order,cake,True,True,False),250)
        g.gear.update((3,8,9))
        self.assertAlmostEqual(g.limits(cake)[-1],3.15)
        g.plan = 2
        self.assertEqual(g.orders()[0].end,order.end+2)
        self.assertEqual(g.bonus(order,cake,True,True,False),50)
        self.assertEqual(g.bonus(order,cake,True,True,True),0)

    def test_layout(self):
        original = Canvas.text
        def checked(canvas,x,row,s,*args):
            self.assertTrue(0<=x and x+width(s)<=canvas.w,(x,row,s))
            self.assertTrue(0<=row<canvas.h)
            original(canvas,x,row,s,*args)
        def frame(g):
            for w,h in ((80,24),(120,36)):
                for line in draw(g,w,h).rows():
                    self.assertEqual(width("".join(cell[0] for cell in line if cell)),w)
        with patch.object(Canvas,"text",checked):
            play(1,False,frame)
            g = Winter(1)
            for day in range(1,21):
                if day>1:
                    g.start_day()
                frame(g)
                g.step(g.booking.at+2)
                frame(g)
                g.key("p")
                frame(g)
                g.key("p")
                g.step(60)
                frame(g)
