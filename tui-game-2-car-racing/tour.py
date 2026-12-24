"""Championship. Only committed sector results survive a restart."""
from dataclasses import asdict, dataclass, replace
import json
from math import ceil, pi, sin
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

from race import Car, LANE, Race

# Region, scenery, distances, turn sequences (+ right), missions, road, traffic spacing.
# Each digit is a bend strength. Uppercase letters are left turns of equal strength.
STAGES = (
    ("귤빛 해안", "노을 해안", (2400,2700,2800), ("4D5C4","EF5D6","5F5E6D"), "추시추", "건조", 200),
    ("적암 고개", "붉은 협곡", (2800,3000,2600), ("G6F7G5","7H6G5G7","F67H7F"), "시추전", "모래", 182),
    ("유리 항만", "유리 항만", (3100,2700,3200), ("56G7H6","G76F6G","7F7H6G7"), "추전시", "젖음", 145),
    ("솔빛 산맥", "솔빛 산맥", (3000,3200,2800), ("H7G67H6","78G7H7G8","I7H8G7H"), "전시추", "건조", 176),
    ("달빛 염전", "달빛 염전", (3400,2900,3100), ("6G7F78G","H86H7F","67I8G7H"), "시전시", "젖음", 164),
    ("자정 도심", "네온 항구", (2900,3300,3200), ("G78H7G6","87H7G8H7","H7H87G8"), "추시전", "건조", 129),
    ("설원 능선", "설원 능선", (3100,3100,3000), ("8H8G6H7","I87H8G7I","7H89G8H"), "전추시", "눈길", 169),
    ("일출 결승", "새벽 대교", (3100,3200,3600), ("8I7H8I7","H8I78H8G","9H8I87H9I"), "시추결", "젖음", 143),
)
END = 3*len(STAGES)
TUNES = ("기본", "접지", "가속", "충전")
NAMES = ("나", "루나", "진", "리오")
MISSIONS = dict(추="추월", 시="시간 관문", 전="루나 추격", 결="결승 복합전")


