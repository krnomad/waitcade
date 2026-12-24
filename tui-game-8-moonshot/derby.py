"""MOONSHOT. Time in seconds, coordinates in strike-zone steps, +y down."""
from dataclasses import dataclass, replace
from math import sin, pi, hypot
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import random

from league import Checkpoint, Season, TOTAL


def clamp(x, lo=0., hi=1.):
    return max(lo, min(hi, x))


class Records:
    def __init__(self, path=None):
        self.path = path
        self.hr = self.longest = 0
        self.error = False
        if path:
            try:
                data = json.loads(path.read_text(encoding='utf8'))
                h, d = data['hr'], data['longest']
                if type(h) is int and type(d) is int and 0 <= h <= 10 and 0 <= d <= 250:
                    self.hr, self.longest = h, d
            except (OSError, ValueError, TypeError, KeyError):
                pass

    def record(self, hr, longest):
        if hr <= self.hr and longest <= self.longest and not self.error:
            return
        self.hr, self.longest = max(hr, self.hr), max(longest, self.longest)
        if self.path:
            tmp = None
            try:
                with NamedTemporaryFile('w', dir=self.path.parent, delete=False) as f:
                    tmp = Path(f.name)
                    json.dump(dict(hr=self.hr, longest=self.longest), f)
                tmp.replace(self.path)
                self.error = False
            except OSError:
                self.error = True
                if tmp:
                    try:
                        tmp.unlink(missing_ok=True)
                    except OSError:
                        pass


NAMES = ('루키', '파이어볼러', '마술사', '잠수함', '전설의 투수')
TIPS = ('가운데 그대로! 금빛 칸에서 SPACE', '글러브 쪽으로 미리 이동',
        '크게 휘어 떨어지는 끝을 보세요', '낮게 출발해 떠오릅니다',
        '멈칫해도 공이 떠난 뒤에 집중')
MOVES = {'left':(-1,0), 'right':(1,0), 'up':(0,-1), 'down':(0,1)}
# Position of the hand on the release frame, in the stadium's 120 x 72 view.
HANDS = ((57,26), (59,22), (55,28), (55,38), (56,25))
CX, CY, DX, DY = 64, 50, 10, 6
TURN = .105  # Visual lead-in. Swing input and contact score are latched immediately.


def location(x, y):
    return (('왼쪽', '', '오른쪽')[x+1] + (' 위', '', ' 아래')[y+1]).strip() or '중앙'


@dataclass(frozen=True)
class Pitch:
    kind: int
    x: int
    y: int
    speed: int
    wind: float
    bend: float = 0
    drop: float = 0
    chance: bool = False
    scout: float = 10.
    tolerance: float = 1.

    @property
    def slow(self):
        # Stretch screen time, preserving spin, arc and velocity at contact.
        return 1.25 if self.chance else 1.

    @property
    def flight(self):
        return 171 / self.speed * self.slow

    @property
    def ideal(self):
        return self.wind + self.flight

    @property
    def reveal(self):
        if self.chance or self.kind==0:
            return 0.
        if self.scout < self.wind:
            return self.scout
        if self.kind==1:
            return self.wind-.42
        # Even a two-key corner gets a complete aiming beat before the swing.
        return min(self.wind+.12*self.flight, self.ideal-1.25)

    @property
    def window(self):
        normal = .45 if self.kind==0 else .405 * (140/self.speed)**.45
        return normal*self.slow*self.tolerance

    @property
    def lead(self):
        # Keep the cue useful for a player reacting to the text on screen.
        return .19 if self.kind==0 else .195

    def position(self, u):
        """Screen path from hand to plate. Continue through the late swing window."""
        x0, y0 = HANDS[self.kind]
        # Bend a little earlier on fast deliveries. Avoid double-penalizing an
        # early swing for both time and a ball still far from its marked course.
        if .5 < u < 1 and self.kind:
            u += .078*clamp((self.speed-105)/45)*sin((u-.5)*2*pi)**2
        along = u * (.66 + .34*u)
        if u > .65:
            # Hermite join to the plate, with matched speed on either side of it.
            t = clamp((u-.65)/.35)
            along = (.57265*(1-3*t*t+2*t**3) + .3857*t*(1-t)**2
                     + 3*t*t-2*t**3 + .0945*(t**3-t*t) + .27*max(0,u-1))
        curve = sin(pi*clamp(u))**3
        x = x0 + (CX + self.x*DX - x0)*along + self.bend*curve
        y = y0 + (CY + self.y*DY - y0)*along + self.drop*curve
        return x, y


