"""Transient fishing state. The logbook and voyage files remain authoritative."""

from dataclasses import asdict

from ocean import Fish, Trip
from voyage import Watch
from waitcade_gate import restore_fields, restore_rng
from waitcade_i18n import language


def capture(game):
    mode = game.previous if game.mode == "guide" else game.mode
    if mode not in ("play", "pause", "chart"):
        return None
    data = {"mode": game.mode, "previous": game.previous, "selected": game.selected, "t": game.t}
    if mode == "chart":
        data["gear"] = game.route.gear
        return data
    t = game.trip
    if t.done:
        return None
    if isinstance(t, Watch):
        v = t.route
        data["voyage"] = [v.stage, v.pearls, v.gear, v.losses, v.total]
    data.update(
        trip={
            k: v
            for k, v in vars(t).items()
            if k not in ("book", "route", "name", "school", "hooked", "rng", "new", "notice")
        },
        rng=t.rng.getstate(),
        new=sorted(t.new),
        school=[asdict(f) for f in t.school],
        hooked=asdict(t.hooked) if t.hooked else None,
        notice=t.notice,
        lang=language(),
    )
    return data


def restore(game, data):
    mode = data["previous"] if data["mode"] == "guide" else data["mode"]
    v = game.route
    if mode == "chart":
        if v.stage >= 20:
            return False
        v.gear = data["gear"]
    else:
        if mode not in ("play", "pause"):
            return False
        if "voyage" in data:
            if data["voyage"] != [v.stage, v.pearls, v.gear, v.losses, v.total] or v.invalid:
                return False
            t = Watch(v)
        else:
            t = Trip(game.book)
        restore_fields(
            t,
            data["trip"],
            exclude={"book", "route", "name", "school", "hooked", "rng", "new", "notice"},
        )
        restore_rng(t.rng, data["rng"])
        t.new = set(data["new"])
        t.school = [Fish(**f) for f in data["school"]]
        t.hooked = Fish(**data["hooked"]) if data["hooked"] else None
        if data["lang"] == language():
            t.notice = data["notice"]
        else:
            t.notice_time = 0
        game.trip = t
    game.mode, game.previous, game.selected, game.t = (
        data[k] for k in ("mode", "previous", "selected", "t")
    )
    return True
