"""BACKSPACE. All time is measured in 30 Hz ticks, including the replay."""
from collections import deque
from dataclasses import dataclass
import random

FPS = 30
DIR = {'right': (1, 0), 'down': (0, 1), 'left': (-1, 0), 'up': (0, -1)}
QUOTA = (0, 1, 3, 5, 6, 8, 10, 12)
PURGE = (3, 6, 7)
COOLDOWN = {'bs': 90, 'enter': 150, 'tab': 180, 'space': 270}
LESSONS = {
    'bs': 'Backspace   지나온 길을 지우며 후퇴',
    'enter': 'Enter   커서와 같은 줄의 적을 삭제',
    'tab': 'Tab   진행 방향의 빈 곳으로 점프 · 선이 끊깁니다',
    'space': 'Space   원 안의 적을 멈추고 몸을 보호',
}
MAX_HP = 5
FIRST = ['right', 'right', 'down', 'down', 'left', 'left', 'up', 'up']


def inside(loop):
    """Strict interior lattice sites of a simple unit-edge orthogonal loop.

    The closing edge is implicit. Use half-open vertical crossings at vertices,
    then remove horizontal edges and any other boundary points.
    """
    rows = {}
    for (x, y), (_, v) in zip(loop, loop[1:] + loop[:1]):
        if y != v:
            rows.setdefault(min(y, v), []).append(x)
    area = set()
    for y, xs in rows.items():
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            area.update((x, y) for x in range(a + 1, b))
    return area.difference(loop)


def add(p, v, n=1):
    return p[0]+v[0]*n, p[1]+v[1]*n


def distance(p, q):
    return abs(p[0]-q[0])+abs(p[1]-q[1])


@dataclass
class Enemy:
    word: str
    x: int
    y: int
    wait: int
    dx: int = 1
    state: int = 0
    target: tuple = ()
    flash: int = 0

    @property
    def width(self):
        return (len(self.word)+1)//2

    def cells(self):
        return [(self.x+i, self.y) for i in range(self.width)]


@dataclass
class Effect:
    kind: str
    birth: int
    life: int
    data: object


