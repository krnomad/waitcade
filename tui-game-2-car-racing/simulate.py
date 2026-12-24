"""Deterministic controller through keyboard, Game and live physics, no sleeps."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from race import Records, LANE
from sunshift import Game, Keyboard


def play(expert=False):
    with TemporaryDirectory() as folder:
        game = Game(Records(Path(folder)/"records.json"))
        keyboard = Keyboard()
        def send(key):
            for k in keyboard.decode(key, 0):
                game.key(k)
        send(b't')
        rows = []
        tick = 0
        while game.mode != 'ending':
            if game.mode == 'pit':
                send(b'3' if expert else b'1')
            if game.mode != 'play' or tick > 90000:
                raise RuntimeError((game.mode, game.race.progress, game.race.objective))
            r = game.race
            if not game.countdown and tick % (5 if expert else 10) == 0:
                if r.gas <= (.4 if expert else 0) and (expert or tick%120 == 0):
                    send(b'w')
                if r.nitro == 100 and (expert or abs(r.curve(70)) < .25 and tick%150 == 0):
                    send(b' ')
                target = 0
                if r.fork:
                    target = -.58 if expert else .55
                if r.gates and r.gates[0][0]-r.distance < 100:
                    target = r.gates[0][1]*LANE
                obstacles = [(c.gap, c.target if c.signal else c.x) for c in r.cars
                             if not c.passed and c.gap < (60 if expert else 42)]
                if r.slick and r.slick[0] < (80 if expert else 54):
                    obstacles.append((r.slick[0], r.slick[1]*LANE))
                if len(obstacles) >= 2 and abs(obstacles[0][0]-obstacles[1][0]) < 4:
                    target = min((-LANE, 0, LANE),
                                 key=lambda lane: sum(abs(x-lane) < .45 for _, x in obstacles))
                for _, x in sorted(obstacles, reverse=True):
                    if abs(target-x) < .45:
                        target = -LANE if r.x < 0 else LANE
                        if abs(target-x) < .45:
                            target = 0
                error = target-r.x + (r.curve()* .12 if expert else 0)
                if abs(error) > .19 and r.steer_time < .01:
                    send(b'd' if error > 0 else b'a')
            game.update(1/30)
            tick += 1
            if r.done:
                rows.append((r.name, r.goal, r.elapsed, r.hits, r.passes, r.spills))
        return rows, game.save.progress


if __name__ == "__main__":
    for expert in (False, True):
        start = perf_counter()
        rows, p = play(expert)
        print("숙련" if expert else "일반", "실제 실행 초", round(perf_counter()-start, 3))
        for i in range(0, len(rows), 3):
            group = rows[i:i+3]
            print(group[0][0], *(f"{g}{s:.1f}" for _,g,s,*_ in group),
                  round(sum(row[2] for row in group), 1), "충돌", sum(row[3] for row in group))
        print(f"유효 주행 {p.seconds:.2f}초  {p.rank}위  {p.points}점  추월 {p.passes}  충돌 {p.hits}")
