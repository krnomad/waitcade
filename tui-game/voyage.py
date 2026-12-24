"""Five seas. Only completed watches advance the expedition checkpoint."""
from waitcade_i18n import tr
import json
from math import sin
from tempfile import NamedTemporaryFile
from pathlib import Path

from ocean import Trip, Fish, SPECIES, DURATION

SEAS = (
    (tr('달맞이 만'), tr('잔잔한 순류'), (6, 15, 24), (9, -11, 13)),
    (tr('노을 암초'), tr('오른쪽 급류 · 중층 역류'), (5, 13, 22), (15, -17, 10)),
    (tr('비취 해협'), tr('주기적인 가속과 감속'), (7, 16, 25), (-12, 14, -16)),
    (tr('빙하 골짜기'), tr('어군이 위아래로 출렁임'), (5, 14, 23), (14, 10, -18)),
    (tr('월식 해구'), tr('맥동하는 역류와 너울'), (7, 15, 25), (-16, 18, -20)),
)
LAYERS = (tr('수면'), tr('중층'), tr('심해'))
GEAR = (tr('넓은 바늘'), tr('감속 미끼'), tr('별빛 미끼'))
EFFECT = (tr('좌우 판정 +2'), tr('어군 속도 30% 감소'), tr('희귀종이 두 배로 출현'))
# Each order repeats for additional pearls. Numbers indicate lanes, letters
# indicate specific species (a..i), * any, ? rare, + consecutive successes.
ORDERS = (
    (tr('첫 배달'), "*", 12), (tr('은빛 물결'), "0", 12), (tr('산호 조사'), "1", 11), (tr('두 바구니'), "01", 7),
    (tr('노을 식당'), "b", 6), (tr('깊은 우편'), "2", 10), (tr('짝꿍 배달'), "12", 6), (tr('산호 잔치'), "e0", 4),
    (tr('별빛 수집'), "?", 10), (tr('별복 추적'), "c", 7), (tr('빛의 날개'), "f", 6), (tr('해협 횡단'), "012", 5),
    (tr('얼음 사슬'), "+", 5), (tr('고래의 노래'), "h", 6), (tr('빙하 왕복'), "201", 5), (tr('무결점 항해'), "+", 7),
    (tr('길잡이 등불'), "g1", 4), (tr('세 빛깔'), "cfi", 3),
    (tr('월식의 문'), "210?", 3), (tr('전설을 깨워라'), "012i", 2),
)


