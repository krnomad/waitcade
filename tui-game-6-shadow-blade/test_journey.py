import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ink import Paper, width
from journeycheck import fight, replay
from playcheck import Terminal
from road import Journey, load, save, save_path, TOTAL
from stage import Game, signal


class JourneyTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir='.')
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ,SHADOW_BLADE_HOME=os.path.abspath(tmp.name))
        env.start()
        self.addCleanup(env.stop)

    def test_checkpoint_and_retry(self):
        game = Game()
        game.key('n')
        game.key('space')
        fight(game)
        self.assertEqual(load(),(1,-1))
        game = Game()
        game.key('c')
        game.key('space')
        game.key('p')
        game.update(30)
        self.assertEqual(game.g.elapsed,0)
        game.key('p')
        game.update(30)
        self.assertEqual(game.g.result,'lost')
        for k in ('space','r'):
            game.key(k)
            self.assertEqual((game.g.index,game.g.life,game.g.elapsed),(1,5,0))
        game.key('m')
        game.key('n')
        self.assertEqual(load(),(1,-1))
        game.key('m')
        game.key('space')
        self.assertNotIsInstance(game.g,Journey)

    def test_unlock_and_restore(self):
        self.assertTrue(save(9,0))
        game = Game()
        game.key('c')
        game.key('space')
        fight(game)
        game.key('d')
        self.assertEqual(load(),(10,1))
        game = Game()
        game.key('c')
        game.key('space')
        self.assertEqual(game.g.art,1)
        game.update(game.g.span+.01)
        self.assertEqual(game.g.state,'rush')
        self.assertAlmostEqual(game.g.span,.86)

    def test_arts_and_fast_seal_followup(self):
        g = Journey(30,2)
        g.focus = 2
        g.update(g.span+.01)
        g.key('space')
        self.assertEqual((g.life,g.focus),(4,2))
        g = Journey(30,5)
        g.life -= 1
        g.focus = 2
        g.update(g.span+.01)
        g.key('f')
        g.update(.22)
        self.assertEqual(g.state,'chase')
        g.key('f')
        self.assertEqual(g.state,'film')
        g.update(.8)
        self.assertEqual((g.life,g.hp),(g.maxlife,g.maxhp-2))
        self.assertEqual(Journey(35,6).focus,2)

    def test_invalid_save_preserved(self):
        for data in (b'{"player":123}',b'bad',b'\xff',b'[]'):
            save_path().write_bytes(data)
            game = Game()
            game.key('n')
            self.assertTrue(game.warning)
            self.assertEqual(save_path().read_bytes(),data)

    def test_fakes_footwork_and_flanks(self):
        g = Journey(5)
        g.update(g.span+.02)
        self.assertEqual(g.state,'fake')
        g.key('space')
        self.assertEqual(g.life,4)
        g = Journey(15)
        g.update(g.span+.02)
        self.assertEqual((g.life,g.state),(4,'hurt'))
        g = Journey(25)
        g.update(g.span+.02)
        self.assertEqual(g.state,'turn')
        old = g.other
        g.key('d' if g.arrow=='a' else 'a')
        self.assertEqual(g.state,'turn')
        g.key(g.arrow)
        self.assertEqual(g.foe,old)
        self.assertEqual(g.state,'link')

    def test_timing_and_render(self):
        seen = set()
        original = Paper.text
        def checked(c,x,y,s,*args):
            self.assertTrue(0<=x<=x+width(s)<=c.w,(s,x,c.w))
            self.assertTrue(0<=y<c.h//2)
            original(c,x,y,s,*args)

        def inspect(game):
            g = game.g
            sample = (game.mode,game.next) if game.mode=='camp' else (g.chapter,g.state,g.phase)
            if sample in seen:
                return
            seen.add(sample)
            for w,h in ((80,24),(120,36)):
                c = game.draw(w,h)
                self.assertTrue(all(len(row)==w for row in c.p))
                lines = [''.join(c.labels[x,y][0] for x in range(w) if c.labels.get((x,y)))
                         for y in range(h)]
                if game.mode=='camp':
                    self.assertIn('무명검 계승' if game.next==TOTAL else '결투 시작', ''.join(lines))
                elif g.state!='film':
                    self.assertIn(signal(g)[0],lines[-3])
                    self.assertIn(g.name,lines[0])
                    self.assertIn('P 정지',lines[-1])
        with patch.object(Paper,'text',checked):
            active,elapsed,_ = replay(observe=inspect)
        self.assertLess(900,active)
        self.assertLess(active,elapsed)
        self.assertLess(elapsed,1800)
        self.assertIn((7,'seal',2),seen)
        self.assertEqual(load()[0],TOTAL)
        game = Game()
        game.key('c')
        self.assertEqual(game.next,TOTAL)
        self.assertIsNone(game.record)

    def test_pty_journey(self):
        t = Terminal()
        try:
            t.wait('80x24')
            t.resize(80,24)
            t.wait('장편 검객 여정')
            t.key(b'n')
            t.wait('청죽문')
            t.key(b' ')
            t.wait('한 발로 집중')
            t.key(b'\x1b[C')
            t.wait('지금 SPACE')
            t.key(b' ')
            t.wait('J   반격')
            t.key(b'j')
            t.wait('반격 명중')
            t.key(b'p')
            t.wait('이 결투 재시작')
            t.resize(72,22)
            t.wait('80x24')
            t.resize(120,36)
            t.wait('이 결투 재시작')
            t.key(b'r')
            t.wait('길잡이 솔')
            t.wait('1/40')
            t.key(b'm')
            t.wait('이어하기')
            t.key(b'c')
            t.wait('청죽문')
            t.quit()
        finally:
            t.close()


if __name__=='__main__':
    unittest.main()
