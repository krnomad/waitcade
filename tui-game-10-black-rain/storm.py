"""Rain, runoff and ballistic spray. One tick is 1/30 s."""
from random import Random

from shapes import W, H


class Storm:
    def __init__(self, seed):
        self.rng = Random(seed)
        self.wind = 0
        self.frame = 0
        self.drops = []
        self.spray = []
        self.beads = []
        self.floor = []
        self.roof = [H]*W

    def prime(self, bodies):
        for _ in range(42):
            self.tick(bodies)

    def impact(self, b, x, y, wing):
        rand = self.rng.uniform
        direction = 1 if x > b.x else -1
        fast = (wing or getattr(b, "kind", "") == "f") and abs(x-b.x) > 7
        if getattr(b, 'kind', '') == 'x':
            self.beads.append((b.id, (x-b.x)/b.s, (y-b.y)/b.s, direction, 15))
            return
        for _ in range(3 if fast else 1):
            self.spray.append((x, y, rand(-.7, .7)+self.wind*.48+direction*(1.2 if fast else .25),
                               rand(-1.55 if fast else -1, -.25), self.rng.randint(4, 9)))
        # Keep local coordinates so droplets move with a shoulder or wrist.
        self.beads.append((b.id, (x-b.x)/b.s, (y-b.y)/b.s, direction, 15))

    def shed(self, body, hit_x):
        """Release only existing water when its supporting surface vanishes."""
        keep = []
        for bead in self.beads:
            ident, u, v, d, life = bead
            if ident != body.id:
                keep.append(bead)
                continue
            x, y = body.x+u*body.s, body.y+v*body.s
            dx = (x-hit_x)*.05+d*(life%4)*.23
            self.spray.append((x, y, dx, -1.8+life*.09, 9+life%6))
        self.beads = keep

    def flow(self, owners):
        beads = []
        for ident, u, v, d, life in self.beads:
            b = owners.get(ident)
            if b is None or life <= 1:
                continue
            x, y = round(b.x+u*b.s), round(b.y+v*b.s)
            # Follow downhill edges, then travel along a level crest. Detach
            # when a limb swings away faster than the water can follow it.
            if not (0 <= x < W and 0 <= y < H):
                continue
            if getattr(b, 'kind', '') == 'x':
                y -= 1
            elif b.has(x, y):
                if not b.has(x+d, y) and b.has(x, y+1):
                    y += 1
                elif b.has(x+d, y) and not b.has(x+d, y-1):
                    x += d
                elif b.has(x+d, y+1) and not b.has(x+d, y):
                    x, y = x+d, y+1
                elif b.has(x, y-1):
                    y -= 1
                else:
                    y += 1
            elif b.has(x, y+1):
                y += 1
            else:
                self.spray.append((x, y, d*.12, .6, 5))
                continue
            beads.append((ident, (x-b.x)/b.s, (y-b.y)/b.s, d, life-1))
        self.beads = beads

    def tick(self, bodies, wing=False):
        owners = {b.id: b for b in bodies}
        roof = [H]*W
        target = [None]*W
        for b in bodies:
            for x, y in enumerate(b.roof):
                if y < roof[x]:
                    roof[x], target[x] = y, b
        self.roof = roof
        self.floor = [(x, age+1) for x, age in self.floor if age < 6]
        self.spray = [(x+dx, y+dy, dx, dy+.26, life-1)
                      for x, y, dx, dy, life in self.spray if life > 1]
        self.flow(owners)
        rand = self.rng
        for _ in range(27):
            x = rand.randrange(W)
            self.drops.append((x, -rand.random()*2, rand.uniform(1.25, 2.95), rand.randrange(5)))
        drops = []
        self.frame += 1
        for x, y, speed, shade in self.drops:
            if self.wind and self.frame % 2:
                x = (x+self.wind) % W
            edge = roof[x]
            if y+speed < edge:
                drops.append((x, y+speed, speed, shade))
            elif y <= edge:
                if target[x]:
                    self.impact(target[x], x, edge, wing)
                elif shade > 2:
                    self.floor.append((x, 0))
        self.drops = drops
