"""Accelerated, deterministic input traces. No clock time credited for menus."""
from time import perf_counter
from season import Season


def invest(g,expert):
    priorities = ['row','pc','kitchen','staff','auto'] if expert else ['row','staff','kitchen','pc','auto']
    if expert and g.offer and g.cash>=15000 and g.day%5!=2:
        g.key('f')
    if g.day>=5:
        plan = (2,1,2,1,1)[g.day%5] if expert else (1 if g.day%5==4 else 0)
        while g.plan!=plan:
            g.key('right')
    while True:
        options = g.upgrades()
        target = len(options)-1
        for want in priorities+['fan']:
            found = next((i for i,(_,cost,_,key) in enumerate(options)
                          if ('pc' if isinstance(key,int) else key)==want),None)
            if found is not None:
                if options[found][1]<=g.cash:
                    target = found
                break
        while g.choice!=target:
            g.key('down')
        g.key('enter')
        if g.mode!='shop':
            return


def play_turn(g,expert):
    # Avoid red warnings for reservations. Only the expert searches other seats.
    if g.audience and (not g.queue or g.selected.kind!='대회'):
        if g.audience>=6 or g.t%100>=80:
            g.key('b')
            return
    if g.orders and (not g.queue or g.selected.kind!='대회'):
        g.key('s')
        return
    for p in sorted(g.queue,key=lambda p:(p.kind=='대회',p.count if expert else 0),reverse=True):
        options = g.options(p)
        if not options:
            continue
        while g.selected!=p:
            g.key('down')
        for _ in range(len(options) if expert else 1):
            risk = g.at_risk()
            if not risk or risk.kind!='대회':
                g.key('enter')
                return
            if expert:
                g.key('right')


def run(seed,expert=False,inspect=None):
    g = Season(seed)
    active = [0]*4
    while True:
        g.key('enter')
        available = 0
        while g.mode=='play':
            if inspect and g.t%50==0:
                inspect(g)
            if g.audience or g.orders or any(g.options(p) for p in g.queue):
                available += 1
            if g.t%(15 if expert else 18)==0:
                before = g.bill.people,g.bill.food,g.fans
                play_turn(g,expert)
                if before!=(g.bill.people,g.bill.food,g.fans):
                    active[g.week] += available
                available = 0
            g.tick()
        if inspect:
            inspect(g)
        if g.mode!='shop':
            return g,[n/10 for n in active]
        invest(g,expert)


if __name__=='__main__':
    for expert in (False,True):
        start = perf_counter()
        g,times = run(13,expert)
        print('숙련' if expert else '일반',g.mode,g.day,times,sum(times),
              '목표',g.stars,'방문',sum(b.people for b in g.history),
              '잔액',g.cash,'★',len(g.premium),'팬',g.fans,'실행 초',round(perf_counter()-start,3))
    import sys
    if '--sweep' in sys.argv:
        for expert in (False,True):
            times = []
            for seed in range(20):
                g,weekly = run(seed,expert)
                assert g.mode=='result' and len(g.history)==20,(seed,g.day)
                assert g.total+g.bonus==g.spent+g.cash
                times.append(sum(weekly))
            print('숙련' if expert else '일반',f'20/20 · {min(times):.1f}~{max(times):.1f}초')
