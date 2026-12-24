import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from art import width
from expedition import Expedition, TOTAL
from skyhook import Game
from voyage import sail


class ExpeditionTests(unittest.TestCase):
    def test_all_branches(self):
        normal,t = sail()
        expert,fast = sail('expert')
        mixed,_ = sail('mixed')
        medals,_ = sail('medals')
        self.assertEqual(normal.routes,'0'*TOTAL)
        self.assertEqual(expert.routes,'0'+'1'*(TOTAL-1))
        self.assertEqual(mixed.routes,'01'*(TOTAL//2))
        self.assertEqual(medals.badges,10)
        self.assertGreater(len(expert.stars),len(normal.stars))
        self.assertTrue(900<fast<t<1800)
        self.assertEqual(normal.x,normal.finish)
        score = normal.score
        normal.step()
        self.assertEqual(score,normal.score)

    def test_saved_crossings_and_hud(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder)/'.skyhook.json'
            previous = '{"score":1610,"combo":4}'
            path.write_text(previous)
            game = Game(records=path)
            seen = set()
            drawn = set()

            def check(g):
                f = g.f
                key = (f.region,f.mode,f.fork)
                if key not in drawn:
                    self.check_canvas(g)
                    drawn.add(key)
                if f.mode!='swing' or not f.i or f.i in seen or not (f.fork or f.i==f.last):
                    return
                seen.add(f.i)
                resume = Game(records=path)
                resume.key('e')
                r = resume.f
                self.assertEqual((r.i,r.routes,r.stars,r.score,r.combo,r.badges),
                                 (f.i,f.routes,f.stars,f.score,f.combo,f.badges))
                self.assertEqual((r.angle,r.spin,r.length,r.t),(f.angle,f.spin,f.length,f.t))
                self.assertEqual(r.stars_at,f.stars_at)
                if len(seen) in (2,40,TOTAL):
                    resume.key('p')
                    resume.update(5)
                    self.assertEqual(r.t,f.t)
                    resume.key('p')
                    resume.update(3)
                    self.assertEqual(r.mode,'lost')
                    self.check_canvas(resume)
                    resume.key(' ')
                    self.assertEqual(resume.f.i,f.i)
                    self.assertEqual(resume.f.combo,0)
                    resume.key('r')
                    self.assertEqual(resume.f.score,f.score)
                    resume.key('m')
                    resume.key('e')
                    self.assertEqual(resume.f.mode,'swing')
                    while resume.f.cue<0:
                        resume.update(1/30)
                    resume.update(5/30)
                    resume.key(' ')
                    if f.i==f.last:
                        resume.update(8)
                        self.assertEqual(resume.f.mode,'won')
                    else:
                        self.assertEqual(resume.f.i,f.i+1)

            f,_ = sail('medals',game=game,observe=check)
            self.assertEqual(len(seen),TOTAL)
            self.check_canvas(game)
            after = Game(records=path)
            self.assertIsNone(after.checkpoint)
            self.assertEqual(after.trophy,f.score)
            self.assertEqual(path.read_text(),previous)
            after.key('e')
            self.assertEqual(after.f.i,0)

    def check_canvas(self,game):
        for w,h in ((80,24),(120,36)):
            c = game.draw(w,h)
            for (x,y),cell in c.labels.items():
                if cell and width(cell[0])==2:
                    self.assertIsNone(c.labels[x+1,y])
                if cell is None:
                    self.assertEqual(width(c.labels[x-1,y][0]),2)
            self.assertIn('Q 종료',''.join(v[0] for v in c.labels.values() if v))

    def test_bad_save(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder)/'classic.json'
            g = Game(records=path)
            g.route_path.write_text(json.dumps({'camp':{'routes':'1'*999},'best':123}))
            g = Game(records=path)
            self.assertIsNone(g.checkpoint)
            g.key('e')
            self.assertIsInstance(g.f,Expedition)
            g.update(3)
            self.assertEqual(g.f.mode,'lost')
            g.key(' ')
            self.assertEqual(g.f.i,0)
            self.assertFalse(path.exists())


if __name__=='__main__':
    unittest.main()
