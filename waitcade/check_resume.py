"""Run in a game folder under an isolated HOME (see test_waitcade.py)."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
from screens import Game
from suspend import capture
from waitcade_gate import Slot


def verify(slot, game, new):
    def state(g):
        return json.dumps(capture(g), sort_keys=True)

    assert slot.save(game)
    saved = state(game)
    restored = new()
    assert slot.restore(restored)
    assert state(restored) == saved
    for i in range(40):
        if i in (2, 17, 22):
            for g in (game, restored):
                g.key("left")
        for g in (game, restored):
            g.update(1 / 60)
    assert state(game) == state(restored)


def moonfin(slot):
    from ocean import Logbook

    def new():
        return Game(Logbook())

    for mode in ("space", "f", "e"):
        game = new()
        game.key(mode)
        if mode == "e":
            game.key("right")
            verify(slot, game, new)
            game.key("space")
        game.key("space")
        game.update(0.13)
        assert game.trip.motion == 1
        verify(slot, game, new)
        game.key("p")
        verify(slot, game, new)
        game.key("b")
        verify(slot, game, new)
        game.key("b")
        game.key("p")
        game.key("space")
        game.update(0.05)
        verify(slot, game, new)
    game.route.stage += 1
    game.route.save()
    assert not slot.restore(new())


def eclipse(slot):
    from journey import Checkpoint, save

    for i in range(4):
        game = Game(seed=i)
        game.rush()
        game.battle.action = "fire"
        game.battle.release()
        game.key("x")
        game.update(0.05)
        assert game.battle.shot and game.battle.trail
        verify(slot, game, Game)
        game.key("p")
        verify(slot, game, Game)
    for cp in (
        Checkpoint(4),
        Checkpoint(8, ("샘", "빛")),
        Checkpoint(16, ("빛", "빛", "바람", "샘")),
    ):
        save(cp)
        game = Game()
        game.key("j")
        verify(slot, game, Game)
        if cp.reward:
            game.key("1")
        game.key("space")
        game.battle.attack()
        game.update(0.13)
        verify(slot, game, Game)
        game.key("p")
        verify(slot, game, Game)
    save(Checkpoint())
    assert not slot.restore(Game())


if __name__ == "__main__":
    name = sys.argv[1]
    folder = Path(sys.argv[2])
    if Path.home() != folder or Path(os.environ["ECLIPSE_HOME"]) != folder:
        sys.exit("Isolated home required")
    slot = Slot(folder, name)
    try:
        try:
            Slot(folder, name)
        except BlockingIOError:
            pass
        else:
            raise AssertionError("second writer acquired slot")
        (moonfin if name == "moonfin" else eclipse)(slot)
        slot.path.write_text("{")
        assert not slot.restore(None)
    finally:
        slot.lock.close()
