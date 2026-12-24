"""Fixed-step game. Demo and human controls both enter through Game.key."""
from math import hypot
from random import Random

from shapes import bodies, W, H
from storm import Storm

FPS = 30
LIMIT = (11, 12, 13, 14, 16)
HEALTH = (1, 2, 2, 2, 2)
MAG = 4
MOVE = {'left': (-3, 0), 'right': (3, 0), 'up': (0, -2), 'down': (0, 2)}


class Game:
    def __init__(self, seed=None, reduced=False):
        self.seed = seed if seed is not None else Random().randrange(2**30)
        self.reduced = reduced
        self.quit = False
        self.round = -1
        self.start()
        self.mode = 'title'
        self.round = -1

    def start(self, demo=False):
        self.round += 1
        self.rng = Random(self.seed+self.round)
        self.demo, self.paused = demo, False
        self.mode, self.clock = 'play', 0
        self.x, self.y = 60, 30
        self.ammo, self.lives = MAG, 3
        self.shots = self.hits = self.kills = 0
        self.reload = self.cool = self.timer = self.feedback = 0
        self.message = ''
        self.effect = None
        self.storm = Storm(self.seed+self.round)
        self.enter(0)
        self.storm.prime(self.targets)

    def enter(self, stage):
        self.stage = stage
        self.hp = HEALTH[stage]
        self.remaining = {0, 1} if stage == 3 else {0}
        self.side = self.rng.choice((-1, 1))
        self.elapsed = self.motion = self.rush = 0
        self.mode = 'play'
        self.refresh()
        if stage == 4:
            self.mode = 'silence'
            self.timer = 36
            self.targets = []
            self.storm = Storm(self.seed+100+self.round)
            self.feedback = 0

    @property
    def limit(self):
        return LIMIT[self.stage]*FPS

    def refresh(self):
        self.targets = bodies(self.stage, self.motion/FPS,
                              self.elapsed/self.limit, self.remaining, self.side)

    def key(self, key, pilot=False):
        if key == 'q':
            self.quit = True
        elif key == 'f':
            self.reduced = not self.reduced
        elif self.mode in ('title', 'won', 'lost'):
            if key in ('space', 'r', 'v'):
                self.start(key == 'v')
        elif key == 'pause':
            self.paused = not self.paused
        elif self.paused:
            if key == 'r':
                self.start()
        elif self.demo and not pilot:
            if key == 'space':
                self.start()
        elif key in MOVE:
            dx, dy = MOVE[key]
            self.aim(self.x+dx, self.y+dy)
        elif isinstance(key, tuple):
            self.aim(*key[1:])
            if key[0] == 'click':
                self.fire()
        elif key == 'space':
            self.fire()
        elif key == 'r' and not self.reload and self.ammo < MAG:
            self.reload = 45

    def aim(self, x, y):
        self.x, self.y = max(0, min(W-1, x)), max(0, min(H-1, y))

    def tell(self, message, frames=25):
        self.message, self.feedback = message, frames

    def fire(self):
        if self.mode != 'play' or self.cool or self.reload:
            return
        self.shots += 1
        self.ammo -= 1
        self.cool = 10
        if not self.ammo:
            self.reload = 51
        target = next((b for b in self.targets if b.has(self.x, self.y)), None)
        self.effect = self.x, self.y, bool(target), self.clock
        if not target:
            self.tell('빗나감', 18)
            return
        self.hits += 1
        self.hp -= 1
        if self.stage in (3, 4) or not self.hp:
            self.remaining.discard(target.id)
            self.storm.shed(target, self.x)
            self.targets.remove(target)
            if self.stage != 4 or not self.hp:
                self.kills += 1
        if not self.hp:
            self.tell('사냥 성공', 27)
            self.mode, self.timer = 'clear', 27
        elif self.stage == 4:
            self.tell('명중  /  반대편 손!', 34)
            self.side *= -1
            self.motion = 0
            self.mode, self.timer = 'shift', 16
        else:
            self.tell('명중  /  한 발 더')
            if self.stage != 3:
                self.rush = 18

    def pilot(self):
        """Steer in discrete key steps. Deliberately miss the first crawler."""
        if self.mode != 'play':
            return
        b = self.targets[0]
        miss = self.stage == 1 and self.shots == 1
        x, y = (20, 22) if miss else (b.x, b.y)
        if self.clock % 2 == 0:
            if abs(self.x-x) >= 2:
                self.key('right' if x > self.x else 'left', True)
            if abs(self.y-y) >= 1.5:
                self.key('down' if y > self.y else 'up', True)
        delay = (78, 56, 58, 54, 72)[self.stage]
        if self.motion >= delay and not self.feedback and (miss or
                (hypot(self.x-x, self.y-y) < 5 and b.has(self.x, self.y))):
            self.key('space', True)

    def tick(self):
        if self.paused:
            return
        if self.demo and self.mode in ('won', 'lost') and self.timer == 0:
            self.start(True)
        if self.demo:
            self.pilot()
        self.clock += 1
        if self.timer:
            self.timer -= 1
        if self.feedback:
            self.feedback -= 1
        if self.reload:
            self.reload -= 1
            if not self.reload:
                self.ammo = MAG
        if self.cool:
            self.cool -= 1
        if self.mode == 'title':
            self.motion += 1
            self.refresh()
        elif self.mode == 'play':
            self.elapsed += 1
            self.motion += 1
            if self.rush:
                self.motion += 1
                self.rush -= 1
            if self.elapsed >= self.limit:
                self.lives -= 1
                self.tell('습격!  기회 -1', 34)
                self.mode, self.timer = ('hurt', 36) if self.lives else ('lost', 90)
                self.targets = []
            else:
                self.refresh()
        elif self.mode not in ('won', 'lost') and not self.timer:
            if self.mode == 'clear':
                if self.stage == 4:
                    self.mode, self.timer = 'won', 90
                else:
                    self.enter(self.stage+1)
            elif self.mode == 'silence':
                self.mode, self.timer = 'flash', 9
            elif self.mode in ('hurt', 'flash', 'shift'):
                if self.mode == 'hurt':
                    self.motion = self.elapsed = self.rush = 0
                    self.reload, self.ammo = 0, MAG
                self.mode = 'play'
                self.refresh()
        if self.mode not in ('silence', 'flash'):
            self.storm.tick(self.targets, self.stage == 2)
