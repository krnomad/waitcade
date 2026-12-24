import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from derby import Game, Records
from league import TOTAL
from paint import Paper, width
from tourcheck import play


def bat(g, stance='k'):
    p = g.pitch
    g.update(p.reveal+.25)
    if p.x:
        g.key('left' if p.x<0 else 'right')
    if p.y:
        g.key('up' if p.y<0 else 'down')
    g.key(stance)
    g.update(p.ideal-g.age)
    g.key('space')


def win(g):
    for _ in range(10):
        bat(g)
        g.update(.33)
        g.key('space')
    assert g.state=='summary' and g.won


class TourTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'league.json'
        self.old = self.path.with_name('records.json')
        self.original = '{"hr": 2, "longest": 142}'
        self.old.write_text(self.original)
        self.g = self.resume()

    def resume(self):
        g = Game(records=Records(self.old),checkpoint=self.path)
        g.key('l')
        return g

    def test_failure_retry_checkpoint(self):
        g = self.g
        win(g)
        before = self.path.read_bytes()
        g.key('space')
        g.key('space')
        for _ in range(10):
            g.update(6)
            g.key('z' if not g.retry_used else 'space')
            if g.replay:
                self.assertEqual(g.history,[])
                g.update(6)
            g.update(.4)
            g.key('space')
        self.assertFalse(g.won)
        self.assertEqual(before,self.path.read_bytes())
        g.key('r')
        self.assertEqual(g.attempt,1)
        win(g)
        restored = self.resume()
        self.assertEqual(restored.season,g.season)
        self.assertEqual(restored.state,'brief')
        self.assertEqual(self.old.read_text(),self.original)

    def test_growth_and_resume(self):
        g = self.g
        for i in range(6):
            if i:
                g.key('space')
                g.key('space')
            win(g)
        restored = self.resume()
        self.assertEqual(restored.state,'train')
        self.assertEqual(restored.season.reward,2)
        restored.key('3')
        self.assertEqual(restored.season.vision,2)
        again = self.resume()
        self.assertEqual(again.state,'brief')
        self.assertEqual(again.season,restored.season)
        again.key('space')
        self.assertEqual(again.pitches,restored.pitches)
        self.assertTrue(all(p.tolerance>1 for p in again.pitches))
        again.key('r')
        self.assertEqual(again.season.index,6)

    def test_corrupt_preserved(self):
        self.path.write_text('{}')
        g = self.resume()
        self.assertTrue(g.book.error)
        win(g)
        self.assertEqual(self.path.read_text(),'{}')

    def test_stance_and_replay(self):
        g = self.g
        bat(g,'l')
        self.assertEqual((g.result.angle,g.result.distance),(20,143))
        g.update(.4)
        g.key('space')
        self.assertEqual(g.stance,0)
        bat(g)
        g.update(.4)
        g.key('space')
        self.assertEqual(g.charge,2)
        p = g.pitch
        g.update(6)
        g.key('z')
        self.assertEqual((g.pitch,g.charge,len(g.history)),(p,2,2))
        bat(g)
        self.assertTrue(g.result.power)

    def test_finish_and_hud(self):
        seen = set()
        text = Paper.text
        def checked(c,x,y,msg,*args):
            self.assertGreaterEqual(x,0,msg)
            self.assertLessEqual(x+width(msg),c.w,msg)
            self.assertTrue(0<=y<c.h//2)
            text(c,x,y,msg,*args)

        def inspect(g):
            if g.state=='champion':
                g.book.path = self.path
                g.book.save()
            key = (g.state,g.season.index)
            if key in seen:
                return
            seen.add(key)
            for size in ((80,24),(120,36)):
                g.draw(*size)
        with patch.object(Paper,'text',checked):
            times,full,_ = play(0,inspect=inspect)
        self.assertTrue(900<sum(times)<full<1800)
        self.assertEqual(sum(s=='pitch' for s,_ in seen),TOTAL)
        restored = self.resume()
        self.assertEqual(restored.state,'champion')
        restored.key('n')
        self.assertEqual(restored.season.index,0)
        self.assertEqual(self.resume().state,'champion')
