"""Campaign controller. Classic mode stays in hunt.Game."""
from dataclasses import asdict, dataclass, replace
from math import sin
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import time_ns

from hunt import Game, FPS, MAG, MOVE
from route import MISSIONS
from shapes import Body, hand, walker
from storm import Storm


# Left palm, right palm and the exposed heart share one rain field.
FINALE = "hoh"


@dataclass
class Record:
    seed: int
    index: int = 0
    shots: int = 0
    hits: int = 0
    ticks: int = 0
    stars: int = 0
    kit: int = 0
    camp: int = 0
    last_accuracy: int = 0

    def valid(self):
        return (all(type(n) is int and 0 <= n < 2**63 for n in asdict(self).values())
                and self.index <= len(MISSIONS) and self.hits <= self.shots
                and self.last_accuracy <= 100 and self.kit < 4 and self.camp < 2 and self.stars <= self.index)


def read_record(folder):
    if folder:
        try:
            for path in sorted(folder.glob('night1-*.json'), reverse=True):
                try:
                    r = Record(**json.loads(path.read_text(encoding='utf8')))
                    if r.valid():
                        return r
                except (OSError, TypeError, ValueError):
                    continue
        except OSError:
            pass


def save_record(folder, record):
    folder.mkdir(parents=True, exist_ok=True)
    # Publish a complete, unique snapshot without replacing any previous file.
    with NamedTemporaryFile(dir=folder, mode='w', delete=False) as f:
        try:
            json.dump(asdict(record), f)
            f.flush()
            os.fsync(f.fileno())
            os.link(f.name, folder / f'night1-{time_ns():020}.json')
        finally:
            os.unlink(f.name)


def creature(i, kind, x, t, scale, drift):
    if kind == 'w':
        b = walker(i, x, t, scale)
    elif kind == 'h':
        b = hand(t, scale*.82, 1 if x >= 60 else -1, x)
    else:
        y = {'c': 44, 'f': 23, 'x': 32, 'b': 33, 'o': 27}[kind]
        b = Body(i, x, y+sin(t*2)*(6 if kind in 'fo' else 2)+drift, scale)
        if kind == 'c':
            b.oval(0, 0, 14, 6)
            for j in (-1, 1):
                b.limb((j*8, 0), (j*15, 8+3*sin(6*t+j)), 3, 1)
        elif kind == 'f':
            b.oval(0, 0, 7, 9)
            for j in (-1, 1):
                b.limb((0, 0), (j*17, -6+7*sin(t*4)), 4, 2)
        else:
            b.oval(0, 0, 13, 12)
            for j in (-1, 1):
                b.oval(j*9, -8, 4, 7)
            if kind == 'o':
                b.oval(0, 0, 20, 15)
        b.finish()
    b.kind, b.id = kind, i
    return b


KITS = ('기본', '확장 탄창', '정밀 조준경', '구조 장갑')
RULES = dict(hunt='소탕', guard='등대 방어', escort='피난선 호위',
             chain='연쇄 사격', cross='교차 사격', siege='거인 결전')


