from dataclasses import replace
import random
import tempfile
import unittest
from pathlib import Path

from derby import (Game, Records, HANDS, CX, CY, DX, DY, TURN, judge, lineup)
from moonshot import Display, Keyboard, large_enough
from paint import width
from simulate import PROFILES, reaction_round, round_trip


def hit(g, delta=0):
    p = g.pitch
    if p.x:
        g.key('left' if p.x<0 else 'right')
    if p.y:
        g.key('up' if p.y<0 else 'down')
    g.update(p.ideal+delta)
    g.key('space')
    return g.result


def skip(g):
    g.update(.4)
    g.key('space')


class Physics(unittest.TestCase):
    def setUp(self):
        self.pitches = lineup(random.Random(7))

    def test_first_pitch_and_reaction_time(self):
        p = self.pitches[0]
        self.assertEqual((p.x,p.y),(0,0))
        self.assertLess(p.ideal,5)
        for dt in (-.19,-.08,0,.09,.20):
            self.assertIn(judge(p,p.ideal+dt,(0,0)).name,('안타','홈런'))

    def test_all_courses_reachable(self):
        for seed in range(100):
            for p in lineup(random.Random(seed)):
                self.assertEqual(p.position(0),HANDS[p.kind])
                self.assertAlmostEqual(p.position(1)[0],CX+DX*p.x)
                self.assertAlmostEqual(p.position(1)[1],CY+DY*p.y)
                self.assertGreaterEqual(p.ideal-p.reveal,1.25-1e-9)
                for dt in (-.06,0,.06):
                    r=judge(p,p.ideal+dt,(p.x,p.y))
                    self.assertTrue(r.perfect and r.solid and r.name=='홈런')
                for j in range(101):
                    x,y = p.position(j/100)
                    self.assertTrue(38 < x < 90 and 10 < y < 61)

    def test_contact_through_visible_prompt(self):
        for seed in range(12):
            for raw in lineup(random.Random(seed)):
                for p in (raw,replace(raw,chance=True)):
                    for tick in range(21):
                        dt = -p.lead+(.45*p.window+p.lead)*tick/20
                        r = judge(p,p.ideal+dt,(p.x,p.y))
                        self.assertIn(r.name,('홈런','안타'),(p,dt,r))

    def test_pitchers(self):
        a,b,f,ff,c,cc,s,ss,l,ll = self.pitches
        self.assertEqual((a.wind,a.flight),(b.wind,b.flight))
        self.assertEqual(f.speed,165)
        self.assertLess(f.flight,a.flight)
        self.assertGreater(abs(c.bend),10)
        self.assertLess(c.bend*cc.bend,0)
        self.assertGreater(s.position(.5)[1],s.position(1)[1])
        self.assertGreater(l.wind,ll.wind)
        self.assertGreater(ll.speed,l.speed)

    def test_outcomes_and_advice(self):
        p=self.pitches[0]
        for dt,name in [(-.6,'헛스윙'),(-.37,'헛스윙'),(-.32,'파울'),(.21,'안타'),(0,'홈런')]:
            r=judge(p,p.ideal+dt,(0,0))
            self.assertEqual(r.name,name)
            if dt:
                self.assertIn('빠름' if dt<0 else '늦음',r.feedback)
                self.assertGreater(dt*r.angle,0)
        r=judge(p,p.ideal,(1,-1))
        self.assertEqual(r.name,'헛스윙')
        self.assertIn('왼쪽 아래',r.feedback)

    def test_position_is_measured_at_swing(self):
        p=self.pitches[4]
        r=judge(p,p.ideal-.18,(p.x,p.y))
        x,y=p.position(1-.18/p.flight)
        self.assertAlmostEqual(r.offset,(((x-CX)/DX-p.x)**2+((y-CY)/DY-p.y)**2)**.5)
        self.assertGreater(r.offset,.1)

    def test_power_gate(self):
        p=self.pitches[2]
        normal=judge(p,p.ideal,(p.x,p.y))
        power=judge(p,p.ideal,(p.x,p.y),True)
        self.assertEqual(power.distance-normal.distance,23)
        self.assertTrue(power.board and not normal.board)
        self.assertFalse(judge(p,p.ideal+.16,(p.x,p.y),True).board)


