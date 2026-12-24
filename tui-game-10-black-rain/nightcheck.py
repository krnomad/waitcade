"""Accelerated, deterministic input replay using water samples for aim."""
from random import Random
from math import hypot
from tempfile import TemporaryDirectory
from time import monotonic
from night import Night, FPS
from route import MISSIONS


def estimate(g, b):
    water = [(b.x+u*b.s, b.y+v*b.s) for i, u, v, _, life in g.storm.beads
             if i == b.id and life >= 6]
    if not water:
        return None
    if b.kind in 'bo' and any(abs(x-b.x) < 9*b.s for x, _ in water):
        return round(b.x), round(b.y)
    x = sum(x for x, y in water)/len(water)
    y = sum(y for x, y in water)/len(water)
    return round(x), round(y+dict(w=10, c=4, f=5, h=13, b=10, o=13)[b.kind])


def run(folder, policy="keys", seed=10):
    expert = policy == "snap"
    start = monotonic()
    g = Night(seed, folder=folder)
    g.key('n')
    rng = Random(seed)
    totals = []
    print(policy, 'mission hits shots active reload elapsed lives')
    for index, (_, _, m) in enumerate(MISSIONS):
        if g.mode == 'camp':
            g.key('2' if 'b' in m.formations or 'o' in m.formations else '1')
        active = waiting = 0
        current = None
        while g.mode == 'play':
            if g.reload:
                waiting += 1
            else:
                active += 1
            # Recognise the formation and its priority, but aim from recent water.
            b = next(b for b in g.targets if b.id == g.focus)
            tag = g.pack, b.id
            if current != tag:
                current = tag
                reaction = rng.randint(6, 11) if expert else rng.randint(12, 21)
                point = None
                if g.ammo == 1 and g.quick:
                    g.key('r')
            if reaction:
                reaction -= 1
            elif g.clock % (2 if expert else 3) == 0:
                pos = estimate(g, b)
                if pos:
                    noise = 1 if expert else 2
                    point = tuple(v+rng.randint(-noise, noise) for v in pos)
                    if (g.blocked(*point) or
                            m.rule == 'cross' and (point[0] < 60) != (g.side == 1)):
                        g.key('e')
                        reaction = 4
            if not reaction and point:
                x, y = point
                if expert:
                    g.key(('move', x, y))
                elif policy == 'mouse':
                    distance = hypot(x-g.x, y-g.y)
                    speed = min(1, 2.4/max(1, distance))
                    g.key(('move', round(g.x+(x-g.x)*speed), round(g.y+(y-g.y)*speed)))
                elif g.clock % 2 == 0:
                    if abs(g.x-x) >= 2:
                        g.key('left' if x < g.x else 'right')
                    if abs(g.y-y) >= 2:
                        g.key('up' if y < g.y else 'down')
                if (not g.cool and not g.reload and abs(g.x-x) <= 3 and
                        abs(g.y-y) <= 3 and not g.friend(g.x, g.y) and
                        not g.blocked(g.x, g.y)):
                    g.key('space' if policy == 'keys' else ('click', g.x, g.y))
                    reaction = 7 if expert else 12
            if g.mode == 'play':
                g.tick()
            if active > 12000:
                raise AssertionError((index, g.pack, point))
        assert g.mode in ('camp', 'dawn'), (index, g.pack, g.message)
        totals.append((active-1, waiting, g.clock))
        print(index+1, m.name, g.hits, g.shots, *[round(t/FPS, 1) for t in totals[-1]], g.lives, flush=True)
    assert g.mode == 'dawn'
    assert sum(t[2] for t in totals) == g.record.ticks
    print('total', g.record.hits, g.record.shots,
          *[round(sum(c)/FPS, 1) for c in zip(*totals)], 'wall', round(monotonic()-start, 2))
    return totals


if __name__ == '__main__':
    for policy in ('keys', 'mouse', 'snap'):
        with TemporaryDirectory() as folder:
            run(folder, policy)