@dataclass
class Progress:
    index: int = 0
    branch: int = 0
    tune: int = 0
    seconds: float = 0.
    points: int = 0
    passes: int = 0
    hits: int = 0
    last: int = 0
    speed: float = 0.
    x: float = 0.
    nitro: int = 100
    boost: float = 0.
    gas: float = 0.

    @property
    def pit(self):
        return 0 < self.index < END and self.index % 3 == 0 and not self.tune

    @property
    def table(self):
        # Alternating strengths by sector, double points in the final region.
        scores = [self.points, 0, 0, 0]
        for i in range(self.index):
            for j, pace in enumerate(((9,8,10), (7,9,8), (8,6,7)), 1):
                scores[j] += pace[(i+i//3)%3] * (2 if i >= END-3 else 1)
        return sorted(zip(NAMES, scores), key=lambda pair: -pair[1])

    @property
    def rank(self):
        return 1 + sum(score > self.points for _, score in self.table)


class TourSave:
    def __init__(self, records):
        self.path = records.path.with_name("tour-v1.json")
        self.progress = Progress()
        self.error = self.invalid = False
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            if not isinstance(data, dict) or data.keys() != asdict(Progress()).keys():
                raise ValueError
            p = Progress(**data)
            counts = (p.index, p.tune, p.points, p.passes, p.hits, p.last)
            if (not all(type(v) is int and 0 <= v < 100000 for v in counts)
                    or not 0 <= p.boost <= 2.4 or not 0 <= p.gas <= 2.5
                    or not -1.14 <= p.x <= 1.14 or not 0 <= p.speed <= 290
                    or type(p.nitro) is not int or not 0 <= p.nitro <= 100
                    or p.index > END or p.tune >= len(TUNES)
                    or type(p.branch) is not int or p.branch not in (-1,0,1)
                    or type(p.seconds) not in (float,int) or not 0 <= p.seconds < 1e7):
                raise ValueError
            self.progress = p
        except FileNotFoundError:
            pass
        except (ValueError, TypeError, OSError):
            self.error = self.invalid = True

    def save(self, progress):
        self.progress = progress
        if self.invalid:
            return
        tmp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=self.path.parent, delete=False) as f:
                tmp = Path(f.name)
                json.dump(asdict(progress), f)
            tmp.replace(self.path)
            self.error = False
        except OSError:
            self.error = True
            if tmp:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass


class Tour(Race):
    def __init__(self, progress):
        super().__init__()
        self.progress = progress
        self.region, self.stage = divmod(progress.index, 3)
        name, self.road, lengths, patterns, goals, surface, spacing = STAGES[self.region]
        self.name = name
        self.length = lengths[self.stage]
        self.goal = goals[self.stage]
        self.surface = surface if self.stage or self.region == 6 else "건조"
        mountain = progress.branch < 0
        self.spacing = spacing + (38 if mountain else -20 if progress.branch else 0)
        self.drift_factor *= {"건조":1, "모래":1.09, "젖음":1.15, "눈길":1.23}[self.surface]
        if progress.tune == 1:
            self.drift_factor *= .72
        if progress.tune == 2:
            self.accel_factor = 1.45
        self.speed, self.x, self.nitro = progress.speed, progress.x, progress.nitro
        self.boost, self.gas = progress.boost, progress.gas
        self.spawn_at = 50
        rng = Random(917*progress.index + progress.branch)
        self.turns = []
        pattern = patterns[self.stage]
        step = (self.length-340)/len(pattern)
        for i, code in enumerate(pattern):
            k = int(code) if code.isdigit() else 64-ord(code)
            start = 100 + step*i + rng.uniform(0, .12)*step
            if mountain:
                k = -k * 1.25
            self.turns.append((start, start+step*rng.uniform(.68,.88), k/10))
        self.oil = [(d+rng.randrange(90), rng.randrange(-1,2))
                    for d in range(480, self.length-370, 680-47*self.region)]
        self.target = int((self.length-400)/self.spacing * (.42+.035*self.region))
        self.time = self.length*3.6/(137+5*self.region) + (4 if not self.stage else 0)
        if self.goal == "결":
            self.time = 63.
        self.free = self.goal not in "시결"
        self.lead = 125 + self.region*12
        self.rival_speed = 149 + 4*self.region
        self.gates = [(int(self.length*f), rng.choice((-1,1))) for f in (.31,.68)] if not self.free else []
        self.bonus = 0

    @property
    def local(self):
        return self.distance

    @property
    def left(self):
        return self.length-self.distance

    @property
    def slick(self):
        for d, lane in self.oil:
            if self.distance < d <= self.distance+115:
                return d-self.distance, lane

    def curve(self, ahead=0):
        d = self.distance+ahead
        for start, end, k in self.turns:
            if start < d < end:
                return k*sin(pi*(d-start)/(end-start))
        return 0.

    def spawn(self):
        if self.distance < self.spawn_at or self.left < (490 if not self.stage else 340):
            return
        i = self.serial
        rng = Random(self.progress.index*10000 + i)
        lane = rng.choice((-1,0,1))
        turn = 0
        if rng.random() < .18+.075*self.region:
            turn = -lane or rng.choice((-1,1))
        speed = rng.randrange(73, 100+self.region*3)
        # City and final pack traffic: paired cars hold their lanes, leaving one exit.
        if self.region in (5, 7) and i%6 == 3:
            other = rng.choice([side for side in (-1,0,1) if side != lane])
            self.cars.append(Car(150, other*LANE, speed, 1+(i+2)%4))
            turn = 0
        self.cars.append(Car(150, lane*LANE, speed, 1+i%4, direction=turn))
        self.serial += 1
        self.spawn_at = self.distance+self.spacing*rng.uniform(.83,1.17)

    @property
    def gap(self):
        # Luna eases off through the middle and sprints toward the line.
        d = self.elapsed*self.rival_speed/3.6
        return self.lead + d - 95*sin(pi*min(1, d/(self.length-self.lead))) - self.distance

    @property
    def objective(self):
        labels = []
        if self.goal in "추결":
            labels.append(f"추월 {self.passes}/{self.target}")
        if self.goal in "전결":
            labels.append(("추격 " if self.gap > 0 else "선두 ") + f"{ceil(abs(self.gap))}m")
        if not self.free:
            labels.append(f"{ceil(self.time)}초")
        return "  ".join(labels)

    def pass_message(self, close):
        charge = (50 if close else 34) + (17 if self.progress.tune == 3 else 0)
        self.tell(f"추월  충전 +{charge}%", .65)

    def drive(self, dt):
        passes = self.passes
        super().drive(dt)
        if self.progress.tune == 3 and self.passes > passes:
            self.nitro = min(100, self.nitro+17*(self.passes-passes))
        if self.gates and self.distance >= self.gates[0][0]:
            _, side = self.gates.pop(0)
            if self.x*side > .22:
                self.time += 4
                self.bonus += 1
                self.tell("관문 성공  +4초", 1.5)
            else:
                self.tell("보너스 관문 놓침")

    def checkpoint(self):
        self.distance = self.length
        self.done = True
        self.won = ((self.goal not in "추결" or self.passes >= self.target)
                    and (self.goal not in "전결" or self.gap <= 0))

    def advance(self):
        assert self.won
        p = self.progress
        branch = (-1 if self.x < 0 else 1) if self.fork else p.branch
        pace = self.length*3.6/self.elapsed
        award = 5 + sum(pace >= v for v in (165,185,205,225)) + int(not self.hits)
        award += int(branch < 0 and self.stage > 0) + self.bonus
        if self.region == len(STAGES)-1:
            award *= 2
        return replace(p, index=p.index+1, seconds=p.seconds+self.elapsed,
                       points=p.points+award, last=award, hits=p.hits+self.hits,
                       passes=p.passes+self.passes, branch=0 if self.stage==2 else branch,
                       boost=0. if self.stage==2 else self.boost,
                       gas=0. if self.stage==2 else self.gas,
                       speed=0. if self.stage==2 else self.speed,
                       nitro=100 if self.stage==2 else self.nitro,
                       x=0. if self.stage==2 else self.x,
                       tune=0 if self.stage==2 else p.tune)
