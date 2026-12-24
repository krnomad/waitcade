"""Run deterministic, headless sessions. One update per real game tick."""
import random
from collections import Counter
from engine import Game, DIR
from pilot import Pilot


def session(seed, size, style, verbose=False):
    rng = random.Random(seed)
    g = Game(*size, seed=seed)
    pilot = Pilot({'fast': 2, 'slow': 5, 'careful': 4}.get(style, 3),
                  style != 'loops')
    events = Counter()
    for frame in range(30*300):
        if g.wave > 1 and style in ('idle', 'spam', 'random') and g.mode == 'play':
            key = None
            if style == 'spam':
                key = rng.choice(['bs','tab','enter','space','clear'])
            if style == 'random' and frame%4 == 0:
                key = rng.choice(list(DIR))
        else:
            key = pilot.key(g)
        if key:
            g.press(key)
        old = g.mode
        hp = g.hp
        g.step()
        if hp > g.hp:
            events[g.wave] += 1
        if verbose and old != g.mode:
            print(round(frame/30,2), g.mode, g.wave, g.hp, g.kills, g.captures, g.score)
        if g.mode in ('lost','won'):
            break
    return g.mode, g.wave, round(frame/30,1), g.hp, g.captures, g.largest, g.score, dict(events)


if __name__ == '__main__':
    print('seed size style result wave seconds HP loops max_area score hits_by_wave')
    for i in range(32):
        size = (38,18) if (i+i//8)%2 == 0 else (58,30)
        style = ('idle','spam','random','fast','demo','loops','careful','slow')[i%8]
        print(i, size, style, *session(i, size, style))
