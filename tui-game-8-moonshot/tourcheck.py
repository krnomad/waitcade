"""Accelerated key replay. Count only reveal-to-swing on successful fixtures."""
from random import Random
from statistics import mean
from time import perf_counter
from derby import Game
from league import PARKS, TOTAL


def play(seed, expert=False, inspect=None):
    rng = Random(seed+813)
    spread,skip = (.049,.02) if expert else (.105,.09)
    g = Game(seed=seed)
    g.season.seed = seed
    g.key('l')
    active = [0.]*len(PARKS)
    retries = [0]*TOTAL
    full = 0.
    while g.state!='champion':
        if inspect:
            inspect(g)
        if g.state=='train':
            g.key('3121321'[g.season.index//6-1])
        elif g.state in ('brief','summary'):
            g.key('space')
        else:
            assert g.state=='pitch'
            index = g.season.index
            duration = live = 0.
            for i in range(10):
                p,s = g.pitch,g.season
                g.update(p.reveal+rng.uniform(.26,.48))
                for axis,a,b in ((p.x,'left','right'),(p.y,'up','down')):
                    if axis and rng.random()>=skip:
                        g.key(a if axis<0 else b)
                        g.update(rng.uniform(.12,.21))
                if any(k in ('score','mark','switch','outside','left','right','center') for k,n in s.goals):
                    g.key('jkl'[1+s.target(p,i)])
                swing = max(g.age+.1,p.ideal+rng.gauss(0,spread))
                g.update(swing-g.age)
                if g.state=='pitch':
                    g.key('space')
                assert g.state=='result'
                duration += swing-p.reveal
                live += swing
                g.update(.321)
                g.key('space')
            assert g.state=='summary'
            if g.won:
                active[index//6] += duration
                full += live
            else:
                retries[index] += 1
                assert retries[index]<100,index
    assert g.season.index==TOTAL
    if inspect:
        inspect(g)
    return active,full,retries


if __name__=='__main__':
    for expert in (False,True):
        start = perf_counter()
        runs = [play(i,expert) for i in range(30)]
        times = [sum(a) for a,_,_ in runs]
        print('숙련' if expert else '일반', '실행 초',round(perf_counter()-start,2))
        for j,park in enumerate(PARKS):
            print(park[0],round(mean(a[j] for a,_,_ in runs),1))
        print('유효 평균/최소/최대',*(round(f(times),1) for f in (mean,min,max)),
              '준비 포함',round(mean(t for _,t,_ in runs),1),
              '평균 재경기',round(mean(sum(r) for _,_,r in runs),2))
        print('경기별 실패', [sum(r[i] for _,_,r in runs) for i in range(TOTAL)])