class Night(Game):
    def __init__(self, seed=None, reduced=False, folder=None):
        self.folder = Path(folder) if folder else None
        self.record = read_record(self.folder)
        self.save_error = False
        self.night = False
        super().__init__(seed, reduced)

    def checkpoint(self, record):
        self.record = record
        if self.folder:
            try:
                save_record(self.folder, record)
                self.save_error = False
            except OSError:
                self.save_error = True

    def resume(self):
        self.night = True
        self.paused = self.demo = False
        r = self.record
        if r.index == len(MISSIONS):
            self.mode = 'dawn'
            return
        self.area, self.story, self.mission = MISSIONS[r.index]
        if r.camp:
            self.mode = 'camp'
            return
        self.capacity = MAG + 2*(r.kit == 1)
        self.ammo = self.capacity
        self.lives = 4 + 2*(r.kit == 3)
        self.x, self.y = 60, 30
        self.cool = self.reload = self.feedback = self.clock = 0
        self.effect = None
        self.shots = self.hits = self.pack = 0
        self.quick = 2
        self.side = 1
        self.total = sum(len(p)-p.count('x') for p in self.mission.packs)
        self.spawn()

    def spawn(self):
        self.mode = 'play'
        self.elapsed = 0
        self.flare = self.mission.rule == "guard"
        self.pattern = self.mission.packs[self.pack]
        self.remaining = set(range(len(self.pattern)))
        self.order = [i for i, k in enumerate(self.pattern) if k != 'x']
        self.phase = (self.record.seed+self.record.index*37+self.pack*11) % 103
        if self.pattern == FINALE:
            self.order = [0, 2, 1]
        elif self.mission.rule == 'cross':
            if (self.pack+self.record.index) % 2:
                self.order.reverse()
        elif self.mission.rule != 'siege':
            n = self.phase % len(self.order)
            self.order = self.order[n:]+self.order[:n]
        self.storm = Storm(self.phase)
        self.refresh_night()
        self.storm.prime(self.targets)

    @property
    def wind(self):
        wind = self.mission.wind
        return (-1 if (self.pack+self.elapsed//120)%2 else 1) if wind == 2 else wind

    @property
    def posts(self):
        if not self.mission.cover:
            return ()
        if self.mission.rule == 'cross':
            return (60+20*self.side, 60+40*self.side)
        return tuple(x+9*self.side for x in (20, 60, 100))

    def blocked(self, x, y):
        return y >= 9 and any(abs(x-u) <= 5 for u in self.posts)

    @property
    def ship(self):
        progress = (self.pack+min(1, self.elapsed/360))/len(self.mission.packs)
        return round(12+96*progress), 48

    def friend(self, x, y):
        if self.mission.rule != 'escort':
            return False
        u, v = self.ship
        return (abs(x-u) <= 8 and v <= y <= v+4 or
                0 <= x-u <= 5 and v-9 <= y < v)

    @property
    def ordered(self):
        return self.mission.rule in ('cross', 'chain')

    @property
    def urgent(self):
        return self.mission.rule in ('escort', 'guard')

    def attack_time(self, i):
        first = 4.5 if self.record.index < 20 else 4
        return first+2.8*self.order.index(i)

    @property
    def deadline(self):
        if self.urgent:
            return int(self.attack_time(self.focus)*FPS)
        if self.pattern == FINALE:
            return 12*FPS
        return (9+5*len(self.order))*FPS

    @property
    def focus(self):
        return next(i for i in self.order if i in self.remaining)

    def refresh_night(self):
        t = self.elapsed/FPS
        self.targets = []
        self.storm.wind = self.wind
        # Integrate gusts as a triangle wave so reversals never teleport a body.
        push = 0
        if self.wind:
            u = t % 8
            push = (min(u, 8-u) - 2)*(-1 if self.pack%2 else 1) if self.mission.wind == 2 else self.wind*sin(t*.7)*2
        for i in sorted(self.remaining):
            k = self.pattern[i]
            n = len(self.pattern)
            lane = (i+.5)*120/n
            a = t*(1.45 if k == 'c' else .93)+self.phase+i*2
            radius = (24, 15, 9)[n-1]
            x = lane+radius*sin(a)+push*(3 if k == 'f' else 1.5)
            if not self.record.index and not self.pack:
                x = 60+4*sin(t)
            drift = 0
            if self.urgent and k != 'x':
                pct = min(1, t/self.attack_time(i))
                goal = self.ship[0] if self.mission.rule == 'escort' else 60
                x += (goal-x)*pct**2*.84
                drift = 8*pct
            scale = (1, .91, .81)[n-1]
            if self.pattern == FINALE:
                if k == 'h':
                    x = 60+(i-1)*(34+9*sin(1.5*t+i))
                    scale = 1.08
                else:
                    exposed = len(self.remaining) == 1
                    x = 60+(23 if exposed else 5)*sin(t*1.7)
                    scale = 1.1+.09*sin(t*6)
            b = creature(i, k, x, t+i, scale, drift)
            self.targets.append(b)

    def key(self, key, pilot=False):
        click = isinstance(key, tuple) and key[0] == 'click'
        if not self.night:
            if self.mode in ('title', 'won', 'lost') and (key == 'n' or click):
                if not self.record or self.record.index == len(MISSIONS):
                    self.checkpoint(Record(self.seed % 2**62))
                self.resume()
            else:
                super().key(key, pilot)
            return
        if key in ('q', 'f'):
            super().key(key)
        elif key == 't' and (self.paused or self.mode != 'play'):
            self.night = False
            self.start()
            self.mode = 'title'
        elif self.mode == 'dawn':
            return
        elif self.mode == 'camp':
            if click:
                key = str(1+key[1]//40)
            if key in ('1', '2', '3'):
                self.checkpoint(replace(self.record, kit=int(key), camp=0))
                self.resume()
        elif self.mode == 'fallen':
            if key in ('space', 'r') or click:
                self.resume()
        elif key == 'pause':
            self.paused = not self.paused
        elif self.paused:
            if key == 'r':
                self.resume()
        elif key == 'e':
            self.side *= -1
        elif key == 'r' and self.ammo < self.capacity and not self.reload:
            if self.quick:
                self.quick -= 1
                self.ammo = self.capacity
            else:
                self.reload = 45
        elif key in MOVE or key == 'space' or isinstance(key, tuple):
            super().key(key)

    def damage(self, reason):
        self.lives -= 1
        self.tell(reason+'  -1', 36)
        if self.lives <= 0:
            self.mode = 'fallen'

    def fire(self):
        if not self.night:
            return super().fire()
        if self.reload or self.cool:
            return
        self.shots += 1
        self.ammo -= 1
        self.cool = 10
        if not self.ammo:
            self.reload = 51
        x, y = self.x, self.y
        self.effect = x, y, False, self.clock
        if self.blocked(x, y):
            return self.tell('기둥! E로 사선 전환')
        if self.flare and abs(x-60) <= 4 and 46 <= y <= 53:
            self.flare = False
            self.elapsed = 0
            self.refresh_night()
            return self.tell('등대 점화! 접근 초기화')
        if self.friend(x, y):
            return self.damage('피난선 피격')
        b = next((b for b in self.targets if b.has(x, y)), None)
        if not b:
            return self.tell('빗나감', 12)
        if b.kind == 'x':
            return self.damage('보라 잔상')
        if self.mission.rule == 'cross' and (x < 60) != (self.side == 1):
            return self.tell('반대 수문! E로 전환')
        if self.ordered and b.id != self.focus:
            return self.tell('청록 물방울부터!')
        if b.kind == 'o' and any(i != b.id and i in self.remaining for i in self.order):
            return self.tell('눈을 지키는 적부터!' if self.pattern != FINALE else '심장 봉인! 양손부터!')
        if b.kind in 'bo':
            radius = 5 if self.record.kit != 2 else 8
            if (x-b.x)**2+(y-b.y)**2 > radius**2:
                return self.tell('장갑! 흰 물줄기 끝을 쏴라')
        if self.mission.rule == 'guard' and b.id != self.focus:
            return self.tell('붉은 선두부터!')
        self.hits += 1
        self.remaining.remove(b.id)
        self.targets.remove(b)
        self.storm.shed(b, x)
        self.effect = x, y, True, self.clock
        self.tell('명중', 10)
        if not self.remaining.intersection(self.order):
            self.pack += 1
            if self.pack < len(self.mission.packs):
                self.spawn()
            else:
                r = self.record
                medal = self.hits*5 >= self.shots*4
                self.checkpoint(Record(r.seed, r.index+1, r.shots+self.shots,
                                       r.hits+self.hits, r.ticks+self.clock,
                                       r.stars+medal, r.kit, 1,
                                       self.hits*100//self.shots))
                self.resume()

    def tick(self):
        if not self.night:
            return super().tick()
        if self.paused or self.mode != 'play':
            return
        self.clock += 1
        self.elapsed += 1
        self.feedback = max(0, self.feedback-1)
        self.cool = max(0, self.cool-1)
        if self.reload:
            self.reload -= 1
            if not self.reload:
                self.ammo = self.capacity
        if self.elapsed >= self.deadline:
            self.damage('방어선 돌파')
            self.elapsed = 0
        self.refresh_night()
        self.storm.tick(self.targets)
