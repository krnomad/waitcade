"""Replay two deterministic input policies against the actual Game."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from screens import Game
from ocean import Logbook
from voyage import matches, SEAS


def run(expert=False, verbose=True):
    start = perf_counter()
    tick = .1 if expert else .2
    totals = []
    with TemporaryDirectory() as folder:
        game = Game(Logbook(Path(folder)/"log.json"))
        game.key("e")
        for index in range(20):
            assert game.mode == "chart"
            gear = 1 if index in (12,15) else 2 if index in (8,9,10,17,18,19) else 0
            while game.route.gear != gear:
                game.key("right")
            game.key("space")
            g = game.trip
            inputs = 0
            aim = None
            while game.mode == "play":
                key = None
                if g.motion < 0:
                    aim = None
                else:
                    if aim not in g.school or (not g.motion and not 10 <= aim.x <= 102):
                        def cost(f):
                            return (abs(f.x-g.x) + (0 if matches(g.token, f.kind) else 35)
                                    + (0 if g.layer == f.kind//3 else 5))
                        aim = min((f for f in g.school if 12 <= f.x <= 100), key=cost, default=None)
                    if aim is not None:
                        lane = aim.kind//3
                        lead = max(0, aim.depth-g.line)/24
                        dx = aim.x + aim.speed*lead*(1 if expert else .65) - g.x
                        if g.layer != lane and not g.motion:
                            key = "down" if g.layer < lane else "up"
                        elif abs(dx) > (3 if expert else 5) and 17 <= g.x+(4 if dx>0 else -4) <= 95:
                            key = "right" if dx > 0 else "left"
                        elif not g.motion:
                            key = "space"
                    elif not g.motion:
                        key = "space"
                if key:
                    game.key(key)
                    inputs += 1
                game.update(tick)
                if g.elapsed > 240:
                    raise RuntimeError((index, g.x, aim))
            if verbose:
                print(f"{index+1:2} {g.name} {g.progress}/{g.needed}  {sum(g.haul)}/{g.casts}마리  "
                      f"{inputs}키  유효 {g.work:.2f}초  조업 화면 {g.elapsed:.2f}초")
            assert g.won, (index, g.progress)
            totals.append((g.work, g.elapsed, inputs))
            if index != 19:
                game.key("space")
        assert game.mode == "report" and game.route.stage == 20
        game.draw(72,24)
    if verbose:
        for i, sea in enumerate(SEAS):
            print(sea[0], "%.2f / %.2f초  %d키" % tuple(map(sum,zip(*totals[i*4:i*4+4]))))
        print("숙련" if expert else "일반", "%.2f / %.2f초  %d키" % tuple(map(sum,zip(*totals))),
              f"실행 {perf_counter()-start:.2f}초")
    return totals


if __name__ == "__main__":
    run()
    run(True)