def target(token):
    if token in "*?+":
        return {"*":tr('아무 물고기'), "?":tr('희귀종'), "+":tr('연속 성공')}[token]
    if token.isdigit():
        return LAYERS[int(token)]
    k = ord(token)-97
    return LAYERS[k//3]+" "+SPECIES[k].name


def matches(token, k):
    return (token in "*+" or token == "?" and k%3 == 2
            or token == str(k//3) or token == chr(97+k))


class Voyage:
    def __init__(self, book):
        self.book = book
        self.path = book.path.with_name("voyage.json")
        self.stage = self.pearls = self.gear = self.losses = self.total = 0
        self.catches = [0]*9
        self.error = self.invalid = False
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            vals = [data[key] for key in ("stage", "pearls", "gear", "losses", "total")]
            counts = data["catches"]
            if (not isinstance(counts, list) or len(counts) != 9
                    or not all(type(n) is int and 0 <= n <= 10**12 for n in vals+counts)
                    or vals[0] > len(ORDERS) or vals[2] >= len(GEAR)):
                raise ValueError
            self.stage, self.pearls, self.gear, self.losses, self.total = vals
            self.catches = counts
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError):
            self.error = self.invalid = True
        book.expedition = self.catches

    @property
    def counts(self):
        return [a+b for a,b in zip(self.book.counts, self.catches)]

    @property
    def found(self):
        return sum(bool(n) for n in self.counts)

    @property
    def best(self):
        return self.book.best

    def save(self):
        if self.invalid:
            return
        tmp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=self.path.parent, delete=False) as f:
                tmp = Path(f.name)
                json.dump({k: getattr(self, k) for k in
                           ("stage","pearls","gear","losses","total","catches")}, f)
            tmp.replace(self.path)
            self.error = False
        except OSError:
            self.error = True
            if tmp:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass

    def settle(self, trip):
        if trip.won:
            self.pearls += trip.reward
            self.total += trip.score
            self.stage += 1
            self.losses = 0
        else:
            self.losses += 1
        self.save()


class Watch(Trip):
    reel_speed = 55

    def __init__(self, route):
        self.route = route
        self.index = route.stage
        self.region = self.index//4
        self.name, self.pattern, goal = ORDERS[self.index]
        self.goal = max(1, goal - route.losses*2)
        self.radius = 5.6 + (2 if route.gear == 0 else 0) + min(2, route.pearls//10)*.6 + min(3, route.losses)
        self.layer = self.progress = self.credit = 0
        self.legend = 0
        self.work = self.aim_time = 0
        self.spawn = [0]*3
        super().__init__(route, seed=self.index)
        self.swim(0)

    @property
    def hunt(self):
        return self.index == len(ORDERS)-1 and self.progress >= self.needed and self.fever

    @property
    def token(self):
        if self.hunt:
            return "i"
        return self.pattern[self.progress % len(self.pattern)]

    @property
    def needed(self):
        return len(self.pattern)*self.goal

    @property
    def won(self):
        if self.index == len(ORDERS)-1:
            return self.legend > 0
        return self.progress >= self.needed

    @property
    def reward(self):
        if self.index == len(ORDERS)-1:
            return min(3, self.legend)
        return min(3, self.progress//self.needed)

    @property
    def remaining(self):
        return max(0, DURATION-self.work)

    def finish(self):
        self.done = True

    def register(self, k):
        first = self.route.counts[k] == 0
        self.route.catches[k] += 1
        self.route.save()
        if self.hunt:
            if k == 8:
                self.legend += 1
        elif self.pattern == "+":
            # Bank a full chain even if a later cast misses.
            self.progress = self.longest
        elif matches(self.token, k):
            self.progress += 1
            self.credit = 0
        elif self.token != "i" or self.index != len(ORDERS)-1:
            self.credit += 1
            if self.credit >= 5:
                self.progress += 1
                self.credit = 0
        return first

    def touches(self, f):
        return (f.kind//3 >= self.layer and abs(self.line-f.depth) < 2
                and abs(self.x-f.x) <= self.radius)

    def move(self, direction):
        old = self.target
        super().move(direction)
        if self.target != old:
            self.aim_time = .22

    def change_layer(self, direction):
        layer = max(0, min(2, self.layer + direction))
        if self.layer != layer:
            self.layer = layer
            self.aim_time = .22

    @property
    def active(self):
        return self.motion == 1 or (not self.motion and (self.aim_time > 0 or self.target != self.x))

    def _step(self, dt):
        if self.active:
            self.work += dt

        self.aim_time = max(0, self.aim_time-dt)
        super()._step(dt)

    def speed(self, lane):
        speed = SEAS[self.region][3][lane]
        if self.region in (2,4):
            speed *= 1+.38*sin(self.elapsed*1.3+lane*2)
        return speed*(.7 if self.route.gear == 1 else 1)

    def swim(self, dt):
        for lane, depth in enumerate(SEAS[self.region][2]):
            speed = self.speed(lane)
            gap = 116
            for f in self.school:
                if f.kind//3 != lane:
                    continue
                f.speed = speed
                f.x += speed*dt
                f.level = depth
                if self.region >= 3:
                    f.level += 1.8*sin(self.elapsed*1.8+f.x*.08)
                gap = min(gap, f.x+8 if speed > 0 else 108-f.x)
            if gap >= self.spacing[lane]:
                # A bounded cycle guarantees each species even in deep water.
                cycle = (2,0,2,1) if self.route.gear == 2 or self.fever else (2,0,1,0)
                kind = lane*3 + cycle[self.spawn[lane]%4]
                self.spawn[lane] += 1
                self.school.append(Fish(kind, -8 if speed > 0 else 108, speed, depth))
                self.spacing[lane] = (26,30,32)[lane]+self.rng.randint(-3,3)
        self.school = [f for f in self.school if -8 <= f.x <= 108]
