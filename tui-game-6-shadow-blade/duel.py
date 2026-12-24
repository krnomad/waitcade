"""Sword timing in seconds and a 120-unit arena, independent of the display."""
from dataclasses import dataclass
from math import sin, cos, tau
import random


@dataclass(frozen=True)
class Form:
    name: str
    wind: float
    windows: tuple  # time to respond to each flash, empty for a charge
    pose: str


FIRST = Form('발도', 1.05, (.96,), 'draw')
DRAW = Form('발도', .79, (.68,), 'draw')
PACK = Form('포위', .93, (.66,), 'draw')
PAIR = Form('쌍월', .85, (.54, .49), 'twin')
LATE = Form('늦은 내려베기', 1.39, (.44,), 'high')
RUSH = Form('핏빛 돌진', 1.08, (), 'rush')
TRIPLE = Form('삼연참', .74, (.44, .39, .38), 'twin')
QUICK = Form('역수', .52, (.43,), 'draw')
STAGES = (
    ('초입', '문지기', 3, (FIRST, DRAW, DRAW)),
    ('죽림', '다섯 그림자', 5, (PACK,)),
    ('상현', '쌍검 연화', 4, (PAIR, LATE, PAIR, QUICK)),
    ('하현', '귀장 무진', 5, (RUSH, TRIPLE, LATE, RUSH, QUICK, PAIR, TRIPLE)),
)
LIFE = 5
SHEATHE = 1.64
FILM = 2.96
PACK_X = (28, 45, 62, 79, 96)


def clamp(v, lo=0., hi=1.):
    return max(lo, min(hi, v))


def ease(v):
    v = clamp(v)
    return v*v*(3-2*v)


@dataclass
class Particle:
    x: float
    y: float
    dx: float
    dy: float
    life: float
    kind: str


