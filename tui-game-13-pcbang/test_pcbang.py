import os
from pathlib import Path
import pty
import subprocess
import tempfile
import termios
import time
import unittest

from art import width
from club import BOOK, CLOSE, Club, Party, Visit, seat_range
from pcbang import Display, Keys, read_best, save_best
from playcheck import Terminal
from simulate import pilot, run
from ui import draw

ROOT = Path(__file__).resolve().parent


def advance(game, ticks):
    for _ in range(ticks):
        game.tick()


def party(n):
    return Party(0,'대회' if n==6 else '친구' if n>1 else '단골',n,140,90,1,2)


class Placement(unittest.TestCase):
    def test_first_trade_and_no_double_bill(self):
        g = Club()
        advance(g,500)
        self.assertEqual(g.t,0)
        self.assertEqual(g.preview,(0,))
        before = draw(g,120,36).pixels[22][9]
        g.key('enter')
        self.assertNotEqual(draw(g,120,36).pixels[22][9],before)
        g.key('enter')
        self.assertEqual((g.bill.fees,g.bill.power,g.bill.people),(1200,150,1))
        advance(g,24)
        g.key('s')
        self.assertEqual(g.bill.food,0)
        g.tick()
        g.key('s')
        g.key('s')
        self.assertEqual(g.bill.food,800)

    def test_spare_three(self):
        for take in [False,True]:
            g = Club()
            g.key('enter')
            advance(g,30)
            self.assertEqual(g.at_risk().count,3)
            if take:
                g.key('enter')
            advance(g,30)
            if not take:
                g.key('down')
            self.assertEqual(g.selected.count,3)
            self.assertEqual(g.preview,() if take else (1,2,3))
            g.key('enter')
            advance(g,70)
            self.assertEqual(g.bill.fees,2400 if take else 6600)
            self.assertEqual(g.bill.lost,3 if take else 1)

    def test_runs_and_boundaries(self):
        g = Club()
        g.capacity = 8
        self.assertEqual(g.options(party(3)),[(0,1,2),(1,2,3),(4,5,6),(5,6,7)])
        self.assertEqual(len(g.options(party(6))),4)
        g.visits = [Visit(party(3),(0,1,2),0,50),Visit(party(3),(5,6,7),0,50)]
        self.assertEqual(g.options(party(2)),[])
        self.assertEqual(g.options(party(6)),[])
        self.assertEqual(seat_range((1,2,3,4,5,6)),'A2~4 B1~3')

    def test_selection_stays_when_someone_leaves(self):
        g = Club()
        g.key('right')
        g.key('enter')
        advance(g,30)
        g.key('left')
        self.assertEqual(g.preview,(3,))
        g.visits[0].end = 31
        g.tick()
        self.assertEqual(g.preview,(3,))

    def test_booking_warning_follows_cursor(self):
        g = Club()
        g.capacity = 7
        g.queue = [party(1)]
        g.future = [party(6)]
        self.assertIsNone(g.at_risk())  # A1 leaves A2 through A4
        g.key('right')
        self.assertEqual(g.at_risk().count,6)
        g.key('left')
        self.assertIsNone(g.at_risk())

    def test_premium(self):
        g = Club()
        g.queue = [Party(0,'고사양',1,70,40,1,1)]
        self.assertFalse(g.preview)
        g.premium = [3]
        self.assertEqual(g.preview,(3,))
        g.key('enter')
        self.assertEqual((g.bill.fees,g.bill.power),(3700,250))

    def test_group_order_once(self):
        g = Club()
        g.auto = True
        g.queue = [party(3)]
        g.key('enter')
        advance(g,100)
        self.assertEqual(g.bill.food,800)
        self.assertFalse(g.orders)


class Business(unittest.TestCase):
    def test_close_pause_and_invest(self):
        g = Club()
        g.key('enter')
        g.key('p')
        advance(g,20)
        self.assertEqual(g.t,0)
        g.key('p')
        advance(g,CLOSE)
        self.assertEqual((g.mode,g.cash),('shop',-2950))
        g.key('down')
        g.key('enter')
        self.assertEqual(g.capacity,4)
        self.assertIn('부족',g.note)
        g.cash = 19000
        g.key('p')
        g.key('enter')
        self.assertEqual(g.capacity,4)
        g.key('p')
        g.key('enter')
        self.assertEqual((g.capacity,g.cash,g.spent),(7,0,19000))
        advance(g,2000)
        self.assertEqual(g.mode,'shop')
        g.key('enter')
        self.assertEqual((g.day,g.bill.rent,g.t),(2,5500,0))

    def test_final_deadline(self):
        for capacity,delay,won in [(4,0,False),(7,69,True),(8,70,False)]:
            g = Club()
            g.day = 3
            g.capacity = capacity
            g.open()
            advance(g,BOOK+delay)
            g.key('enter')
            self.assertEqual(g.booked,won)
            if won:
                self.assertEqual((g.bill.fees,g.bill.people),(18000,6))
            advance(g,CLOSE-BOOK-delay)
            self.assertEqual(g.mode,'result')

    def test_strategies(self):
        self.assertTrue(run(13,'plan').booked)
        self.assertTrue(run(1,'slow').booked)
        self.assertFalse(run(13,'spam').booked)
        self.assertFalse(run(1,'rush').booked)

    def test_best(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as d:
            f = Path(d)/'.best'
            self.assertEqual(read_best(f),0)
            f.write_text('broken')
            self.assertEqual(read_best(f),0)
            self.assertTrue(save_best(f,34500))
            self.assertEqual(read_best(f),34500)
            self.assertFalse(save_best(Path(d)/'absent'/'record',99))


class Rendering(unittest.TestCase):
    def test_keyboard(self):
        k = Keys()
        self.assertEqual(list(k.feed(b'\x1b[')),[])
        self.assertEqual(list(k.feed(b'C\x1bOD\r SPq')),['right','left','enter','enter','s','p','q'])

    def test_color_modes(self):
        for mode,sequence in [('truecolor','38;2;'),('256','38;5;')]:
            d = Display(mode)
            self.assertIn(sequence,d.frame((80,24),Club(),0,False))

    def test_output_sizes(self):
        g = Club()
        while True:
            if g.age==0 or g.t==BOOK or g.t==100:
                for w,h in [(80,24),(81,25),(94,29),(105,33),(120,36),(80,36),(120,24)]:
                    c = draw(g,w,h)
                    for row in c.cells():
                        self.assertEqual(sum(width(cell[0]) for cell in row if cell),w)
            if g.mode=='result':
                break
            pilot(g)
            g.tick()
        self.assertTrue(g.booked)
        d = Display()
        self.assertIn('80x24',d.frame((37,10),g,0,False))
        self.assertIn('최종 결산',d.frame((120,36),g,0,False))

    def test_launcher_demo_pty(self):
        master,slave = pty.openpty()
        term = Terminal(master)
        term.resize(50,15)
        saved = termios.tcgetattr(slave)
        proc = subprocess.Popen([str(ROOT/'별밤 PC방.command'),'--demo'],
                                stdin=slave,stdout=slave,stderr=slave)
        try:
            term.wait('80x24')
            term.resize(80,24)
            term.wait('자동 시연')
            term.wait('이용료 1,200')
            term.send(b'q')
            deadline = time.monotonic()+3
            while not term.restore and time.monotonic()<deadline:
                term.read()
            self.assertTrue(term.restore)
            self.assertEqual(proc.wait(timeout=2),0)
            self.assertEqual(termios.tcgetattr(slave),saved)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            os.close(master)
            os.close(slave)


if __name__=='__main__':
    unittest.main()