def lineup(rng):
    sign = lambda: rng.choice((-1, 1))
    s, f, c, low, last = [sign() for _ in range(5)]
    return [
        Pitch(0, 0, 0, 96, 1.22),
        Pitch(0, s, 0, 96, 1.22),
        Pitch(1, f, -1, 165, .99),
        Pitch(1, -f, rng.choice((0, 1)), 165, .99),
        Pitch(2, c, 1, rng.randint(108, 119), 1.36, -c*13, -9),
        Pitch(2, -c, rng.choice((0, 1)), rng.randint(116, 127), 1.36, c*15, -6),
        Pitch(3, 0, -1, 132, 1.13, -low*4, 13),
        Pitch(3, low, rng.choice((-1, 0)), rng.randint(139, 148), 1.13, low*6, 12),
        Pitch(4, last, sign(), rng.randint(108, 126), rng.uniform(1.54, 1.99), -last*12, -6),
        Pitch(4, -last, sign(), rng.randint(146, 161), rng.uniform(1.08, 1.55), last*10, 6),
    ]


@dataclass(frozen=True)
class Result:
    name: str
    timing: float
    offset: float
    distance: int
    angle: int
    perfect: bool
    solid: bool
    power: bool
    feedback: str

    @property
    def board(self):
        return self.distance >= 148 and abs(self.angle) <= 13

    @property
    def direction(self):
        return '좌측' if self.angle < -10 else '우측' if self.angle > 10 else '중앙'


def judge(pitch, time, aim, power=False):
    dt = time - pitch.ideal
    t = dt / pitch.window
    x, y = pitch.position((time-pitch.wind)/pitch.flight)
    ex, ey = (x-CX)/DX - aim[0], (y-CY)/DY - aim[1]
    offset = hypot(ex, ey)
    error = hypot(t, offset * (.65 if power else .82))
    angle = round(clamp(60*t + 36*ex + pitch.x*6, -88, 88))
    perfect = abs(t) <= .30 and offset <= .46
    solid = error <= .48
    distance = 0
    if error > 1.07:
        name = '헛스윙'
    elif abs(angle) > 45 or error > .86:
        name = '파울'
        angle = (1 if angle >= 0 else -1)*max(46, abs(angle))
        distance = round(94 - error*55)
    else:
        distance = round((143 if pitch.kind==0 else 132) + (pitch.speed-96)*.21 + (23 if power else 0)
                         - 108*error**1.45 - abs(angle)*.13 - max(0, ey)*10)
        if perfect:
            distance = max(123, distance)
        name = '홈런' if distance >= 111 + 11*(1-abs(angle)/45) else '안타'
    tips = []
    if abs(t) > .30:
        tips.append('너무 빠름' if dt < 0 else '너무 늦음')
    ax, ay = pitch.x - aim[0], pitch.y - aim[1]
    if ax or ay:
        tips.append('조준 이동 ' + location(clamp(ax,-1,1), clamp(ay,-1,1)))
    if not tips:
        tips.append('완벽한 정타!' if perfect else ('좋은 스윙' if solid else '빗맞음'))
    return Result(name, dt, offset, distance, angle, perfect, solid, power, ' / '.join(tips))


