"""JSON snapshots for the additional games. Only the static catalog selects types."""

import collections
import importlib
import random
from pathlib import Path

from catalog import CLASSES
from waitcade_gate import restore_rng


class Codec:
    def __init__(self, name, root):
        self.name = name
        self.types = {}
        for key in CLASSES[name].split():
            module, cls = key.split(".")
            self.types[key] = getattr(importlib.import_module(module), cls)
        self.paths = [
            root,
            root / "records.json",
            root / "tour-v1.json",
            root / "league-v1.json",
            root / ".skyhook.json",
            root / ".skyhook-expedition.json",
            root / ".league-waitcade.json",
        ]

    def capture(self, session):
        if session.finished():
            return None
        nodes = []
        ids = {}

        def pack(x):
            if x is None or type(x) in (str, bool, int, float):
                return x
            if isinstance(x, Path):
                return ["path", self.paths.index(x)]
            if type(x) is tuple:
                return ["tuple", [pack(v) for v in x]]
            if type(x) in (set, frozenset):
                return [type(x).__name__, [pack(v) for v in sorted(x, key=repr)]]
            if id(x) in ids:
                return ["ref", ids[id(x)]]
            idx = ids[id(x)] = len(nodes)
            nodes.append(None)
            if type(x) is list:
                node = ["list", [pack(v) for v in x]]
            elif type(x) is dict:
                node = ["dict", [[pack(k), pack(v)] for k, v in x.items()]]
            elif type(x) is collections.deque:
                node = ["deque", [x.maxlen, [pack(v) for v in x]]]
            elif type(x) is random.Random:
                node = ["rng", x.getstate()]
            else:
                key = type(x).__module__ + "." + type(x).__name__
                if self.types.get(key) is not type(x):
                    raise TypeError(key)
                if isinstance(x, tuple):
                    node = [key, [pack(v) for v in x]]
                else:
                    node = [key, {k: pack(v) for k, v in vars(x).items()}]
            nodes[idx] = node
            return ["ref", idx]

        pack(session.game)
        return {"nodes": nodes, "acc": session.acc, "long": session.long}

    def restore(self, session, data):
        nodes = data["nodes"]
        objects = {}

        def unpack(v):
            if type(v) is not list:
                return v
            kind, value = v
            if kind == "path":
                return self.paths[value]
            if kind in ("tuple", "set", "frozenset"):
                return {"tuple": tuple, "set": set, "frozenset": frozenset}[kind](
                    map(unpack, value)
                )
            if kind != "ref":
                raise ValueError(kind)
            if value in objects:
                return objects[value]
            tag, fields = nodes[value]
            if tag == "rng":
                x = random.Random()
                restore_rng(x, fields)
            elif tag == "deque":
                x = collections.deque(map(unpack, fields[1]), maxlen=fields[0])
            elif tag == "dict":
                x = {unpack(k): unpack(v) for k, v in fields}
            elif tag == "list":
                x = list(map(unpack, fields))
            else:
                cls = self.types[tag]
                if issubclass(cls, tuple):
                    x = cls(*map(unpack, fields))
                else:
                    x = objects[value] = object.__new__(cls)
                    for key, field in fields.items():
                        if (
                            not key.isidentifier()
                            or key.startswith("__")
                            or callable(getattr(cls, key, None))
                        ):
                            raise ValueError(key)
                        vars(x)[key] = unpack(field)
            objects[value] = x
            return x

        session.game = unpack(["ref", 0])
        session.acc = data["acc"]
        session.long = data["long"]
        return True
