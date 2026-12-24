"""SKYHOOK. Coordinates in metres, positive y down. No terminal or wall clock."""
from collections import deque
from math import atan2, cos, degrees, hypot, radians, sin
from typing import NamedTuple

DT = 1 / 120
G = 45
NAMES = ('노을 지붕', '대나무 협곡', '공중 유적', '폭풍 도시', '신들의 정원')
# Approach distances and absolute anchor heights. The same line on every run.
COURSE = (
    ((25,0), (65,1), (69,0), (69,-2)),
    # Keep the short bamboo swings high enough for a full pendulum arc.
    ((58,-2), (60,-2), (76,0), (59,-1), (65,-1)),
    ((77,1), (71,-4), (78,-1), (68,-5)),
    ((59,0), (74,2), (58,-2), (78,2), (63,-2)),
    ((70,0), (74,-4), (77,-6), (73,-9)),
)


class Ring(NamedTuple):
    x: int
    y: int
    stage: int


def course():
    x = 0
    for s, section in enumerate(COURSE):
        for gap, y in section:
            x += gap
            yield Ring(x, y, s)


RINGS = tuple(course())
LAST = len(RINGS)-1
LAUNCH = RINGS[-1].x
DECK = LAUNCH + 99
FLOOR = 12
FINISH = LAUNCH + 260
ANGLES = (30,30,31,23, 22,36,22,28,36, 32,38,28,22, 35,20,36,23,32, 34,37,32,42)

# Optional star paths alternate between high and low arcs.
STARS = {1:20, 5:11, 10:14, 15:10, 19:7}


def clamp(x, a, b):
    return max(a, min(x, b))


