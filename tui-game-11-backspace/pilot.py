"""Demo driver. Only produces keystrokes. No writes to game state."""
from collections import deque
from engine import FIRST, DIR, distance


def rectangle(g):
    """Choose a rectangle whose interior will intercept the most tokens."""
    x, y = g.pos
    best, route = -1e6, []
    for hor in ('right', 'left'):
        for vert in ('down', 'up'):
            for w, h in ((6, 4), (9, 5), (5, 6), (10, 7), (7, 7)):
                tx = x+DIR[hor][0]*w
                ty = y+DIR[vert][1]*h
                if not g.valid((tx, ty)):
                    continue
                mx, my = (tx+x)/2, (ty+y)/2
                value = -distance((mx,my), (g.w//2,g.h//2))*.14
                for enemy in g.enemies:
                    dx, dy = abs(enemy.x-mx), abs(enemy.y-my)
                    value += max(0, 11-dx-dy)
                    if dx < w/2 and dy < h/2:
                        value += 6
                value -= (w+h)*.28
                if value > best:
                    best = value
                    back = 'left' if hor == 'right' else 'right'
                    up = 'up' if vert == 'down' else 'down'
                    route = [hor]*w+[vert]*h+[back]*w+[up]*h
    return route


class Pilot:
    def __init__(self, pace=3, powers=True):
        self.plan = deque()
        self.wave = 0
        self.pace = pace
        self.powers = powers

    def key(self, g):
        if g.paused:
            return
        if g.mode == 'full' and g.age >= 55:
            return 'clear'
        if g.mode == 'prompt' and g.age < 51:
            return
        if g.mode not in ('play', 'prompt'):
            return
        if self.wave != g.wave:
            self.wave = g.wave
            self.plan.clear()
            if g.wave == 1:
                self.plan.extend(FIRST)
        if g.wave == 1:
            if g.mode == 'prompt' or g.age % 5 == 0:
                return self.plan.popleft()
            return
        if self.powers:
            if 'enter' in g.unlocked and not g.cd['enter'] and any(
                    e.y == g.pos[1] for e in g.enemies) and g.caught:
                return 'enter'
            if 'space' in g.unlocked and not g.cd['space'] and g.contact:
                return 'space'
        if g.age % self.pace == 0 and not g.keys:
            if not self.plan:
                self.plan.extend(rectangle(g))
            return self.plan.popleft()