class Derby(unittest.TestCase):
    def setUp(self):
        self.g=Game(seed=24)
        self.g.key('space')

    def test_full_round_retry(self):
        g=self.g
        for i in range(10):
            r=hit(g)
            self.assertEqual(g.hr,i+1)
            if i==2:
                self.assertTrue(r.power and r.board and g.new)
            g.update(g.duration+.01)
        self.assertEqual(g.state,'end')
        self.assertEqual(g.records.longest,169)
        g.key('space')
        self.assertEqual((g.hr,g.charge,g.state,g.records.hr),(0,0,'pitch',10))

    def test_second_pitch_chance_and_stars(self):
        g=self.g
        hit(g,.22)
        self.assertTrue(g.can_retry)
        skip(g)
        self.assertTrue(g.pitch.chance)
        self.assertEqual(g.pitch.reveal,0)
        self.assertAlmostEqual(g.pitch.flight,g.pitches[1].flight*1.25)
        for u in (.2,.5,.9,1):
            self.assertEqual(g.pitch.position(u),g.pitches[1].position(u))
        hit(g)
        self.assertTrue(g.new_star)
        self.assertEqual(g.stars,{0})
        skip(g)
        hit(g)
        skip(g)
        self.assertFalse(g.pitch.chance)
        hit(g)
        self.assertFalse(g.new_star)
        self.assertEqual(g.stars,{0,1})

    def test_retry_preserves_power_and_never_deletes_hr(self):
        g=self.g
        for _ in range(2):
            hit(g)
            g.key('z')
            self.assertEqual(g.state,'result')
            skip(g)
        original = g.pitch
        self.assertEqual(g.charge,2)
        hit(g,-.56)
        g.key('p')
        g.key('z')
        self.assertFalse(g.retry_used)
        g.key('p')
        g.key('z')
        self.assertEqual((g.state,g.pitch,g.charge,g.hr),('pitch',original,2,2))
        self.assertEqual(g.aim,(0,0))
        self.assertTrue(hit(g).board)
        skip(g)
        hit(g,-.5)
        g.key('z')
        self.assertEqual(len(g.history),4)
        self.assertFalse(g.can_retry)
        g.key('r')
        self.assertFalse(g.retry_used)

    def test_replay_last_chance(self):
        g = self.g
        for _ in range(8):
            hit(g)
            skip(g)
        g.update(5)
        skip(g)
        original = g.pitch
        self.assertTrue(original.chance)
        g.update(5)
        g.key('z')
        self.assertEqual(g.pitch,original)
        self.assertEqual(len(g.history),9)
        hit(g)
        skip(g)
        self.assertEqual(g.state,'end')
        self.assertEqual(len(g.history),10)
        self.assertEqual(g.stars,set(range(5)))
        self.assertEqual(g.records.hr,9)

    def test_late_pitch_reactions(self):
        games = [reaction_round(i) for i in range(30)]
        failures = sum(r.name not in ('안타','홈런') for g in games for r in g.history[6:])
        self.assertLess(failures,12)
        self.assertTrue(all(len(g.history)==10 and not g.retry_used for g in games))

    def test_take_breaks_streak(self):
        g=self.g
        hit(g)
        skip(g)
        self.assertEqual(g.charge,1)
        g.update(g.pitch.ideal+1)
        self.assertEqual(g.result.name,'지켜봄')
        self.assertEqual(g.charge,0)

    def test_skip_guard_and_freeze(self):
        g=self.g
        hit(g)
        g.update(TURN+.01)
        c=g.draw(120,36)
        g.key('space')
        g.update(.13)
        self.assertEqual(c.p,g.draw(120,36).p)
        self.assertEqual(g.state,'result')
        g.update(.09)
        self.assertNotEqual(c.p,g.draw(120,36).p)
        g.key('space')
        self.assertEqual(g.state,'pitch')
        self.assertEqual(len(g.history),1)

    def test_pause_and_reset(self):
        g=self.g
        g.update(1.5)
        g.key('p')
        g.update(6)
        g.key('space')
        self.assertEqual(g.age,1.5)
        self.assertFalse(g.history)
        g.key('esc')
        g.key('left')
        g.key('left')
        self.assertEqual(g.aim,(-1,0))
        g.key('r')
        self.assertEqual((g.age,g.aim),(0,(0,0)))
        g.key('m')
        self.assertEqual(g.state,'title')

    def test_demo_replay(self):
        demo=Game(True,seed=25)
        real=Game(seed=25)
        real.state='pitch'
        for _ in range(2000):
            demo.update(1/30)
            if demo.state=='result' and len(demo.history)>len(real.history):
                hit(real,demo.result.timing)
                self.assertEqual(real.result.name,demo.result.name)
                self.assertEqual(real.result.distance,demo.result.distance)
                self.assertEqual(real.result.angle,demo.result.angle)
                skip(real)
            if demo.state=='end':
                break
        self.assertEqual(len(real.history),10)
        self.assertTrue(any(r.board for r in demo.history))
        self.assertEqual(demo.records.hr,0)
        demo.update(3)
        self.assertEqual(demo.state,'pitch')

    def test_record_persistence(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            path=Path(d)/'record.json'
            path.write_text('broken')
            rec=Records(path)
            self.assertEqual(rec.hr,0)
            rec.record(7,150)
            rec.record(3,166)
            fresh=Records(path)
            self.assertEqual((fresh.hr,fresh.longest),(7,166))
            ro=Records(Path(d)/'missing'/'x')
            ro.record(3,142)
            self.assertTrue(ro.error)
            self.assertEqual(ro.longest,142)

    def test_experiment(self):
        totals=[]
        for _,dev,skip_prob in PROFILES:
            games=[round_trip(i,dev,skip_prob) for i in range(15)]
            totals.append(sum(g.hr for g in games))
            self.assertGreater(len({tuple(g.pitches) for g in games}),10)
        self.assertTrue(all(a<b for a,b in zip(totals,totals[1:])))


class Terminal(unittest.TestCase):
    def test_input(self):
        k=Keyboard()
        self.assertEqual(k.decode(b'\x1b[',1),[])
        self.assertEqual(k.decode(b'DW \x1bOB',1.01),['left','up','space','down'])
        self.assertEqual(k.decode(b'\x1b',2),[])
        self.assertEqual(k.decode(b'',2.08),['esc'])
        self.assertEqual(k.decode(b'\x03',3),['q'])

    def test_diff_and_resize(self):
        self.assertEqual(width('가A▀'),4)
        self.assertFalse(large_enough(120,23))
        self.assertFalse(large_enough(79,24))
        g=Game()
        for rgb in (True,False):
            d=Display(rgb)
            self.assertIn('Resize',d.frame(g,60,18))
            code='38;2;' if rgb else '38;5;'
            for size in ((80,24),(96,29),(120,36),(180,60)):
                self.assertIn(code,d.frame(g,*size))
                self.assertEqual(d.frame(g,*size),'')

    def test_full_demo_frames(self):
        g=Game(True,seed=413)
        for i in range(700):
            w,h=((80,24),(96,29),(120,36),(160,48))[i%4]
            screen=g.draw(w,h)
            self.assertEqual(len(screen.p),2*h)
            self.assertTrue(all(len(row)==w for row in screen.p))
            for (x,y),cell in screen.labels.items():
                if cell and width(cell[0])==2:
                    self.assertIsNone(screen.labels[x+1,y])
            if g.state=='end':
                break
            g.update(.1)
        self.assertEqual(g.state,'end')


if __name__=='__main__':
    unittest.main()
