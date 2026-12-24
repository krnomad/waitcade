"""Deterministic 30 Hz input replay, without rendering or sleeping."""
import os
import random
import tempfile
import time
from unittest.mock import patch

from eclipse import Keyboard
from journey import CHAPTERS
from screens import Game

KEY = {"left":"a", "right":"d", "up":"w", "down":"s", "space":" "}


def route(b, fast):
    """Plan taps relative to the tell. No direct changes to combat state."""
    horizontal = "right" if b.x < 84 else "left"
    vertical = "down" if b.y < 32 else "up"
    delay = .2 if fast else .4
    if b.action == "pulse" or b.field in ("A","Z") and fast:
        return [(b.duration-.25, "x")]
    if b.action == "fire":
        return [(delay, "left"),(delay,"x")] if fast and b.x > 63 else []
    if b.action == "storm":
        return [(delay,horizontal)]
    if b.action == "breath":
        return [(delay,vertical)]
    if b.action == "claws" or b.field in ("H","D","V") and not (fast and b.field == "V"):
        return [(delay,vertical),(delay,"x")]
    if b.field == "T":
        return [(delay,horizontal),(b.duration+.12,horizontal),(b.duration+.48,horizontal)]
    taps = [(delay,horizontal),(delay,"x")]
    if b.field == "R":
        turn = b.duration+.42+delay
        taps += [(turn,"left" if horizontal == "right" else "right"),(turn,"x")]
    if b.field in ("K","F","Z","V","E"):
        taps += [(delay+.32,vertical),(delay+.6,vertical)]
    return taps


def replay(fast=False, render=None):
    start = time.monotonic()
    rng = random.Random(730)
    game = Game()
    keyboard = Keyboard()
    totals = []
    combat = active = damage = inputs = frames = 0
    seen = set()

    def press(k):
        nonlocal inputs
        for key in keyboard.decode(KEY.get(k,k).encode(),frames/30):
            game.key(key)
            inputs += 1

    press("j")
    journey = game.journey
    while journey.mode != "ending":
        if journey.mode == "reward":
            press("2" if fast else "1")
        assert journey.mode == "ready"
        press("space")
        b = game.battle
        serial = 0
        plan = []
        near = 0
        for tick in range(90*30):
            if b.serial != serial:
                serial = b.serial
                plan = route(b,fast)
                onset = tick if fast else tick+rng.randint(-3,4)
                reaction = 4 if fast else round(rng.triangular(5,13,8))
                seen.add(b.field or b.action)
                if render:
                    render(game)
            while plan and tick-onset >= round(plan[0][0]*30):
                press(plan.pop(0)[1])
            near = near+1 if b.near_fire else 0
            if near and near == reaction:
                press("space")
            game.update(1/30)
            frames += 1
            if b.result:
                break
        assert b.result == "won", (b.cp, b.action, b.field, b.hp, b.life)
        combat += (tick+1)/30
        damage += b.cp.life-b.life
        active += b.active
        if journey.cp.seal%4 == 0:
            totals.append((active,combat,damage))
            active = combat = damage = 0
    assert journey.cp.done
    print("숙련" if fast else "일반", inputs,"inputs",round(time.monotonic()-start,3),"wall sec")
    for (name,*_), (a,c,d) in zip(CHAPTERS,totals):
        print(f"{name} {a:.1f} / {c:.1f}s  피격 {d}")
    print("total", *(round(sum(col),2) for col in zip(*totals)))
    return totals, seen


if __name__ == "__main__":
    for fast in (False,True):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ,ECLIPSE_HOME=home):
            replay(fast)
