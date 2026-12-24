"""Drive the winter game through Game.key, using visible demand and pan stages."""
import random
import time
from statistics import mean
from winter import Winter, counts, ITEMS


def action(g, expert):
    for i,c in enumerate(g.pans):
        if c and g.stage(c) in ("star","late","burn"):
            return str(i+1)
    if None not in g.pans:
        return
    supply = [c.flavor for c in g.pans+g.stock if c]
    demand = g.queue[:]
    if g.future and g.future[0].at-g.t <= (5 if expert else 3):
        demand.append(g.future[0])
    for o in demand:
        if o.end-g.t < (3.3 if 7 in g.gear else 3.8):
            continue
        for f,n in enumerate(counts(o)):
            for _ in range(n):
                if f in supply:
                    supply.remove(f)
                elif g.flavor!=f:
                    return "f"
                else:
                    return str(g.pans.index(None)+1)


def play(seed, expert=False, visit=None):
    rng = random.Random(seed+2000)
    g = Winter(seed)
    stats = []
    while True:
        n = len(g.future)+1
        keys = active = next_input = 0
        last = -2
        while g.mode=="open":
            if g.t>=next_input:
                key = action(g,expert)
                if not expert and key and rng.random()<.04:
                    key = rng.choice("123")
                if key:
                    # Count only state-changing inputs. Credit up to 1.25 s
                    # after each for tracking heat and planning the next key.
                    cake = None if key=="f" else g.pans[int(key)-1]
                    changed = not cake or g.t-cake.since >= (.65 if cake.first else .32)
                    g.key(key)
                    if changed:
                        keys += 1
                        last = g.t
                next_input = g.t+(.15 if expert else rng.uniform(.32,.58))
            before = g.t
            busy = before-last < 1.25-1e-8 and (g.queue or any(g.pans))
            g.step(.05)
            if busy:
                active += g.t-before
        b = g.book
        assert b.baked==b.sold+b.waste and b.served+b.missed==n
        assert not any(g.pans) and not g.stock and not g.queue and not g.future
        assert g.cash==sum(x.sales+x.tips-x.cost-100*x.waste-x.spent for x in g.books)
        stats.append((active,keys,b.sold,b.waste,b.missed,b.fans,b.profit))
        if visit:
            visit(g)
        if g.mode!="shop":
            return g,stats
        for i in (0,2,1,5,7,8,3,4,6,9,10):
            if i in g.offers and g.cash>=ITEMS[i][1]:
                g.key(str(g.offers.index(i)+1))
                break
        g.key(" ")


if __name__=="__main__":
    for expert in (False,True):
        start = time.monotonic()
        runs = [play(i,expert) for i in range(30)]
        print("expert" if expert else "normal",sum(g.won for g,_ in runs),"/30",
              "wall",round(time.monotonic()-start,2))
        wins = [s for g,s in runs if g.won]
        if wins:
            print("days  active keys sold waste missed fans profit")
            for a,b in [(0,5),(5,10),(10,15),(15,20),(0,20)]:
                print(a+1,b,*(round(mean(sum(r[j] for r in s[a:b]) for s in wins),1) for j in range(7)))
            print("minimum", min(sum(r[0] for r in s) for s in wins))
        print("mean cash",round(mean(g.cash for g,_ in runs)))
        print("fail days",[g.day for g,_ in runs if not g.won])
