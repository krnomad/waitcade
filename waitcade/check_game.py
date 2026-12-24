"""One fresh import context per game/language. Invoked by test_waitcade.py."""

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
en = os.environ["WAITCADE_LANG"] == "en"


def check_canvas(module):
    text = module.Canvas.text

    def checked(self, x, row, label, *args, **kwargs):
        assert 0 <= x <= self.w - module.width(label), (self.w, x, label)
        assert not (en and re.search("[가-힣]", label)), label
        return text(self, x, row, label, *args, **kwargs)

    module.Canvas.text = checked


def render(game):
    for w, h in ((72, 24), (80, 24), (120, 36)):
        rows = list(game.draw(w, h).cells())
        assert len(rows) == h and all(len(row) == w for row in rows)


def moonfin():
    import art
    from ocean import Logbook, Trip
    from screens import Game

    check_canvas(art)
    game = Game(Logbook())
    v = game.route
    if en:
        assert (v.stage, v.pearls, v.gear) == (13, 19, 1)
    render(game)
    game.book.counts = [5] * 9
    game.key("b")
    for i in range(9):
        render(game)
        game.key("down")
    game.key("b")
    game.key("space")
    game.trip = Trip(game.book, seed=17)
    for tick in range(420):
        if tick % 25 == 0:
            game.key("space")
        if tick % 12 == 0:
            game.key("left" if tick < 210 else "right")
        game.update(1 / 30)
    print(game.trip.score, game.trip.haul, game.trip.casts)
    for key in ("p", "p", "p", "m"):
        game.key(key)
        render(game)
    for stage in range(20):
        v.stage = stage
        game.mode = "chart"
        render(game)
        game.key("space")
        render(game)
        game.mode = "report"
        render(game)
    v.stage = 20
    render(game)
    v.stage, v.pearls, v.gear = 13, 19, 1
    v.save()
    print(v.path.read_bytes())


def eclipse():
    import pixels
    from journey import CHOICES, Checkpoint, load, location, save
    from screens import Game

    check_canvas(pixels)
    cp = Checkpoint(8, ("빛", "바람"), 6)
    if en:
        assert load() == cp
    save(cp)
    print(location().read_bytes())
    game = Game(seed=42)
    for key in ("right", "right", "right", "right", "h", "b", "p", "p"):
        game.key(key)
        render(game)
    for tick in range(500):
        if tick % 24 == 0:
            game.key("space")
        if tick % 13 == 0:
            game.key("down" if tick < 260 else "up")
        game.update(1 / 30)
    print(game.battle.life, game.battle.hp, game.battle.returns, game.battle.dodges)
    game.key("j")
    j = game.journey
    assert j.cp == cp
    for index in range(41):
        gifts = tuple(pair[0] for pair in CHOICES[: index // 4])
        j.cp = Checkpoint(index, gifts)
        j.enter()
        game.battle = j.battle
        for j.mode in ("ending", "new") if index == 40 else ("ready", "play"):
            render(game)
        if index and index % 4 == 0 and index < 40:
            j.cp = Checkpoint(index, gifts[:-1])
            j.mode = "reward"
            render(game)


def moonshot():
    from derby import Game

    game = Game(seed=83)
    game.start(demo=True)
    for _ in range(10):
        game.age = game.pitch.ideal
        game.aim = (game.pitch.x, game.pitch.y)
        game.swing()
        if len(game.history) < 10:
            game.next_pitch()
    assert game.hr and game.stars
    print(game.hr, game.longest, sorted(game.stars), [r.distance for r in game.history])


if __name__ == "__main__":
    assert Path.home() == Path(os.environ["XDG_DATA_HOME"])
    {"tui-game": moonfin, "tui-game-3-eclipse": eclipse, "tui-game-8-moonshot": moonshot}[
        Path.cwd().name
    ]()
