"""Run from the game directory with python3 -m unittest -v."""
import unittest

from duel import Duel, LIFE, SHEATHE, PACK_X
from playcheck import Terminal
from shadow_blade import Input, Screen
from stage import Game, signal


def until(g,state,seconds=6):
    for _ in range(int(120*seconds)):
        if g.state==state:
            return
        g.update(1/120)
    raise AssertionError((g.state,state))


def guard(g):
    until(g,'flash')
    g.update(.18)
    g.key('space')


class Combat(unittest.TestCase):
    def test_first_contact_and_buffer(self):
        g = Duel()
        g.update(1.01)
        self.assertEqual(g.state,'wind')
        g.update(.09)
        self.assertIn('지금 SPACE',signal(g)[0])
        g.update(.68)
        g.key('space')
        self.assertTrue(g.can_cut)
        self.assertEqual((g.focus,g.hp),(1,3))
        t = g.weather
        g.key('j')
        g.update(.08)
        self.assertEqual(g.weather,t)
        self.assertEqual(g.state,'open')
        g.update(.06)
        self.assertEqual((g.state,g.hp),('cut',2))
        g.update(.4)
        self.assertGreater(g.x,g.foe)
        self.assertLess(g.t,5)

    def test_timing_and_missed_counter(self):
        for key,word in [(True,'이른'),(False,'늦었')]:
            g = Duel()
            g.update(1.01)
            if key:
                g.key('space')
                g.update(.12)
                g.key('space')
            until(g,'hurt')
            self.assertEqual(g.life,LIFE-1)
            self.assertIn(word,g.reason)
        g = Duel()
        guard(g)
        until(g,'miss')
        g.key('j')
        self.assertEqual(g.hp,3)
        self.assertIn('놓쳤',signal(g)[0])

    def test_autorepeat_cannot_win(self):
        g = Duel()
        for _ in range(430):
            for k in ('space','j','x','f'):
                g.key(k)
            g.update(.075)
        self.assertNotEqual(g.result,'won')
        self.assertEqual(g.parries,0)

    def test_triple_needs_all_three_parries(self):
        g = Duel()
        g.stage(3)
        g.serial = 1
        g.prepare()
        for _ in range(2):
            guard(g)
            g.key('j')
            self.assertFalse(g.can_cut)
            self.assertEqual(g.hp,5)
        guard(g)
        self.assertTrue(g.can_special)
        g.key('f')
        until(g,'film')
        until(g,'wind')
        self.assertEqual(g.hp,3)
        self.assertEqual(g.focus,0)

    def test_direction_dash_and_charge(self):
        for step in ('walk','dash','fail'):
            g = Duel()
            g.stage(3)
            until(g,'rush')
            if step=='walk':
                g.key('a')
                g.update(.18)
                g.key('a')
            if step=='dash':
                g.update(.31)
                g.key('x')
                self.assertGreater(g.cool,0)
            if step=='fail':
                g.key('space')
            g.update(.55)
            self.assertEqual(g.life,LIFE-(step=='fail'))
            if step=='fail':
                self.assertIn('돌진은 패링 불가',g.reason)
            else:
                self.assertEqual(g.dodges,1)

    def test_pack_requires_player_and_recovers_after_miss(self):
        g = Duel()
        for _ in range(3):
            guard(g)
            g.key('j')
        until(g,'enter')
        g.update(.74)
        self.assertEqual(g.level,1)
        self.assertTrue(g.can_special)
        until(g,'hurt')
        self.assertIn('일섬',g.reason)
        self.assertEqual((g.focus,g.chain,g.hp),(0,0,5))
        for _ in range(3):
            guard(g)
        g.key('f')
        until(g,'film')
        self.assertEqual(g.focus,0)
        until(g,'enter')
        self.assertEqual(g.level,2)

    def test_frozen_rain_red_line_sheathing_and_fall(self):
        a = Game()
        a.start()
        g = a.g
        g.stage(1)
        g.focus = 3
        g.update(.7)
        g.key('f')
        start = g.weather
        g.update(.17)
        first = a.draw(120,36)
        g.update(.2)
        self.assertEqual(first.p,a.draw(120,36).p)
        self.assertTrue(all((v>>16)==(v>>8&255)==(v&255) for row in first.p for v in row))
        g.update(.5)
        self.assertGreaterEqual(sum(row.count(0xff002b) for row in a.draw(120,36).p),114)
        g.update(SHEATHE-g.age-.02)
        self.assertEqual((g.hp,g.weather),(5,start))
        still = a.draw(120,36)
        self.assertFalse(any(0xff002b in row for row in still.p))
        g.update(.05)
        self.assertEqual(g.hp,0)
        self.assertGreater(g.weather,start)
        self.assertTrue(all(any(abs(p.x-x)<1 for p in g.particles) for x in PACK_X))
        self.assertNotEqual(still.p,a.draw(120,36).p)

    def test_demo_and_replayed_keys_are_identical(self):
        bot,human = Duel(),Duel()
        stages = set()
        def relay(key):
            Duel.key(bot,key)
            human.key(key)
        bot.key = relay
        for _ in range(120*55):
            bot.update(1/120,True)
            human.update(1/120)
            stages.add(bot.level)
            self.assertEqual((bot.x,bot.life,bot.hp,bot.state),(human.x,human.life,human.hp,human.state))
            if bot.result:
                break
        self.assertEqual(stages,{0,1,2,3})
        self.assertEqual((bot.result,human.result,bot.life),('won','won',LIFE))
        self.assertGreaterEqual(bot.specials,1)
        self.assertGreaterEqual(bot.dodges,1)


