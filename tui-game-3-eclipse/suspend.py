"""Rebuild guardian identity and battle references, including mid-attack effects."""

from collections import deque
from dataclasses import asdict

from battle import Battle, Pearl, Spark
from guardians import ROSTER
from moon_ui import Journey
from waitcade_gate import restore_fields, restore_rng
from waitcade_i18n import language

STATIC = {"name", "lesson", "bars", "order", "cp", "boss", "rng", "sparks", "shot", "trail"}
DYNAMIC = {"duration", "origin", "sx", "sy", "returning"}


def capture(game):
    if game.mode not in ("play", "pause", "journey", "results"):
        return None
    if game.mode == "results" and not (
        game.order and game.round_no < len(game.order) and game.battle.result == "won"
    ):
        return None
    j, b = game.journey, game.battle
    if j and j.mode in ("ending", "new"):
        return None
    data = {
        "mode": game.mode,
        "selected": game.selected,
        "round_no": game.round_no,
        "order": [ROSTER.index(g) for g in game.order],
        "opener": None if game.last_opener is None else ROSTER.index(game.last_opener),
        "rng": game.rng.getstate(),
    }
    if j:
        data.update(
            cp=[j.cp.seal, list(j.cp.gifts), j.cp.life],
            stage=j.mode,
            report=j.report,
            lang=language(),
        )
        if j.mode == "reward":
            return data
    data.update(
        boss=ROSTER.index(b.boss),
        battle_rng=b.rng.getstate(),
        battle={k: v for k, v in vars(b).items() if k not in STATIC},
        shot=asdict(b.shot) if b.shot else None,
        sparks=[asdict(s) for s in b.sparks],
        trail=list(b.trail),
    )
    return data


def restore(game, data):
    j = None
    if data["mode"] == "journey":
        j = Journey()
        if j.error or data["cp"] != [j.cp.seal, list(j.cp.gifts), j.cp.life]:
            return False
        j.mode = data["stage"]
        if data["lang"] == language():
            j.report = data["report"]
        b = j.battle
    elif data["mode"] in ("play", "pause", "results"):
        b = Battle()
    else:
        return False
    if not j or j.mode != "reward":
        restore_fields(b, data["battle"], exclude=STATIC, optional=DYNAMIC)
        b.boss = ROSTER[data["boss"]]
        restore_rng(b.rng, data["battle_rng"])
        b.shot = Pearl(**data["shot"]) if data["shot"] else None
        b.sparks = [Spark(**s) for s in data["sparks"]]
        b.trail = deque(map(tuple, data["trail"]), maxlen=b.trail.maxlen)
        if hasattr(b, "origin"):
            b.origin = tuple(b.origin)
    game.mode = data["mode"]
    game.order = tuple(ROSTER[i] for i in data["order"])
    game.selected, game.round_no = data["selected"], data["round_no"]
    game.last_opener = None if data["opener"] is None else ROSTER[data["opener"]]
    restore_rng(game.rng, data["rng"])
    game.journey, game.battle = j, b
    return True
