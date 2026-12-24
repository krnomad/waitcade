"""Sunshift's road, traffic and driving rules. Distances are metres, speeds km/h."""
from dataclasses import dataclass
import json
from math import pi, sin
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


class Records:
    def __init__(self, path=None):
        root = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
        self.path = path or Path(root) / "sunshift" / "records.json"
        self.best = 0
        self.error = False
        try:
            value = json.loads(self.path.read_text(encoding="utf8"))["best"]
            if type(value) is int and 0 <= value < 10**9:
                self.best = value
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def record(self, score):
        if score <= self.best and not self.error:
            return
        self.best = max(self.best, score)
        tmp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=self.path.parent, delete=False) as f:
                tmp = Path(f.name)
                json.dump({"best": self.best}, f)
            tmp.replace(self.path)
            self.error = False
        except OSError:
            self.error = True
            if tmp:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass


# Each turn is (start, end, signed peak curvature). Straight approaches to gates.
ROADS = {
    "노을 해안": ((160, 430, .68), (500, 830, -.82), (895, 1090, .7)),
    "붉은 협곡": ((50, 320, -.96), (320, 560, .9), (640, 1010, -1),
                 (1080, 1440, .87)),
    "네온 항구": ((80, 445, .75), (510, 720, -.84), (780, 1000, -.73),
                 (1040, 1270, .85), (1290, 1470, -.8)),
    "새벽 대교": ((60, 380, 1), (395, 620, -.92), (680, 895, .86),
                 (920, 1190, -1), (1210, 1570, 1)),
}
LENGTHS = (1350, 1550, 1700)
BONUS = (30, 31)
FORK = 280
LANE = .65
SIGNAL_TIME = .85
MERGE_TIME = .9
SKID_TIME = .95
# Stage-local positions and lanes, ordered by distance. Keep the fork clear.
OIL = {
    "노을 해안": ((435, 0), (860, -1)),
    "붉은 협곡": ((315, -1), (740, 0), (1130, 1)),
    "네온 항구": ((335, 1), (695, -1), (1190, 0)),
    "새벽 대교": ((245, 0), (590, 1), (965, -1), (1350, 0)),
}


@dataclass
class Car:
    gap: float
    x: float
    speed: float
    paint: int
    passed: bool = False
    direction: int = 0
    change_time: float = 0.
    target: float = 0.

    @property
    def signal(self):
        return self.direction if self.change_time > 0 else 0

    def change_lane(self, dt, player_speed, traffic):
        if not self.direction:
            return
        closing = max(0, (player_speed - self.speed) / 3.6)
        if not self.change_time:
            # Give even a boosting player time to see the signal and react.
            if self.gap > max(84, closing * 2.35):
                return
            self.target = self.x + LANE * self.direction
        if self.change_time < SIGNAL_TIME:
            remaining = SIGNAL_TIME + MERGE_TIME - self.change_time
            unsafe = self.gap < 16 + closing * remaining
            blocked = any(other is not self and not other.passed
                          and abs(self.gap - other.gap) < 24
                          and (abs(other.x - self.target) < .48 or
                               (other.signal and other.target == self.target))
                          for other in traffic)
            if unsafe or blocked:
                self.direction = 0
                self.change_time = 0.
                return
        self.change_time += dt
        if self.change_time > SIGNAL_TIME:
            u = min(1, (self.change_time - SIGNAL_TIME) / MERGE_TIME)
            smooth = u*u*(3-2*u)
            self.x = self.target - self.direction * LANE * (1-smooth)
            if u == 1:
                self.direction = 0
                self.change_time = 0.


