"""Repeatable balance probes. Rain policies see only recent droplet locations."""
from collections import Counter, deque
from random import Random

from hunt import Game
from shapes import NAMES


def guess(g):
    # Estimate the midpoint of the densest 21-column patch of fresh water.
    points = [(x, y) for x, y, _, _, life in g.storm.spray if life >= 5]
    if not points:
        return None
    counts = Counter(round(x) for x, _ in points)
    center = max(range(120), key=lambda x: sum(counts[k] for k in range(x-10, x+11)))
    area = [(x, y) for x, y in points if abs(x-center) <= 11]
    if not area:
        return None
    offset = (9, 5, 5, 8, 16)[g.stage]
    return (round(sum(x for x, _ in area)/len(area)),
            round(sum(y for _, y in area)/len(area))+offset)


def run(seed, strategy, delay=0, jitter=0):
    rng = Random(1000+seed)
    g = Game(seed)
    g.start(strategy == 'demo')
    history = deque(maxlen=delay+1)
    history_stage = None
    for tick in range(6000):
        if history_stage != (g.stage, g.mode):
            history.clear()
            history_stage = (g.stage, g.mode)
        if g.mode == 'play' and strategy in ('rain', 'keys'):
            history.append(guess(g) if tick % 3 == 0 else (history[-1] if history else None))
            if len(history) > delay and history[0] and g.elapsed > 15:
                x, y = (v+rng.randint(-jitter, jitter) for v in history[0])
                if strategy == 'keys' and tick % 2 == 0:
                    if abs(x-g.x) > 2:
                        g.key('left' if x < g.x else 'right')
                    if abs(y-g.y) > 1:
                        g.key('up' if y < g.y else 'down')
                if tick % 21 == 0:
                    if strategy == 'rain':
                        g.key(('click', x, y))
                    elif abs(x-g.x) < 9 and abs(y-g.y) < 7:
                        g.key('space')
        if strategy == 'spam' and tick % 10 == 0:
            g.key('space')
        g.tick()
        if g.mode in ('won', 'lost'):
            return g
    raise AssertionError('timeout')


if __name__ == '__main__':
    print('seed policy lag jitter result stage  hits/shots lives seconds')
    for seed, (policy, lag, jitter) in enumerate([
            ('idle', 0, 0), ('spam', 0, 0), ('demo', 0, 0), ('demo', 0, 0),
            ('rain', 0, 0), ('rain', 3, 1), ('rain', 6, 2), ('rain', 10, 3),
            ('rain', 15, 5), ('keys', 0, 0), ('keys', 3, 1), ('keys', 6, 2),
            ('keys', 9, 3), ('keys', 12, 4), ('keys', 15, 6)]):
        g = run(seed, policy, lag, jitter)
        print(seed, policy, lag, jitter, g.mode, NAMES[g.stage],
              f'{g.hits}/{g.shots}', g.lives, round(g.clock/30, 1), flush=True)
