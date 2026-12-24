"""Moonfin's fishing rules. World coordinates are independent of the terminal."""
from waitcade_i18n import tr
from dataclasses import dataclass
import json
import os
from pathlib import Path
import random
from tempfile import NamedTemporaryFile


@dataclass(frozen=True)
class Species:
    name: str
    points: int
    note: str


SPECIES = (
    Species(tr('민트멸치'), 10, tr('파도가 잠들면 꼬리로 잔물결을 만든다.')),
    Species(tr('살구돔'), 15, tr('볼에 노을이 남아 밤에도 발그레하다.')),
    Species(tr('별복'), 30, tr('별똥별을 삼킬 때마다 점이 하나씩 는다.')),
    Species(tr('라일락잉어'), 20, tr('긴 지느러미로 물속에 편지를 쓴다.')),
    Species(tr('귤동가리'), 25, tr('산호 사이에 귤껍질을 숨겨 둔다.')),
    Species(tr('오로라가오리'), 45, tr('북쪽 하늘의 빛을 날개에 담아 왔다.')),
    Species(tr('루비아귀'), 35, tr('작은 등을 켜고 길 잃은 치어를 안내한다.')),
    Species(tr('얼음고래'), 40, tr('찬 바다의 노래를 기포에 담아 보낸다.')),
    Species(tr('황금용어'), 70, tr('보름달이 뜨는 밤, 비늘 하나를 달에 돌려준다.')),
)
DEPTHS = (6, 15, 24)
DURATION = 60
LEFT, RIGHT = 17, 95


class Logbook:
    def __init__(self, path=None):
        self.path = path or Path(os.environ.get("XDG_DATA_HOME") or
                                 Path.home() / ".local" / "share") / "moonfin" / "log.json"
        self.best = 0
        self.counts = [0] * len(SPECIES)
        self.error = False
        self.expedition = [0] * len(SPECIES)
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            if isinstance(data, dict):
                counts = data.get("counts")
                best = data.get("best")
                if (isinstance(counts, list) and len(counts) == len(SPECIES)
                        and all(type(n) is int and n >= 0 for n in counts)
                        and type(best) is int and best >= 0):
                    self.best, self.counts = best, counts
        except (OSError, ValueError):
            pass

    def save(self):
        tmp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=self.path.parent, delete=False) as f:
                tmp = Path(f.name)
                json.dump(dict(best=self.best, counts=self.counts), f)
            tmp.replace(self.path)
            self.error = False
        except OSError:
            self.error = True
            if tmp:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass

    @property
    def found(self):
        return sum(a+b > 0 for a,b in zip(self.counts, self.expedition))


@dataclass
class Fish:
    kind: int
    x: float
    speed: float

    level: float = None

    @property
    def depth(self):
        return DEPTHS[self.kind // 3] if self.level is None else self.level


class Trip:
    reel_speed = 33

    def __init__(self, book, calm=False, seed=None):
        self.book = book
        self.calm = calm
        self.rng = random.Random(seed)
        self.x = self.target = 55
        self.line = 0
        self.motion = 0  # 1 dropping, -1 reeling, 0 ready
        self.hooked = None
        self.elapsed = 0
        self.done = self.record = False
        self.score = self.streak = self.longest = self.casts = 0
        self.haul = [0] * len(SPECIES)
        self.new = set()
        self.notice, self.notice_time = "", 0
        self.burst = None
        self.school = []
        self.spacing = [25, 32, 33]
        for lane, positions in enumerate(((1, 27, 51, 82), (18, 61, 98), (2, 42, 79))):
            for i, x in enumerate(positions):
                self.school.append(Fish(lane * 3 + (i + lane + 1) % 3, x, self.speed(lane)))

    def speed(self, lane):
        return (10, -13, 16)[lane] * (0.8 if self.calm else 1)

    @property
    def remaining(self):
        return max(0, DURATION - self.elapsed)

    @property
    def fever(self):
        return not self.calm and self.remaining <= 15

    def move(self, direction):
        if not self.done:
            self.target = max(LEFT, min(RIGHT, self.target + direction * 4))

    def cast(self):
        if self.done:
            return
        if self.motion == 0:
            self.casts += 1
            self.motion = 1
        elif self.motion == 1:
            self.motion = -1

    def finish(self):
        if not self.done:
            self.done = True
            if not self.calm and self.score > self.book.best:
                self.record = True
                self.book.best = self.score
                self.book.save()

    def land(self):
        if self.hooked is None:
            self.notice = tr('빈 바늘!  다시 도전해요')
            self.notice_time = 0.85
            self.streak = 0
            return
        k = self.hooked.kind
        fish = SPECIES[k]
        self.hooked = None
        self.streak += 1
        self.longest = max(self.longest, self.streak)
        points = fish.points * min(self.streak, 5) * (2 if self.fever else 1)
        self.score += points
        self.haul[k] += 1
        first = self.register(k)
        if first:
            self.new.add(k)
        self.notice = ("NEW  " if first else "") + f"{fish.name}  +{points}"
        self.notice_time = 1.3
        self.burst = (self.elapsed, self.x, k)

    def register(self, k):
        first = self.book.counts[k] == self.book.expedition[k] == 0
        self.book.counts[k] += 1
        self.book.save()
        return first

    def touches(self, f):
        return abs(self.line - f.depth) < 2 and abs(self.x - f.x) <= 5.6

    def update(self, dt):
        """Substep for accurate hook collisions even on slower terminals."""
        while dt > 0 and not self.done:
            step = min(dt, 1 / 90)
            self._step(step)
            dt -= step

    def _step(self, dt):
        self.elapsed += dt
        self.notice_time -= dt
        self.x += max(-85 * dt, min(85 * dt, self.target - self.x))
        self.swim(dt)
        if self.motion == 1:
            self.line += 24 * dt
            for f in self.school:
                if self.touches(f):
                    self.hooked = f
                    self.motion = -1
                    self.school.remove(f)
                    break
            if self.line >= 28:
                self.motion = -1
        elif self.motion == -1:
            self.line = max(0, self.line - self.reel_speed * dt)
            if self.line == 0:
                self.motion = 0
                self.land()
        if not self.calm and not self.remaining and not self.motion:
            self.finish()

    def swim(self, dt):
        # Keep a steady flow even when several fish are caught in one lane.
        gap = [116.0] * len(DEPTHS)
        for f in self.school:
            f.x += f.speed * dt
            lane = f.kind // 3
            distance = f.x + 8 if f.speed > 0 else 108 - f.x
            gap[lane] = min(gap[lane], distance)
        self.school = [f for f in self.school if -8 <= f.x <= 108]
        for lane, distance in enumerate(gap):
            if distance >= self.spacing[lane]:
                rare = 0.5 if self.fever else 0.22
                kind = lane * 3 + (2 if self.rng.random() < rare else self.rng.randrange(2))
                speed = self.speed(lane)
                self.school.append(Fish(kind, -8 if speed > 0 else 108, speed))
                self.spacing[lane] = (27, 32, 36)[lane] + self.rng.randint(-4, 4)
