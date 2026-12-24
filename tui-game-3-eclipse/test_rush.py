"""Guardian-specific attacks, transitions and a full four-boss run."""
import unittest

from battle import Battle, HEALTH, LIVES, PULSE_WINDOW
from guardians import DRAGON, PHOENIX, TIGER, TORTOISE, ROSTER
from pixels import width
from screens import Game, signal


def labels(c):
    return '\n'.join(''.join(cell[0] for cell in row if cell) for row in c.cells())


class GuardianTests(unittest.TestCase):
    def test_solo_selection_guide_and_retry(self):
        game = Game()
        for boss in ROSTER:
            self.assertIn(boss.title, labels(game.draw(72, 24)))
            game.key('h')
            self.assertIn(boss.lesson, labels(game.draw(72, 24)))
            game.key('space')
            game.update(90)
            self.assertEqual(game.battle.result, 'lost')
            game.key('space')
            self.assertEqual(game.battle.boss, boss)
            self.assertEqual(game.battle.life, LIVES)
            self.assertFalse(game.order)
            game.key('m')
            game.key('right')
        self.assertEqual(game.battle.boss, DRAGON)
        game.key('left')
        self.assertEqual(game.battle.boss, TORTOISE)

    def test_specials_pierce_guard_but_dashes_work(self):
        for boss, action, key in ((PHOENIX,'rain','right'), (TIGER,'claws','up'),
                                  (TORTOISE,'pulse',None)):
            for dodge in (True,False):
                with self.subTest(boss=boss.name,dodge=dodge):
                    b = Battle(boss)
                    b.attack()
                    self.assertEqual(b.action, action)
                    self.assertTrue(b.hazard)
                    b.update(b.timer-.25)
                    if dodge:
                        if key:
                            b.key(key)
                        b.key('x')
                    else:
                        b.key('space')
                    b.update(1)
                    self.assertEqual(b.life, LIVES if dodge else LIVES-1)
                    self.assertEqual(b.dodges, int(dodge))

    def test_crest_dash_timing(self):
        for seconds, succeeds in ((.55,False), (PULSE_WINDOW-.01,True), (.04,True)):
            b = Battle(TORTOISE)
            b.attack()
            b.update(b.timer-seconds)
            self.assertEqual('지금 X' in signal(b)[0], succeeds)
            b.key('x')
            b.update(.9)
            self.assertEqual(b.life == LIVES, succeeds)

    def test_aim_is_locked_and_reachable_at_edges(self):
        for x in (55, 83, 114):
            for y in (6, 58):
                for boss in (PHOENIX, TIGER):
                    b = Battle(boss)
                    b.x, b.y = x, y
                    b.phase = 3
                    b.attack()
                    target = b.target
                    b.update(2, True)
                    self.assertEqual(target, b.target)
                    self.assertEqual((b.life,b.dodges), (5,1))

    def test_new_art_and_hud(self):
        game = Game()
        for boss in ROSTER[1:]:
            game.key('right')
            game.key('space')
            g = game.battle
            g.update(.75)
            for w,h in ((72,24),(96,29),(120,36),(160,52),(144,24)):
                frame = game.draw(w,h)
                self.assertIn(boss.name, labels(frame))
                for row in frame.cells():
                    self.assertEqual(sum(width(cell[0]) for cell in row if cell),w)
            g.update(g.timer+.02)
            game.draw(72,24)
            for _ in range(1000):
                if g.scene > 1.3:
                    break
                g.update(.05,True)
            self.assertIn(boss.title,labels(game.draw(96,29)))
            game.key('m')

    def test_demo_rotation(self):
        game = Game(True)
        won = []
        for _ in range(2000):
            game.update(.05)
            g = game.battle
            if g.result and g.boss not in won:
                self.assertEqual(g.result, 'won')
                won.append(g.boss)
        self.assertEqual(tuple(won), ROSTER)
        game.key('space')
        self.assertFalse(game.demo)


class RushTests(unittest.TestCase):
    def test_shuffle_without_replacement(self):
        a, b = Game(seed=9), Game(seed=9)
        previous = None
        seen = set()
        for _ in range(30):
            for game in (a,b):
                game.key('m')
                game.key('b')
            self.assertEqual(a.order,b.order)
            self.assertCountEqual(a.order, ROSTER)
            self.assertNotEqual(a.order[0], previous)
            previous = a.order[0]
            seen.add(a.order)
        self.assertGreater(len(seen), 4)

    def test_player_clears_relay_and_can_replay(self):
        game = Game(seed=2)
        game.key('b')
        order = game.order
        life = LIVES
        for number,boss in enumerate(order,1):
            b = game.battle
            self.assertEqual((game.round_no,b.boss,b.hp,b.life),(number,boss,HEALTH,life))
            self.assertIn(f'연전 {number}/4', labels(game.draw(72,24)))
            for _ in range(1500):
                b.pilot()
                game.update(.05)
                if game.mode == 'results':
                    break
            self.assertEqual((b.result,b.returns),('won',6))
            self.assertIn('다음 전투' if number < 4 else '전원 격파', labels(game.draw(72,24)))
            life = min(LIVES,b.life+2)
            game.key('space')
        self.assertEqual(game.order, order)
        self.assertEqual((game.round_no,game.battle.life), (1,LIVES))

    def test_heal_defeat_and_restart(self):
        g = Game(seed=3)
        g.key('b')
        order = g.order
        g.battle.life = 1
        g.battle.update(70,True)
        g.update(.05)
        g.key('space')
        self.assertEqual((g.round_no,g.battle.life),(2,3))
        g.key('p')
        g.update(60)
        self.assertEqual(g.battle.life,3)
        g.key('p')
        g.update(70)
        self.assertIn('패배', labels(g.draw(72,24)))
        g.key('space')
        self.assertEqual((g.round_no,g.order,g.battle.life),(1,order,LIVES))
        g.update(70)
        g.key('b')
        self.assertNotEqual(g.order[0],order[0])
        g.key('m')
        self.assertFalse(g.order)


if __name__ == '__main__':
    unittest.main()