class Flight:
    rings, last, launch, finish = RINGS, LAST, LAUNCH, FINISH
    stars_at = STARS
    expedition = False

    def anchor(self, i):
        return self.rings[i]

    def currents(self):
        return 0, 0

    def before_release(self):
        pass

    def __init__(self):
        self.x, self.y = 0., 18.
        self.vx, self.vy = 26., 2.
        self.i = 0
        self.mode = 'air'
        self.t = self.end = 0.
        self.angle = self.length = self.spin = self.reel = 0.
        self.age = self.flash = self.miss = 0.
        self.combo = self.best_combo = self.perfect = self.bonus = 0
        self.peak = self.wind = self.updraft = 0.
        self.stars = set()
        self.spark = 0.
        self.had_target = False
        self.reason = self.grade = ''
        self.trail = deque(maxlen=72)
        self.events = deque(maxlen=6)

    @property
    def ring(self):
        return self.rings[self.i]

    @property
    def speed(self):
        return hypot(self.vx, self.vy)

    @property
    def score(self):
        return max(0, int(self.x)) + self.bonus

    @property
    def reach(self):
        return (34, 34, 32, 29, 31)[self.ring.stage]

    @property
    def target(self):
        dx, dy = self.ring.x-self.x, self.y-self.ring.y
        return (self.mode == 'air' and 0 < dx <= self.reach and dy >= 5
                and hypot(dx, dy) <= (52 if self.i < 4 else 48))

    @property
    def aim(self):
        return ANGLES[self.i]

    @property
    def delta(self):
        return degrees(self.angle)-self.aim

    @property
    def window(self):
        return (11, 9, 8, 7, 8)[self.ring.stage]

    @property
    def cue(self):
        # Lead the centre of the gold arc by human reaction time.
        return self.delta + min(17, degrees(self.spin/self.length)*.19) if self.length else -90

    @property
    def over(self):
        return self.mode in ('lost', 'won')

    def lose(self, reason):
        self.reason = reason
        self.mode = 'lost'

    def tap(self):
        if self.mode not in ('air','swing'):
            return
        if self.target:
            anchor = self.ring
            dx, dy = self.x-anchor.x, self.y-anchor.y
            self.angle = atan2(dx, dy)
            self.length = hypot(dx, dy)
            self.rest = clamp(30+(self.length-38)*.38, 24, 34)
            self.spin = max(12, (dy*self.vx-dx*self.vy)/self.length)
            self.reel = self.age = self.miss = 0.
            self.mode = 'swing'
            self.wind = self.updraft = 0.
            self.events.append((self.t,anchor.x,anchor.y,'hook'))
            return
        if self.mode != 'swing':
            self.miss = .12
            return
        if self.age < .53 and self.cue < 0:
            return  # Ignore a second press during the initial pull.
        self.events.append((self.t,self.x,self.y,'burst'))
        perfect = abs(self.delta) <= self.window
        good = abs(self.delta) <= (25 if self.i < 4 else 20)
        self.combo = self.combo+1 if good else 0
        self.best_combo = max(self.combo,self.best_combo)
        self.perfect += int(perfect)
        self.bonus += (300 if perfect else 100 if good else 0) + 25*self.combo
        self.grade = ('PERFECT' if perfect else 'GOOD' if good else
                      '너무 일찍 놓음' if self.delta < 0 else '너무 늦게 놓음')
        self.flash = .72
        self.had_target = False
        self.wind = 32 if perfect else 16 if good else 0
        self.age = 0.
        self.before_release()
        if self.i == self.last:
            if abs(self.delta) > 21:
                self.lose(self.grade+'  /  마지막 금빛 각도에서 해제')
                return
            self.mode = 'launch'
            # The last gate directs its gust upward even on shallow exits.
            thrust = (50 if perfect else 45) / .15
            gust = radians(max(degrees(self.angle),42 + max(0,-self.delta)*.48))
            self.wind = thrust*cos(gust)
            self.updraft = thrust*sin(gust)
        else:
            self.i += 1
            self.mode = 'air'

    def swing(self):
        # Motorised spool. Limit radial take-up, then ease it to zero.
        self.reel = min(20., max(0., (self.length-self.rest)*6), self.reel+180*DT)
        self.length -= self.reel*DT
        # v = L * theta'. L' = -reel. Tangential acceleration includes
        # the angular momentum term and a speed-limited tow from the ring.
        tow = clamp((46-self.spin)*2.3, -32, 33)
        self.spin += DT*(-G*sin(self.angle)+self.reel*self.spin/self.length+ tow)
        self.angle += self.spin/self.length*DT
        s, c = sin(self.angle), cos(self.angle)
        self.x = self.ring.x+self.length*s
        self.y = self.ring.y+self.length*c
        self.vx = self.spin*c-self.reel*s
        self.vy = -self.spin*s-self.reel*c
        if degrees(self.angle) > (79 if self.i < 4 else 72):
            self.lose('고리를 지나쳤어요  /  금빛일 때 Space로 해제')

    @property
    def rate(self):
        # Scale the wall clock, never the integration step.
        if self.mode == 'launch' and self.age>.15:
            return .38 + .62*clamp((abs(self.vy)-8)/22,0,1)
        return 1.

    def step(self):
        if self.over:
            self.end += DT
            return
        self.age += DT
        self.t += DT
        self.spark = max(0,self.spark-DT)
        self.flash = max(0,self.flash-DT)
        if self.miss and self.target:
            self.tap()
        self.miss = max(0,self.miss-DT)
        self.trail.append((self.x,self.y))
        if self.mode == 'swing':
            self.swing()
        elif self.mode == 'run':
            self.vx += (46-self.vx)*DT*3
            self.x += self.vx*DT
            if self.x >= self.finish:
                self.x = self.finish
                self.mode = 'won'
                self.bonus += 2000 + max(0,int((60-self.t)*100))
        else:
            # The rope imparts no discontinuity on release. A finite gust
            # accelerates the courier during the first 18 free-flight steps.
            if self.age>.15+1e-8:
                self.wind = self.updraft = 0.
            wind, lift = self.currents()
            wind += self.wind
            lift += self.updraft
            self.x += (self.vx+wind*DT/2)*DT
            self.y += (self.vy+(G-lift)*DT/2)*DT
            self.vx += wind*DT
            self.vy += (G-lift)*DT
            self.had_target |= self.target
            if self.mode == 'launch':
                if self.y >= FLOOR and self.vy > 0 and self.x >= self.launch + 99:
                    self.mode,self.y,self.vy,self.age = 'run',FLOOR,0.,0.
                    self.events.append((self.t,self.x,self.y,'land'))
                elif self.y > FLOOR+10 and self.vy > 0:
                    self.lose('착지대에 못 닿았어요  /  금빛 중앙에서 해제')
            elif self.x >= self.ring.x or self.y-self.ring.y > (52 if self.i<4 else 48):
                if '놓음' in self.grade and not self.had_target:
                    self.lose(self.grade+'  /  금빛일 때 해제')
                elif not self.had_target:
                    self.lose('고도가 낮아요  /  앞 고리의 금빛 중앙에서 해제')
                else:
                    self.lose('고리를 놓쳤어요  /  청록색일 때 Space로 연결')
        for i in (self.i-1,self.i):
            if i in self.stars_at and i not in self.stars and hypot(self.x-self.rings[i].x-36,self.y-self.stars_at[i])<=3:
                self.stars.add(i)
                self.events.append((self.t,self.x,self.y,'star'))
                self.bonus += 500
                self.spark = .6
        self.peak = max(self.peak,self.speed)


def pilot(f, delay=0, offset=0):
    """Press only the same button as a human."""
    return ((f.target and (f.i == 0 or f.x >= f.ring.x-f.reach+delay))
            or (f.mode == 'swing' and f.delta >= offset))