class Game:
    """Input-driven derby. Demo uses the same keys and exact contact function."""
    def __init__(self, demo=False, seed=None, records=None, checkpoint=None):
        self.book = Checkpoint(checkpoint)
        self.rng = random.Random(seed)
        self.records = records or Records()
        self.clock = 0.
        self.quit = False
        self.start(demo)
        if not demo:
            self.state = 'title'

    def start(self, demo=False, tour=False, attempt=0):
        self.tour = tour
        self.attempt = attempt
        self.demo, self.paused = demo, False
        self.pitches = list(self.season.pitches(attempt)) if tour else lineup(self.rng)
        self.history = []
        self.retry_used = False
        self.hr = self.longest = self.charge = 0
        self.old_hr = self.records.hr
        self.old_long = self.records.longest
        self.next_pitch()

    @property
    def season(self):
        return self.book.season

    def open_tour(self):
        self.start(tour=True)
        if self.season.index==TOTAL:
            self.state = 'champion'
        elif self.season.reward:
            self.state = 'train'
        elif self.season.index:
            self.state = 'brief'

    def finish_match(self):
        self.stats = self.season.stats(self.history,self.pitches)
        self.report = self.season.report(self.stats)
        self.won = self.season.settle(self.stats)
        self.state = 'summary'
        if self.won:
            self.book.save()

    @property
    def stars(self):
        # Each pitcher can award one star even when both pitches are home runs.
        return {self.pitches[i].kind for i,r in enumerate(self.history) if r.name=='홈런'}

    @property
    def new_star(self):
        return (self.state=='result' and self.result.name=='홈런'
                and (len(self.history)%2==1 or self.history[-2].name!='홈런'))

    @property
    def can_retry(self):
        return (self.state=='result' and not self.retry_used and not self.demo
                and self.result.name!='홈런')

    def next_pitch(self, replay=False):
        if self.tour and len(self.history)==10:
            self.finish_match()
            return
        self.stance = 0
        self.aim = (0, 0)
        self.age = 0.
        self.result = None
        self.new = False
        self.state = 'pitch' if len(self.history) < 10 else 'end'
        self.replay = replay
        self.pitch = self.pitches[min(9, len(self.history))]
        if len(self.history)%2 and self.history[-1].name!='홈런':
            self.pitch = replace(self.pitch, chance=True)
        self.start_charge = self.charge

    @property
    def progress(self):
        return (self.age-self.pitch.wind)/self.pitch.flight

    @property
    def delta(self):
        return self.age-self.pitch.ideal

    @property
    def cue(self):
        return -self.pitch.lead <= self.delta <= self.pitch.window*.45

    @property
    def hold(self):
        return TURN + (.20 if self.result.perfect else .025)

    @property
    def duration(self):
        if self.can_retry:
            return 2.25
        return {'안타':1.82, '홈런':3.65 if self.result.board else 3.12}.get(self.result.name, 1.48)

    def swing(self, take=False):
        power = self.charge == 2
        r = (Result('지켜봄', self.delta, 0, 0, 0, False, False, False, '금빛 칸에서 SPACE')
             if take else judge(self.pitch, self.age, self.aim, power))
        if self.tour:
            r = self.season.adjust(r,self.stance)
        self.contact = self.pitch.position(self.progress)
        self.hit_clock = self.clock
        self.result = r
        self.history.append(r)
        self.state, self.age = 'result', 0.
        self.charge = (0 if power else self.charge)+1 if r.solid else 0
        if r.name == '홈런':
            self.hr += 1
            self.new = r.distance > (self.longest if self.demo or self.tour else self.records.longest)
            self.longest = max(self.longest, r.distance)
            if not self.demo and not self.tour:
                self.records.record(self.hr, self.longest)

    def key(self, key, bot=False):
        if key == 'q':
            self.quit = True
        elif key == 'm':
            self.start()
            self.state = 'title'
        elif key == 'l' and self.state == 'title':
            self.open_tour()
        elif self.tour and self.state=='champion':
            if key=='n':
                self.book.season = Season(seed=self.rng.randrange(10**9))
                self.open_tour()
        elif self.tour and self.state=='train':
            if key in ('1','2','3'):
                self.season.train(key)
                self.book.save()
                self.open_tour()
        elif self.tour and self.state=='summary':
            if key in ('space','r'):
                if self.won:
                    self.open_tour()
                else:
                    self.start(tour=True,attempt=self.attempt+1)
        elif self.tour and self.state=='brief':
            if key in ('space','r'):
                self.start(tour=True)
        elif self.tour and key=='r':
            self.start(tour=True,attempt=self.attempt+1)
        elif key == 'v' and self.state == 'title':
            self.start(True)
        elif key == 'r' or (key == 'space' and not bot and
                            (self.state in ('title', 'end') or self.demo)):
            self.start()
        elif key in ('p', 'esc') and self.state in ('pitch','result'):
            self.paused = not self.paused
        elif self.paused or (self.demo and not bot):
            return
        elif key == 'z' and self.can_retry:
            # Only non-HRs are replaceable, so no saved record can be rolled back.
            self.retry_used = True
            self.history.pop()
            self.charge = self.start_charge
            self.next_pitch(replay=True)
        elif self.state == 'pitch':
            if self.tour and key in ('j','k','l'):
                self.stance = ('j','k','l').index(key)-1
            elif key in MOVES:
                self.aim = tuple(clamp(a+d,-1,1) for a,d in zip(self.aim,MOVES[key]))
            elif key == 'space' and self.progress >= 0:
                self.swing()
        elif self.state == 'result' and key == 'space' and self.age >= .32:
            self.next_pitch()

    def pilot(self):
        i = len(self.history)
        p = self.pitch
        if self.age >= p.reveal + .11 and self.aim[0] != p.x:
            self.key('left' if p.x < 0 else 'right', True)
        if self.age >= p.reveal + .23 and self.aim[1] != p.y:
            self.key('up' if p.y < 0 else 'down', True)
        if self.delta >= (-.025, .03, -.012, -.19, .21, .035, -.05, .01, -.03, .02)[i]:
            self.key('space', True)

    def update(self, dt):
        if self.paused:
            return
        self.clock += dt
        self.age += dt
        if self.state == 'pitch':
            if self.demo:
                self.pilot()
            if self.state == 'pitch' and self.delta > self.pitch.window*1.22:
                self.swing(True)
        elif self.state == 'result' and self.age >= self.duration:
            self.next_pitch()
        elif self.state == 'end' and self.demo and self.age > 2.6:
            self.start(True)

    def draw(self, w, h):
        from scene import draw
        return draw(self, w, h)
