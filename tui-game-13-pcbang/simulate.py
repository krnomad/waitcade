"""Reproducible strategies using only Club.key and the public game state."""
from random import Random
from club import BOOK, CLOSE, Club, WAVES


def pilot(g, strategy='plan', rng=None):
    if g.mode=='shop':
        if g.age<26 or g.age%12!=2:
            return
        items = g.upgrades()
        priorities = {
            'plan':['row' if g.capacity==4 else None, 'pc', 'auto', 'row'],
            'food':['auto','row','pc'],
            'tech':['pc','row','auto'] if g.day!=3 else ['row','pc'],
            'rush':['row','pc','auto'],
            'slow':['row','auto'],
            'random':['row','auto','pc'],
        }.get(strategy,[])
        target = len(items)-1
        for want in priorities:
            match = next((i for i,(_,cost,_,key) in enumerate(items)
                          if cost<=g.cash and ('pc' if type(key)==int else key)==want),None)
            if match is not None:
                target = match
                break
        if target!=g.choice:
            while g.choice!=target:
                g.key('down')
        else:
            g.key('enter')
        return
    if g.mode!='play':
        return
    if strategy=='spam':
        g.key('enter')
        return
    if g.age % (25 if strategy=='slow' else 8):
        return
    if strategy=='random':
        g.key(rng.choice(['enter']*3+['up','right','s']))
        return
    if g.orders and strategy!='slow':
        g.key('s')
    for p in sorted(g.queue,key=lambda p: -(p.count+(p.kind=='고사양')*1.5)):
        opts = g.options(p)
        if not opts:
            continue
        if strategy!='rush':
            # Leave both rows free for the booked teams. Early on, save
            # a run of three if a second solo would occupy its last chair.
            if g.day==4 and p.count!=6 and g.t+p.stay>BOOK:
                continue
            if p.count==1 and g.capacity==4 and g.visits and any(
                    q.count==3 and q.at-g.t<60 and q.deadline<g.t+p.stay
                    and all(v.end>=q.deadline for v in g.visits) for q in g.future):
                continue
        while g.selected!=p:
            g.key('down')
        # Choose an edge, preserving adjacent empty seats.
        def rank(ids):
            used = set(g.occupied).union(ids)
            pairs = sum(i%4 and i not in used and i-1 not in used
                        for i in range(g.capacity))
            return pairs, g.fee(p,ids)
        target = max(opts,key=rank)
        while g.preview!=target:
            g.key('right')
        g.key('enter')
        return


def run(seed, strategy):
    rng = Random(seed)
    g = Club(seed)
    check = [0,0,0,0]
    for step in range(5000):
        if g.mode=='result':
            break
        prior = g.mode
        if prior=='play':
            for p in g.queue:
                assert p.count<=4 or g.capacity>=7
                assert p.kind!='고사양' or g.premium
            assert len(g.queue)<=3
            before = g.bill.people
        pilot(g,strategy,rng)
        if prior=='play' and before!=g.bill.people:
            v = g.visits[-1]
            n = v.party.count
            assert n==len(v.seats)
            assert n==6 or v.seats[-1]//4==v.seats[0]//4
            assert all(i+1==j or n==6 and j>=4>i for i,j in zip(v.seats,v.seats[1:]))
            pc = len(set(v.seats).intersection(g.premium))
            assert v.party.kind!='고사양' or pc==1
            check[0] += (3000 if n==6 else 1800 if n>1 else
                         3200 if v.party.kind=='고사양' else 1200)*n+500*pc
            check[1] += 150*n+100*pc
        if g.mode=='play':
            assert len(g.occupied)==sum(len(v.seats) for v in g.visits)
            assert all(0<=i<g.capacity for i in g.occupied)
            check[2] += sum(v.served and v.end==g.t+1 for v in g.visits)*800
            if g.t==CLOSE-1:
                check[3] += 2000+500*g.capacity
        g.tick()
        assert g.total==g.cash+g.spent
    assert len(g.history)==4
    assert check==[sum(getattr(b,key) for b in g.history)
                   for key in ('fees','power','food','rent')]
    assert sum(b.people+b.lost for b in g.history)==sum(n or 1 for day in WAVES for _,n,*_ in day)
    return g


if __name__=='__main__':
    for strategy in ('plan','slow','food','tech','rush','random','spam'):
        results = [run(i,strategy) for i in range(20)]
        net = [g.total for g in results]
        print(f'{strategy:7}  대회 {sum(g.booked for g in results):2}/20   '
              f'총 순익 {min(net):,} ~ {max(net):,}원   평균 {sum(net)//len(net):,}원')