class Race:
    def __init__(self, free=False):
        self.free = free
        self.stage = 0
        self.road = "노을 해안"
        self.route = ""
        self.distance = self.elapsed = self.x = self.speed = 0.
        self.time = 32.
        self.nitro = 100
        self.boost = self.brake = self.gas = self.impact = 0.
        self.skid = self.slide = 0.
        self.spills = 0
        self.steer = self.steer_time = 0
        self.passes = self.hits = self.points = 0
        self.message = ""
        self.message_time = 0
        self.cars = []
        self.spawn_at = 0
        self.serial = 0
        self.done = self.won = False

    @property
    def local(self):
        return self.distance - sum(LENGTHS[:self.stage])

    @property
    def left(self):
        return LENGTHS[self.stage] - self.local

    @property
    def fork(self):
        return self.stage == 0 and self.left <= FORK

    @property
    def offroad(self):
        return abs(self.x) > .91

    @property
    def slick(self):
        d = self.local
        for position, lane in OIL[self.road]:
            if d < position <= d + 115:
                return position - d, lane
        return None

    @property
    def score(self):
        return int(self.distance) * 2 + self.points

    def curve(self, ahead=0):
        d = self.local + ahead
        for start, end, k in ROADS[self.road]:
            if start < d < end:
                return k * sin(pi * (d-start) / (end-start))
        return 0.

    def key(self, key):
        # Terminals deliver key presses and repeats but usually no release events.
        if key in ('left', 'right'):
            self.steer = -1 if key == 'left' else 1
            self.steer_time = .17
        elif key == 'up':
            self.gas = 2.5
            self.brake = 0
        elif key == 'down':
            self.brake = .42
            self.gas = self.boost = 0
        elif (key == 'space' and self.nitro >= 100 and not self.boost
              and not self.offroad and not self.skid and not self.impact):
            self.nitro = self.brake = 0
            self.boost = 2.4

    def tell(self, message, duration=1):
        self.message = message
        self.message_time = duration

    def spawn(self):
        if self.distance >= self.spawn_at and self.left > (475 if self.stage == 0 else 325):
            i = self.serial
            lane = (0, 1, -1, 0, -1, 1, 0, 1, 0, -1, 1)[i % 11]
            if self.road == "네온 항구":
                lane = -lane
            direction = 0
            if (i*3) % 5 < (2, 3, 4)[self.stage]:
                direction = -lane if lane else (1 if i % 2 else -1)
            self.cars.append(Car(150, lane * LANE, 76 + i*17 % 28, 1 + i % 4,
                                 direction=direction))
            self.serial += 1
            self.spawn_at = self.distance + (165, 149, 133)[self.stage]
    def traffic(self, dt, travel):
        self.spawn()
        for car in self.cars:
            if car.passed:
                # Let the car leave the bottom of the screen even during braking.
                car.gap -= travel
                continue
            car.gap += car.speed * dt / 3.6 - travel
            car.change_lane(dt, self.speed, self.cars)
            dx = abs(self.x - car.x)
            if abs(car.gap) < 3.5 and dx < .42:
                car.passed = True
                car.gap = -100
                self.speed *= .43
                self.impact = .8
                self.boost = 0
                self.hits += 1
                self.tell("충돌!  감속")
            elif car.gap < -3.5:
                car.passed = True
                self.passes += 1
                close = dx < .58
                self.points += 500 if close else 250
                self.nitro = min(100, self.nitro + (50 if close else 34))
                self.pass_message(close)
        self.cars = [car for car in self.cars if -10 < car.gap < 215]

    def pass_message(self, close):
        self.tell("아슬아슬!  +500" if close else "추월  +250", .8)

    def checkpoint(self):
        if self.stage == 2:
            self.distance = sum(LENGTHS)
            self.done = self.won = True
            self.points += 2000 + (0 if self.free else int(self.time * 100))
            return
        bonus = BONUS[self.stage]
        if not self.free:
            self.time += bonus
        if self.stage == 0:
            self.route = "붉은 협곡" if self.x < 0 else "네온 항구"
            self.road = self.route
        else:
            self.road = "새벽 대교"
        self.stage += 1
        self.points += 1000
        self.cars.clear()
        self.spawn_at = self.distance + 40
        self.tell(self.road + ("  +1000" if self.free else f"  +{bonus}초"), 2)

    def update(self, dt):
        # Substep to avoid skipping collisions when the terminal is slow.
        while dt > 0 and not self.done:
            step = min(dt, 1/60)
            if not self.free:
                step = min(step, self.time)
                self.time -= step
            self.drive(step)
            if self.left <= 0:
                self.checkpoint()
            if self.time <= 0:
                self.done = True
            dt -= step

    drift_factor = .57
    accel_factor = 1.

    def drive(self, dt):
        self.elapsed += dt
        steering = self.steer * min(dt, self.steer_time)
        for name in ('steer_time', 'gas', 'brake', 'boost', 'impact', 'message_time', 'skid'):
            setattr(self, name, max(0, getattr(self, name) - dt))
        if not self.steer_time:
            self.steer = 0
        # Lateral position is relative to the road, whose edges are -1 and +1.
        drift = self.curve() * self.drift_factor * (self.speed / 210) ** 2
        slip = self.skid / SKID_TIME
        steering *= 1 - .8*slip
        self.x = max(-1.14, min(1.14, self.x + 2*steering + dt*(self.slide*slip-drift)))
        if self.offroad:
            self.boost = 0
        if self.brake or self.impact:
            target = 75
        elif self.offroad:
            target = 88
        elif self.skid:
            target = 110
        else:
            target = 290 if self.boost else 224 if self.gas else 190
        accel = 140 if self.boost else 53 if self.gas else 39
        decel = 225 if self.brake else 130 if self.offroad else 48
        self.speed += max(-decel*dt, min(accel*self.accel_factor*dt, target - self.speed))
        travel = self.speed * dt / 3.6
        slick = self.slick
        if slick and travel >= slick[0] and abs(self.x - slick[1]*LANE) < .37:
            self.spills += 1
            self.skid = SKID_TIME
            self.slide = self.steer or (1 if self.curve() < 0 else -1)
            self.speed *= .70
            self.boost = 0
        self.distance += travel
        self.traffic(dt, travel)