class Frontend(unittest.TestCase):
    def test_split_arrows_and_timeout(self):
        keys = Input()
        self.assertEqual(keys.decode(b'\x1b[',0),[])
        self.assertEqual(keys.decode(b'D\x1bOCJ fX',.01),['a','d','j','space','f','x'])
        self.assertEqual(keys.decode(b'\x1b',1),[])
        self.assertEqual(keys.decode(b'',1.05),['esc'])
        self.assertEqual(keys.decode(b'\x1b[5~q',2),['q'])

    def test_pause_death_and_restart(self):
        game = Game()
        game.key('space')
        game.key('esc')
        game.update(20)
        self.assertEqual(game.g.t,0)
        game.key('p')
        game.update(20)
        self.assertEqual(game.g.result,'lost')
        for key in ('space','r'):
            game.key(key)
            self.assertEqual((game.mode,game.g.life,game.g.t),('play',5,0))
            game.update(20)
        game.key('m')
        self.assertEqual(game.mode,'title')

    def test_sizes_and_color(self):
        g = Game()
        for rgb in (False,True):
            screen = Screen(rgb)
            self.assertIn('80x24',screen.frame(g,79,36))
            for size in [(80,24),(120,36),(200,60)]:
                text = screen.frame(g,*size)
                self.assertIn('38;2;' if rgb else '38;5;',text)
                self.assertIn('▀',text)
                self.assertEqual(screen.frame(g,*size),'')
            self.assertEqual((len(screen.old),len(screen.old[0])),(48,160))
        g.start(True)
        seen = set()
        for _ in range(900):
            g.update(.05)
            key = g.g.level,g.g.state
            if key in seen:
                continue
            seen.add(key)
            for w,h in ((80,24),(120,36),(160,48)):
                c = g.draw(w,h)
                self.assertTrue(all(len(row)==w for row in c.p))
                for (x,y),label in c.labels.items():
                    if label is None:
                        self.assertIsNotNone(c.labels.get((x-1,y)))
        self.assertIn((3,'clear'),seen)

    def test_actual_terminal_restored(self):
        t = Terminal()
        try:
            t.wait('80x24')
            t.resize(120,36)
            t.wait('결투 시작')
            t.key(b' ')
            t.wait('금빛 섬광')
            t.key(b'p')
            t.wait('일 시 정 지')
            t.quit()
        finally:
            t.close()


if __name__=='__main__':
    unittest.main()