class Duel:
    boss_film_speed = 1.96
    cut_duration = .56

    def __init__(self):
        self.rng = random.Random(68)
        self.t = self.weather = self.freeze = self.end = self.elapsed = 0.
        self.life = LIFE
        self.focus = self.chain = self.best = self.parries = self.cuts = 0
        self.dodges = self.specials = 0
        self.move = self.dash = self.cool = self.lock = self.walk = 0.
        self.dir = 1
        self.last = {}
        self.buffered = None
        self.particles = []
        self.result = self.reason = ''
        self.stage(0)

    def stage(self, n):
        self.level = n
        self.place, self.name, self.hp, self.forms = STAGES[n]
        self.x, self.foe = (11., 30.) if n == 1 else (35., 85.)
        self.serial = self.beat = 0
        self.move = self.dash = self.cool = self.lock = self.walk = 0.
        self.dir = 1
        self.form = self.forms[0]
        self.particles.clear()
        if n == 0:
            self.prepare()
        else:
            self.set_state('enter', 1.25 if n == 1 else 1.42)

    def set_state(self, state, seconds):
        self.state, self.span, self.age = state, seconds, 0.

    @property
    def u(self):
        return clamp(self.age/self.span)

    @property
    def side(self):
        return 1 if self.foe >= self.x else -1

    @property
    def can_cut(self):
        return self.state == 'open' and not self.result

    @property
    def can_special(self):
        if self.result or self.focus != 3:
            return False
        if self.level == 1:
            return self.state in ('wind','flash','open') or self.state=='enter' and self.age>=.66
        return self.level>=2 and self.can_cut

    @property
    def rush_safe(self):
        # Project the dash invulnerability through the instant of contact.
        return abs(self.aim-self.x)>16 or self.cool-(self.span-self.age) > .87-.36

    def through(self):
        self.origin, self.victim = self.x, self.foe
        self.target = clamp(self.foe+self.side*20, 11, 109)
        if abs(self.target-self.foe)<13:
            self.target = self.foe-self.side*16
        self.move = self.dash = self.walk = 0

    def prepare(self):
        self.sheathed = False
        self.form = self.forms[self.serial % len(self.forms)]
        self.serial += 1
        self.beat = 0
        self.early = False
        self.aim = self.x
        self.set_state('wind', self.form.wind)

    def burst(self, x, y, kind, count):
        r = self.rng
        for _ in range(count):
            a = r.random()*tau
            v = r.uniform(10, 52)
            self.particles.append(Particle(x, y, cos(a)*v, -abs(sin(a)*v) if kind == 'water'
                                           else sin(a)*v-6, r.uniform(.18, .56), kind))

    def meet(self):
        # Attackers close the remaining gap on contact, including near the edges.
        self.foe = self.x + 19*self.side
        if self.foe < 8 or self.foe > 112:
            self.foe = self.x - 19*self.side

    def parry(self):
        self.meet()
        self.chain += 1
        self.best = max(self.chain, self.best)
        self.parries += 1
        self.focus = min(3, self.focus+1)
        self.move = self.walk = 0
        self.burst(self.x+10*self.side, 13, 'gold', 46)
        self.freeze = .115
        self.beat += 1
        if self.beat < len(self.form.windows):
            self.set_state('link', .265)
        else:
            self.set_state('open', (.99, .47, .72, .61)[self.level])

    def damage(self, why):
        self.life -= 1
        self.chain = self.focus = 0
        self.reason = why
        self.burst(self.x, 11, 'blood', 32)
        self.freeze = .09
        self.set_state('hurt', .94)
        if not self.life:
            self.result = 'lost'

    def key(self, k):
        if self.result or self.state in ('film', 'clear', 'cut', 'hurt', 'evade'):
            return
        if self.freeze and self.can_cut and k in ('j','f'):
            if self.buffered is None and (k=='j' and self.level!=1 or k=='f' and self.can_special):
                self.buffered = k
            return
        # Require a gap in the stream of repeated presses, including during hit-stop.
        previous = self.last.get(k, -10)
        self.last[k] = self.t
        if k in ('space','x','j','f') and self.t-previous < .23:
            return
        if k == 'f' and self.can_special:
            self.specials += 1
            self.focus = 0
            self.through()
            if self.level==1:
                self.target = 111.
            self.particles.clear()
            self.sheathed = False
            self.set_state('film', FILM)
        elif self.level == 1:
            if k == 'space' and self.focus < 3:
                self.guard()
        elif k == 'j' and self.can_cut:
            self.cuts += 1
            self.hp -= 1
            self.through()
            self.set_state('cut', self.cut_duration)
        elif self.state in ('wind','flash','link','rush') and not self.dash:
            if k in ('a','d'):
                self.dir = 1 if k == 'd' else -1
                self.move = .18
            elif k == 'x' and not self.cool:
                if not self.move:
                    self.dir = self.side
                self.dash, self.cool, self.move = .17, .87, 0.
                self.burst(self.x, 0, 'water', 14)
            elif k == 'space':
                self.guard()

    def guard(self):
        if self.state == 'flash' and not self.lock:
            self.parry()
        elif self.state in ('wind','rush','link'):
            self.early = True
            self.lock = .48

    def pilot(self):
        # Only send keys. Reaction delay, recovery and damage all apply.
        if self.can_special and self.age > (.72 if self.level == 1 else .24):
            self.key('f')
        elif self.can_cut and self.age > .26 and self.level != 1:
            self.key('j')
        elif self.state == 'flash' and self.age > min(.34, self.span*.48):
            self.key('space')
        elif self.state == 'rush' and self.age > .21 and not self.cool:
            self.key('x')
        elif self.state == 'wind' and self.serial == 1 and self.level == 0 and .15 < self.age < .16:
            self.key('d')

    def update(self, seconds, auto=False):
        while seconds > 1e-8:
            dt = min(seconds, 1/120)
            seconds -= dt
            if not self.result:
                self.elapsed += dt
            if self.freeze > 0:
                self.freeze = max(0., self.freeze-dt)
                continue
            if self.buffered:
                self.key(self.buffered)
                self.buffered = None
            if auto and not self.result:
                self.pilot()
            self.step(dt)

    def step(self, dt):
        self.t += dt
        self.age += dt*(self.boss_film_speed if self.state=='film' and self.level>=2 else 1)
        if self.state != 'film' or self.age > SHEATHE:
            self.weather += dt
        for p in self.particles:
            p.x += p.dx*dt
            p.y += p.dy*dt
            p.dy -= 76*dt
            p.life -= dt
        self.particles = [p for p in self.particles if p.life > 0 and p.y >= 0]
        if self.result:
            self.end += dt
            return
        self.cool, self.lock = max(0., self.cool-dt), max(0., self.lock-dt)
        if self.dash or self.move:
            self.x = clamp(self.x+self.dir*(180*min(dt,self.dash)+53*min(dt,self.move)), 11,109)
            self.move, self.dash = max(0.,self.move-dt), max(0.,self.dash-dt)
            self.walk += dt
            if self.walk >= .09:
                self.walk = 0
                self.burst(self.x, 0, 'water', 5)
        s = self.state
        if s == 'wind' and self.form not in (RUSH,PACK):
            goal = clamp(self.x + self.side*(41 if self.form == FIRST else 35),10,110)
            if abs(goal-self.x) < 18:
                goal = self.x - self.side*35
            self.foe += clamp(goal-self.foe, -49*dt, 49*dt)
        elif s == 'flash':
            d = self.foe-self.x
            self.foe -= self.side*clamp(abs(d)-19, 0, 54*dt*ease(self.u))
        elif s == 'cut':
            self.x = self.origin+(self.target-self.origin)*ease(self.age/.22)
            if self.age-dt < .115 <= self.age:
                self.burst(self.foe, 11, 'cut', 27)
                self.freeze = .064
        elif s == 'film':
            self.x = self.origin+(self.target-self.origin)*ease((self.age-.47)/.19)
            if self.age >= SHEATHE and not self.sheathed:
                self.sheathed = True
                self.hp = max(0, self.hp-(5 if self.level == 1 else 2))
                for x in (PACK_X if self.level == 1 else [self.foe]):
                    self.burst(x, 11, 'blood', 16)
                self.burst(self.x, 9, 'gold', 13)
        if self.age+1e-8 < self.span:
            return
        self.expire(s)

    def expire(self, s):
        if s in ('enter','hurt','evade','miss','link'):
            if s == 'link':
                self.early = False
                self.set_state('flash', self.form.windows[self.beat])
            else:
                self.prepare()
        elif s == 'wind':
            if self.form == RUSH:
                self.set_state('rush', .54)
            else:
                self.set_state('flash', self.form.windows[0])
        elif s == 'rush':
            self.foe = clamp(self.aim-self.side*22, 10, 110)
            if self.rush_safe:
                self.dodges += 1
                self.set_state('evade', .54)
            else:
                self.damage('돌진은 패링 불가' if self.early else '붉은 선에서 벗어나세요')
        elif s == 'flash':
            if self.cool > .87-.29:
                self.dodges += 1
                self.set_state('evade', .52)
            else:
                self.meet()
                self.damage('일섬을 놓쳤습니다' if self.level == 1 and self.focus == 3 else
                            '너무 이른 패링' if self.early else '패링이 늦었습니다')
        elif s == 'open':
            if self.level == 1:
                self.prepare()
            else:
                self.set_state('miss', .57)
        elif s in ('cut','film'):
            if self.hp:
                self.prepare()
            else:
                self.set_state('clear', .8 if s == 'cut' else .32)
        elif s == 'clear':
            if self.level == len(STAGES)-1:
                self.finish = self.elapsed
                self.result = 'won'
            else:
                self.stage(self.level+1)
