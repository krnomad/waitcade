"""Eclipse combat. All distances are in a 120 x 64 sky, independent of the TTY."""
from collections import deque
from dataclasses import dataclass
from math import cos, hypot, sin
import random

from guardians import DRAGON, PHOENIX, TIGER, TORTOISE

HEALTH = 6
LIVES = 5
DIRECTIONS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
# Each entry maps a tell to its damaging interval and duration.
SPECIALS = {"rain": ("feathers", .54), "claws": ("slash", .36), "pulse": ("wave", .075)}
IMPACTS = frozenset({"strike", "burn"} | {a for a, _ in SPECIALS.values()})
MOON = 90, 17
SCENE_TIME = 3.85
PULSE_WINDOW = .36


def clamp(x, a=0., b=1.):
    return min(b, max(a, x))


def ease(x):
    x = clamp(x)
    return x*x*(3-2*x)


@dataclass
class Pearl:
    x: float
    y: float
    vx: float
    vy: float
    reflected: bool = False


@dataclass
class Spark:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    tone: str


class Battle:
    def __init__(self, boss=DRAGON, life=LIVES):
        self.boss = boss
        self.scene_time = SCENE_TIME if boss is DRAGON else 2.35
        self.target = (0., 0.)
        self.gap = 0.
        self.t = 0.
        self.hp, self.life, self.phase = HEALTH, life, 1
        self.x, self.y = 83., 43.
        self.dx = self.dy = self.fly = 0.
        self.heading = (-1, 0)
        self.guard = self.recharge = self.dash = self.cool = self.invulnerable = 0.
        self.impact = self.hurt = self.freeze = self.counter = 0.
        self.trail = deque(maxlen=22)
        self.sparks = []
        self.rng = random.Random(183)
        self.shot = None
        self.action, self.timer = 'rest', .55
        self.serial = self.returns = self.dodges = 0
        self.hit_this_attack = False
        self.lanes = []
        self.aim = 0.
        self.scene = self.end = 0.
        self.result = None

    @property
    def head(self):
        # Jaw hinge. A lunge propagates down the neck in the renderer.
        x = 23 + 4*sin(self.t*1.4) + 2*sin(self.t*.61)
        y = 29 + 6*sin(self.t*1.07) + 2*cos(self.t*2.14)
        if self.boss is PHOENIX:
            x, y = 31+4*sin(self.t*1.7), 26+5*sin(self.t*2.8)
        elif self.boss is TIGER:
            x, y = 26+4*cos(self.t*1.6), 30+3*sin(self.t*2)
            if self.action == 'slash':
                x += 10*sin(self.timer/.36*3.14159)
        elif self.boss is TORTOISE:
            x, y = 31+3*sin(self.t), 37+2*cos(self.t*1.7)
        if self.action == "breath":
            u = ease((self.duration-self.timer)*2)
            x += 10*u
            y += (self.aim-4-y)*u
        elif self.action == "burn":
            x += 10 + 9*sin(self.timer/.44*3.14159)
            y = self.aim-4
        elif self.action == "recover":
            u = ease(self.timer/.45)
            x += 10*u
            y += (self.aim-4-y)*u
        if self.scene >= 2.95:
            return 35 + 2*sin(self.scene*4), 33
        if self.scene and self.boss is DRAGON:
            u = ease(self.scene/1.28)
            x += (68-x)*u
            y += (15-y)*u
        if self.action in ('breath','burn','recover'):
            x = min(x, 40)
        return x-self.impact*10, y

    @property
    def mouth(self):
        x, y = self.head
        if self.boss is TIGER:
            return x+8, y+8
        return x+14, y+4

    @property
    def near_fire(self):
        if self.shot and not self.shot.reflected:
            p = self.shot
            closing = (self.x-p.x)*p.vx + (self.y-p.y)*p.vy
            return closing >= 0 and hypot(p.x-self.x, p.y-self.y) <= 7 + .32*hypot(p.vx, p.vy)
        return False

    @property
    def hazard(self):
        if self.action in ("storm", "strike"):
            return min(abs(x-self.x) for x in self.lanes) <= 5
        if self.action in ("breath", "burn"):
            return abs(self.y-self.aim) <= 6
        if self.action in ('rain', 'feathers'):
            return abs(self.x-self.target[0]) > self.gap
        if self.action in ('claws', 'slash'):
            return self.in_claws(self.x, self.y)
        if self.action in ('pulse', 'wave'):
            return not self.invulnerable
        return False

    def in_claws(self, x, y):
        dx, dy = x-self.target[0], y-self.target[1]
        return abs(abs(dy)-abs(dx)*.68) <= self.gap

    def key(self, key):
        if self.scene or self.result:
            return
        if key in DIRECTIONS and not self.dash:
            self.heading = DIRECTIONS[key]
            self.dx, self.dy = self.heading
            self.fly = .19
        elif key == "x" and not (self.cool or self.guard):
            self.dx, self.dy = self.heading
            self.dash, self.cool, self.fly = .17, .88, 0.
            # A timed dash rides the crest until the short wave has passed.
            riding = self.action == 'pulse' and self.timer <= PULSE_WINDOW
            self.invulnerable = max(self.invulnerable, .46 if riding else .29)
            self.burst(self.x, self.y, 13, 'ice')
        elif key == "space" and not (self.recharge or self.dash):
            self.guard, self.recharge = .34, .78

    def burst(self, x, y, count, tone):
        for _ in range(count):
            a = self.rng.random()*6.283
            v = self.rng.uniform(7, 42)
            self.sparks.append(Spark(x, y, cos(a)*v, sin(a)*v,
                                     self.rng.uniform(.18, .63), tone))

    def hit(self):
        if self.invulnerable:
            return
        self.life -= 1
        self.hit_this_attack = True
        self.invulnerable, self.hurt, self.freeze = 1.05, .35, .095
        self.burst(self.x, self.y, 36, 'red')
        if not self.life:
            self.result = "lost"

    def attack(self):
        order = self.boss.pattern[self.phase-1]
        self.action = order[self.serial % len(order)]
        self.serial += 1
        self.hit_this_attack = False
        self.duration = self.timer = (1.12, .93, .78)[self.phase-1]
        if self.action == 'storm':
            self.lanes = [self.x]
            if self.phase > 1:
                self.lanes.extend(x for x in (self.x-27, self.x+27) if 0 <= x <= 120)
            if self.phase == 3:
                self.lanes.extend(x for x in (self.x-54, self.x+54) if 0 <= x <= 120)
        elif self.action == 'breath':
            self.aim = self.y
        elif self.action in SPECIALS:
            self.duration = self.timer = (1.5, 1.32, 1.16)[self.phase-1]
            if self.action == 'rain':
                # The corridor is one dash away, including from either boundary.
                self.target = (self.x+(17 if self.x < 84 else -17), self.y)
                self.gap = 12-1.5*self.phase
            elif self.action == 'claws':
                self.target = (self.x, self.y)
                self.gap = 6+self.phase
            else:
                # A dash spent on the preceding move must have time to recharge.
                self.duration = self.timer = max(1.35, self.timer)

    def release(self):
        if self.action in ('rest', 'recover'):
            self.attack()
        elif self.action == 'fire':
            x, y = self.mouth
            dx, dy = self.x-x, self.y-y
            seconds = max(.74, hypot(dx, dy)/(30+5*self.phase))
            self.shot = Pearl(x, y, dx/seconds, dy/seconds)
            self.action = "flight"
            self.timer = seconds+.32
            self.burst(x, y, 17, 'red')
        elif self.action in SPECIALS:
            self.action, self.timer = SPECIALS[self.action]
        elif self.action == 'storm':
            self.action, self.timer = 'strike', .25
        elif self.action == 'breath':
            self.action, self.timer = 'burn', .44
        else:
            self.shot = None
            if self.action in IMPACTS and not self.hit_this_attack:
                self.dodges += 1
            if self.action == 'burn':
                self.action, self.timer = 'recover', .45
            else:
                self.action, self.timer = 'rest', .36

    def damage_boss(self):
        self.shot = None
        self.hp -= 1
        self.burst(*self.head, 52, 'gold')
        self.impact, self.freeze = .35, .09
        self.action, self.timer = 'rest', .57
        if self.hp == 4:
            self.phase, self.serial = 2, 0
        elif self.hp == 2:
            self.scene = .0001
            self.trail.clear()
        elif not self.hp:
            self.result = 'won'

    def projectile(self, dt):
        p = self.shot
        if p.reflected:
            x, y = self.head
            d = hypot(x-p.x, y-p.y)
            if d < 4:
                self.damage_boss()
                return
            p.vx, p.vy = 105*(x-p.x)/d, 105*(y-p.y)/d
        p.x += p.vx*dt
        p.y += p.vy*dt
        if not p.reflected:
            d = hypot(p.x-self.x, p.y-self.y)
            if self.guard and d <= 8:
                p.reflected = True
                self.timer = 2.
                self.returns += 1
                self.guard, self.freeze, self.counter = 0., .105, .42
                self.burst(p.x, p.y, 42, 'ice')
            elif d <= 3.5 and not self.invulnerable:
                self.hit()
                self.shot = None
                self.timer = .5

    def update(self, dt, auto=False):
        # Small steps preserve parries, particles and hit-stop on a slow terminal.
        while dt > 1e-9:
            step = min(dt, 1/120)
            dt -= step
            if self.freeze:
                self.freeze = max(0., self.freeze-step)
                continue
            if auto:
                self.pilot()
            self.step(step)

    def step(self, dt):
        self.t += dt
        for name in ("guard", "recharge", "cool", "invulnerable", "impact", "hurt", "counter"):
            setattr(self, name, max(0., getattr(self, name)-dt))
        for s in self.sparks:
            s.x += s.vx*dt
            s.y += s.vy*dt
            s.vy += 32*dt
            s.life -= dt
        self.sparks = [s for s in self.sparks if s.life > 0]
        if self.result:
            self.end += dt
            if self.result == 'won' and self.end < 1.2 and self.rng.random() < .25:
                self.burst(self.rng.randrange(120), self.rng.randrange(15, 54), 12, 'gold')
            return
        if self.scene:
            self.scene += dt
            if self.scene >= self.scene_time:
                self.phase, self.scene, self.serial = 3, 0., 0
                self.guard = self.recharge = self.cool = self.fly = self.dash = 0.
                self.action, self.timer = 'rest', .75
            return
        self.trail.append((self.x, self.y, self.dash))
        distance = 101*min(dt, self.dash) + 39*min(dt, self.fly)
        self.dash = max(0., self.dash-dt)
        self.fly = max(0., self.fly-dt)
        self.x = clamp(self.x+self.dx*distance, 55, 114)
        self.y = clamp(self.y+self.dy*distance, 6, 58)
        self.timer -= dt
        if self.timer <= 0:
            self.release()
        if self.shot:
            self.projectile(dt)
        if self.action in IMPACTS and self.hazard:
            self.hit()

    def pilot(self):
        # The demonstration uses normal key inputs and collisions only.
        if self.scene or self.result:
            return
        if self.near_fire and not self.recharge:
            self.key('space')
        if self.action == 'pulse' and self.timer <= .14:
            self.key('x')
        if self.action in ('storm', 'breath', 'rain', 'claws') and self.hazard and self.timer < .55:
            if not (self.fly or self.dash):
                if self.action == 'rain':
                    self.key('right' if self.target[0] > self.x else 'left')
                elif self.action == 'storm':
                    self.key('left' if self.x > 83 else 'right')
                else:
                    self.key('up' if self.y > 33 else 'down')
                self.key('x')
