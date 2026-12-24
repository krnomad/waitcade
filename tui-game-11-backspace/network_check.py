"""Deterministic input-only campaign walkthrough. No sleeps or state injection."""
from collections import deque
from time import perf_counter
from tempfile import TemporaryDirectory
from unittest.mock import patch

from campaign import Campaign, ROUTES, DISTRICTS, load
from engine import DIR, FPS, add, distance

# Walk around the whole patrol, including its endpoints. Indent around originals.
OUTLINES = {
    's': [(4,2),(6,2),(6,4),(4,4)],
    'p': [(2,2),(8,2),(8,4),(2,4)],
    'h': [(2,2),(8,2),(8,4),(2,4)],
    'v': [(4,1),(6,1),(6,6),(4,6)],
    'd': [(2,1),(4,1),(4,2),(8,2),(8,6),(6,6),(6,5),(2,5)],
    'w': [(2,2),(4,2),(4,1),(6,1),(6,2),(8,2),(8,4),(6,4),
          (6,5),(4,5),(4,4),(2,4)],
    'k': [(2,1),(8,1),(8,3),(9,3),(9,5),(5,5),(5,6),(3,6),(3,4),(2,4)],
    'g': [(2,1),(8,1),(8,5),(6,5),(6,3),(2,3)],
    'u': [(2,1),(8,1),(8,6),(6,6),(6,3),(4,3),(4,6),(2,6)],
    'b': [(2,1),(9,1),(9,6),(4,6),(4,4),(2,4)],
    't': [(2,1),(9,1),(9,6),(7,6),(7,3),(4,3),(4,6),(2,6)],
    'r': [(2,0),(9,0),(9,6),(2,6),(2,4),(6,4),(6,3),(2,3)],
}


def outline(stage,label):
    i = ord(label)-65
    corners = OUTLINES[ROUTES[stage][2][i]]
    points = []
    for (x,y),(u,v) in zip(corners,corners[1:]+corners[:1]):
        while (x,y)!=(u,v):
            a = 11-x if (stage+i)%2 else x
            b = 7-y if (stage//2+i)%2 else y
            points.append((1+i%3*12+a,1+i//3*8+b))
            x += (u>x)-(u<x)
            y += (v>y)-(v<y)
    return points


def approach(g,goals):
    queue = deque([(g.pos,[])])
    seen = {g.pos}
    while queue:
        p,path = queue.popleft()
        if p in goals:
            return path
        for v in DIR.values():
            q = add(p,v)
            if g.valid(q) and q not in seen:
                queue.append((q,path+[q]))
                seen.add(q)
    raise AssertionError(goals)


def bridge(top,bottom):
    # Remove facing edges and join the two circuits with parallel strokes.
    y = max(v for _,v in top)
    z = min(v for _,v in bottom)
    x = next(i for i in range(37) if all((a,b) in r for a in (i,i+1)
                                         for r,b in ((top,y),(bottom,z))))
    def opened(r,p,q):
        i = r.index(p)
        step = -1 if r[(i+1)%len(r)] == q else 1
        return [r[(i+j*step)%len(r)] for j in range(len(r))]
    return (opened(top,(x,y),(x+1,y)) + [(x+1,i) for i in range(y+1,z)]
            + opened(bottom,(x+1,z),(x,z)) + [(x,i) for i in range(z-1,y,-1)])


def plan(g,fast):
    if not g.links:
        return approach(g,{g.exit})
    candidates = g.order[:1] or g.links
    rings = [outline(g.stage,k) for k in candidates if k not in g.pair]
    if g.pair and g.pair[0] in candidates:
        rings.insert(0,bridge(*(outline(g.stage,k) for k in g.pair)))
    if fast:
        rings.sort(key=lambda r:min(distance(g.pos,p) for p in r))
    ring = rings[0]
    path = approach(g,set(ring))
    start = ring.index(path[-1] if path else g.pos)
    return path + ring[start+1:] + ring[:start+1]


def walk(interval=5, verbose=False):
    start = perf_counter()
    fast = interval < 5
    g = load()
    totals = []
    hits = inputs = 0
    for stage in range(len(ROUTES)):
        if g.mode == 'reward':
            g.press(('21112' if fast else '12121')[stage//5-1])
        assert g.stage == stage and g.mode=='play'
        before = g.elapsed
        while g.stage == stage and g.mode == 'play':
            path = plan(g,fast)
            if len(g.path)>1:
                path.insert(0,'cut')
            while path and g.stage == stage and g.mode == 'play':
                if not g.cd['space'] and (g.warning and g.pos in g.beam and g.warning<20
                        or any(distance(g.pos,(e.x,e.y))<=2 for e in g.enemies)):
                    key = 'space'
                elif not g.cd['enter'] and any(e.y==g.pos[1] for e in g.enemies):
                    key = 'enter'
                else:
                    q = path.pop(0)
                    key = q if isinstance(q,str) else next(k for k,v in DIR.items()
                                                           if add(g.pos,v)==q)
                inputs += 1
                g.press(key)
                for _ in range(interval):
                    hp = g.hp
                    g.step()
                    hits += g.hp < hp
                    if g.stage!=stage or g.mode!='play':
                        break
                if g.mode=='lost' or g.elapsed-before>FPS*160:
                    raise AssertionError((stage,g.mode,g.pos,g.links,g.notice))
        totals.append((g.elapsed-before)/FPS)
        if verbose:
            print(f'{stage+1:02}',ROUTES[stage][1],round(totals[-1],2),'s, cumulative hits',hits)
        if g.mode=='full':
            g.press('clear')
            while g.mode=='vortex':
                g.step()
        assert g.saved
        restored = load()
        for field in ('mode','stage','choices','elapsed','score','links','pos'):
            if field in ('links','pos') and g.mode=='won':
                continue
            assert getattr(restored,field) == getattr(g,field), (stage,field)
    assert g.mode=='won'
    print('keys/s',FPS/interval,'inputs',inputs,'hits',hits,
          'active',round(sum(totals),2),'wall',round(perf_counter()-start,3))
    for i,(name,_,_) in enumerate(DISTRICTS):
        print(name, round(sum(totals[5*i:5*i+5]),2))
    return totals


def simulate(interval,verbose=False):
    with TemporaryDirectory() as tmp, patch.dict('os.environ',BACKSPACE_SAVE=tmp+'/slot'):
        return walk(interval,verbose)


if __name__=='__main__':
    for speed in (5,4):
        simulate(speed,True)