class Game:
    def __init__(self, w=38, h=18, seed=None):
        self.w, self.h = w, h
        self.rng = random.Random(seed)
        self.tick = self.age = self.elapsed = 0
        self.mode = 'prompt'
        self.paused = False
        self.hp = MAX_HP
        self.wave = 1
        self.score = self.combo = self.chain = self.best = 0
        self.kills = self.total = self.captures = self.largest = 0
        self.caught = False
        self.purges = 0
        self.absorbed = []
        self.enemies = []
        self.effects = []
        self.keys = deque(maxlen=12)
        self.cd = dict.fromkeys(COOLDOWN, 0)
        self.unlocked = []
        self.notice = ''
        self.until = self.hurt = self.grace = self.contact = 0
        self.ward = None
        self.rewind = self.delay = 0
        self.reset_path()
        x, y = self.pos
        self.enemies.append(Enemy('@', x+1, y+1, 0))

    @property
    def pos(self):
        return self.path[-1]

    def reset_path(self):
        self.path = [(self.w//2-1, self.h//2-1)]
        self.facing = (1, 0)
        self.keys.clear()

    def change(self, state):
        self.mode, self.age = state, 0
        self.keys.clear()
        self.rewind = self.delay = 0

    def note(self, text, duration=68):
        self.notice, self.until = text, self.tick + duration

    def fx(self, kind, life, data):
        self.effects.append(Effect(kind, self.tick, life, data))

    def safe(self, p):
        if not self.ward:
            return False
        (x, y), _ = self.ward
        return (p[0]-x)**2+(p[1]-y)**2 <= 4**2

    def press(self, key):
        if key in ('pause', 'esc'):
            if self.mode not in ('won', 'lost'):
                self.paused = not self.paused
                self.keys.clear()
            return
        if self.paused:
            return
        if self.mode == 'prompt' and key in DIR:
            self.change('play')
        if self.mode == 'full' and key == 'clear':
            self.score += 100*len(self.enemies)+500*self.wave
            self.total += len(self.enemies)
            self.absorbed, self.enemies = self.enemies, []
            self.purges += 1
            self.change('vortex')
            return
        if self.mode != 'play':
            return
        if key in DIR:
            if self.rewind:
                return
            # Bound keyboard auto-repeat latency without dropping short turns.
            if len(self.keys) < 3 or key != self.keys[-1] or self.wave == 1:
                self.keys.append(key)
        elif key == 'bs' and self.wave == 1:
            self.reset_path()
        elif key == 'clear':
            self.note('Ctrl+L   충전은 03 · 06 · 07 웨이브의 목표 달성 시', 45)
        elif key in self.unlocked and not self.cd[key] and not self.rewind:
            self.use(key)

    def use(self, key):
        p = self.pos
        if key == 'bs':
            if len(self.path) == 1:
                self.note('지울 선이 없습니다', 28)
                return
            self.rewind = min(10, len(self.path)-1)
            self.keys.clear()
            self.grace = max(self.grace, self.rewind+18)
        elif key == 'enter':
            self.fx('row', 15, p)
            self.erase([e for e in self.enemies if e.y == p[1]], 0)
        elif key == 'tab':
            # Prefer a safe landing ahead. Never land on an enemy or warning.
            occupied = {q for e in self.enemies for q in e.cells()}
            for e in self.enemies:
                if e.target:
                    occupied.update(add(e.target, (i, 0)) for i in range(e.width))
            options = []
            for v in DIR.values():
                for n in range(3, 10):
                    q = add(p, v, n)
                    if self.valid(q) and q not in occupied:
                        space = min((distance(q, a) for a in occupied), default=5)
                        options.append((6*(v == self.facing)+min(5, space)*2+n, q))
            if not options:
                return
            dest = max(options)[1]
            self.fx('jump', 15, (p, dest))
            self.path = [dest]
            self.keys.clear()
            self.grace = max(self.grace, 20)
        elif key == 'space':
            self.ward = p, self.tick+84
        self.cd[key] = COOLDOWN[key]

    def valid(self, p, width=1):
        return 0 <= p[0] <= self.w-width and 0 <= p[1] < self.h

    def opportunity(self):
        """Best successful closure one keystroke away, using the same geometry."""
        best = (0, '', set())
        for key, v in DIR.items():
            q = add(self.pos, v)
            if q in self.path[:-2]:
                area = inside(self.path[self.path.index(q):])
                n = len(self.targets(area))
                if n > best[0]:
                    best = n, key, area
        return best

    def targets(self, area):
        return [e for e in self.enemies if area.intersection(e.cells())]

    def move(self, direction):
        self.facing = DIR[direction]
        q = add(self.pos, self.facing)
        if not self.valid(q):
            self.fx('wall', 7, self.pos)
            return
        if q not in self.path:
            self.path.append(q)
            return
        i = self.path.index(q)
        loop, self.path = self.path[i:], self.path[:i+1]
        if len(loop) == 2:
            return
        area = inside(loop)
        targets = self.targets(area)
        self.close_loop(loop, area, targets)

    def close_loop(self, loop, area, targets):
        self.fx('loop', 21, (loop, area, len(targets)))
        if targets:
            self.caught = True
            self.captures += 1
            self.largest = max(self.largest, len(area))
            self.erase(targets, len(area))
        elif not area:
            self.note('테두리는 제외 · 안에 한 칸 이상 남기세요', 50)
        else:
            self.note('빈 고리 · 적 문자를 선 안쪽에 두세요', 45)

    def erase(self, targets, area):
        n = len(targets)
        if not n:
            return
        for e in targets:
            self.fx('delete', 19, (e.x, e.y, e.word))
            self.enemies.remove(e)
        self.kills += n
        self.total += n
        self.combo = min(9, self.combo+n)
        self.best = max(self.combo, self.best)
        self.chain = 118
        points = n*(100 + 8*area + 35*(self.combo-1))
        self.score += points
        label = f'LOOP  {area}칸' if area else 'ENTER'
        self.note(f'{label}   {n}개 삭제   +{points:,}', 42)
        self.fx('points', 27, (self.pos, points, n))

    def spawn(self, kind=None):
        pool = {
            2: ['@', '@', '###'], 3: ['@', '###', '123'],
            4: ['@', '123', 'NULL', '###'], 5: ['@', 'NULL', 'ERROR', '123'],
            6: ['123', 'ERROR', '@', '###', 'NULL'],
            7: ['ERROR', 'NULL', '123', '@', '###', '123']
        }
        kind = kind or self.rng.choice(pool[self.wave])
        rng = self.rng
        occupied = {q for e in self.enemies for q in e.cells()}
        for _ in range(24):
            direction = rng.choice((-1, 1))
            x, y = self.pos
            x += direction*rng.randrange(4, min(15, self.w//2))
            y = min(self.h-2, max(1, y+rng.randint(-7, 7)))
            if kind == 'ERROR':
                x = 0 if direction < 0 else self.w-3
                y = self.pos[1]
            elif kind == '###':
                y = min(self.h-1, max(0, self.pos[1]+rng.randint(-3, 3)))
            if not self.valid((x, y), 3) or distance(self.pos, (x, y)) < 6:
                continue
            if any((x+i, y) in occupied for i in range(3)):
                continue
            if kind == '123':
                for i in range(3):
                    self.enemies.append(Enemy(str(rng.randrange(10)), x+i, y,
                                              19+i*4, -direction, i))
            else:
                self.enemies.append(Enemy(kind, x, y, 23, -direction))
            break

    def advance(self, e):
        x, y = self.pos
        step = 14-self.wave
        if e.word == '###':
            if not 0 <= e.x+e.dx <= self.w-e.width:
                e.dx *= -1
                e.y += (y > e.y)-(y < e.y)
            e.x += e.dx
            e.wait = step-2
        elif e.word == 'NULL':
            if e.target:
                e.x, e.y = e.target
                e.target, e.wait, e.flash = (), 44, 9
            else:
                e.target = min(x, self.w-e.width), y
                e.wait = 32
        elif e.word == 'ERROR':
            if e.state == 0:
                e.state, e.wait = 1, 31
            else:
                if not 0 <= e.x+e.dx <= self.w-e.width:
                    e.dx *= -1
                    e.y = y
                    e.state, e.wait = 0, 22
                else:
                    e.x += e.dx
                    e.wait = 2
        else:
            dx, dy = x-e.x, y-e.y
            if e.word.isdigit():
                # A loose, rippling flock rather than a single homing word.
                e.state += 1
                dy += (e.state % 5)-2
                e.wait = step+1
            else:
                e.wait = step+3
            if abs(dx) > abs(dy) or not dy:
                e.x += (dx > 0)-(dx < 0)
            else:
                e.y = min(self.h-1, max(0, e.y+(dy > 0)-(dy < 0)))

    def enemies_step(self):
        occupied = {p for e in self.enemies for p in e.cells()}
        for e in self.enemies:
            e.flash = max(0, e.flash-1)
            if any(self.safe(p) for p in e.cells()):
                continue
            e.wait -= 1
            # A long exposed trail speeds up pursuers, never the warning timers.
            if len(self.path)>26 and self.tick%2 == 0 and (e.word=='@' or e.word.isdigit()):
                e.wait -= 1
            if e.wait > 0:
                continue
            old = e.x, e.y
            occupied.difference_update(e.cells())
            self.advance(e)
            if occupied.intersection(e.cells()):
                e.x, e.y = old
                if e.word == '###':
                    e.dx *= -1
                elif e.word == 'ERROR':
                    # Do not stall a dash indefinitely behind another token.
                    e.state = 0
                    e.dx *= -1
                    e.wait = 15
                elif e.word != 'NULL':
                    for v in ((0, e.dx), (0, -e.dx), (e.dx, 0)):
                        q = add(old, v)
                        if self.valid(q) and q not in occupied:
                            e.x, e.y = q
                            break
            occupied.update(e.cells())
        touch = next((e for e in self.enemies if self.pos in e.cells()), None)
        if touch and not self.grace and not self.safe(self.pos):
            self.contact += 1
            if self.contact >= (2 if touch.word == 'ERROR' else 6):
                self.hp -= 1
                self.grace, self.hurt, self.contact = 49, 14, 0
                self.combo = self.chain = 0
                self.fx('hit', 18, self.pos)
                self.enemies.remove(touch)
                self.note('MEMORY -1   선은 안전합니다 · 적과 거리를 두세요', 40)
                if not self.hp:
                    self.change('lost')
        else:
            self.contact = 0

    def start_wave(self):
        self.wave += 1
        self.change('play')
        self.reset_path()
        self.kills, self.caught = 0, False
        self.enemies.clear()
        self.absorbed.clear()
        self.effects.clear()
        self.cd = dict.fromkeys(COOLDOWN, 0)
        self.ward = None
        self.grace, self.contact = 30, 0
        self.hp = min(MAX_HP, self.hp+1)
        self.until = 0
        new = {2: 'bs', 3: 'tab', 4: 'space'}.get(self.wave)
        if self.wave == 3 and 'enter' not in self.unlocked:
            self.unlock('enter')
        if new:
            self.unlock(new)
        for word in {2: ['@','@','###'], 3: ['123','@','###'],
                     4: ['NULL','123','@','###'], 5: ['ERROR','NULL','123','@'],
                     6: ['###','NULL','ERROR','123','@'],
                     7: ['ERROR','123','NULL','###','@','123']}[self.wave]:
            self.spawn(word)
        self.next_spawn = 42

    def unlock(self, key):
        self.unlocked.append(key)
        self.note(LESSONS[key], 90)

    def finish(self):
        self.ward = None
        if self.wave in PURGE:
            self.change('full')
        else:
            self.change('next')

    def step(self):
        if self.paused:
            return
        self.age += 1
        self.tick += 1
        self.effects = [fx for fx in self.effects if self.tick-fx.birth < fx.life]
        if self.mode == 'next' and self.age >= 49:
            self.start_wave()
        elif self.mode == 'vortex' and self.age >= 139:
            if self.wave == 7:
                self.change('won')
            else:
                self.start_wave()
        elif self.mode == 'play':
            self.play_step()

    def play_step(self):
        self.elapsed += 1
        self.delay = max(0, self.delay-1)
        self.grace = max(0, self.grace-1)
        self.hurt = max(0, self.hurt-1)
        self.chain = max(0, self.chain-1)
        if not self.chain:
            self.combo = 0
        if self.ward and self.ward[1] <= self.tick:
            self.ward = None
        for k in self.cd:
            self.cd[k] = max(0, self.cd[k]-1)
        if self.rewind:
            self.rewind -= 1
            self.fx('rub', 12, self.path.pop())
        elif self.keys and not self.delay:
            self.move(self.keys.popleft())
            self.delay = 2
        self.resolve()

    def resolve(self):
        if self.caught and self.kills >= QUOTA[self.wave]:
            self.finish()
            return
        if self.wave == 1:
            return
        if self.wave == 2 and self.age >= 94 and 'enter' not in self.unlocked:
            self.unlock('enter')
        if self.age >= self.next_spawn and len(self.enemies) < 6+self.wave*2:
            self.spawn()
            self.next_spawn = self.age+max(16, 56-self.wave*5)
        self.enemies_step()
