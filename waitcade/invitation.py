"""One passive row. Only consume explicit button clicks and F8/F9, never prompt text."""

import os
import re
import unicodedata
from pathlib import Path

from catalog import GAMES, NAMES
from waitcade_gate import snapshot
from waitcade_i18n import language


def library(slots, width):
    saves = [snapshot(slots / (Path(filename).stem + ".json")) for _, filename in GAMES]
    choices = len(GAMES) if width >= 80 else 2
    selected = max(range(choices), key=lambda i: ((saves[i] or {}).get("time", 0), i == 1))
    return saves, selected


def cells(text):
    return sum(2 if unicodedata.east_asian_width(c) in "FW" else 1 for c in text)


class Invitation:
    def __init__(self, folder, width, height):
        self.height = height
        saves, index = library(folder / "library" / "slots", width)
        saved = saves[index]
        self.lang = language(os.getenv("WAITCADE_LANG") or (saved or {}).get("lang"))
        en = self.lang == "en"
        self.index = index
        self.buttons = {}
        prompt = "🎮 A quick game?" if en else "🎮 기다리는 동안 한 판?"
        verb = ("Resume" if saved else "Play") if en else ("이어하기" if saved else "시작")
        name = NAMES[index]
        recent = f"F8 {verb} {name}" if en else f"F8 {name} {verb}"
        games = "F9 Games" if en else "F9 게임 목록"
        if cells(prompt + recent + games) + 11 >= width:
            prompt = "🎮"
        row = f"\0337\033[{height};1H\033[0m\033[2K\033[96m {prompt}"
        x = 2 + cells(prompt)
        for action, label in (("recent", recent), ("games", games)):
            label = f"[{label}]"
            x += 2
            self.buttons[action] = range(x, x + cells(label))
            row += f"\033[{height};{x}H\033[1;{93 if action == 'recent' else 96}m{label}"
            x += cells(label)
        self.show = (row + "\033[0m\0338").encode()
        self.clear = f"\0337\033[{height};1H\033[0m\033[2K\0338".encode()

    def hit(self, x, y):
        if y == self.height:
            return next((k for k, span in self.buttons.items() if x in span), None)


# Fragmented SGR reports and bracketed paste can span any number of PTY reads.
MOUSE = re.compile(rb"\x1b\[<([0-9]{1,5});([0-9]{1,5});([0-9]{1,5})([Mm])")
SHORTCUTS = {b"\x1b[19~": "recent", b"\x1b[20~": "games"}
PASTE = b"\x1b[200~"
END = b"\x1b[201~"


class Router:
    def __init__(self):
        self.tail = b""
        self.paste = False
        self.deadline = 0.0
        self.pressed = False

    def feed(self, chunk, now, bar):
        buf = self.tail + chunk
        self.tail = b""
        out = bytearray()
        action = None
        pos = 0
        while pos < len(buf):
            esc = buf.find(b"\x1b", pos)
            if esc < 0:
                out.extend(buf[pos:])
                break
            out.extend(buf[pos:esc])
            pos = esc
            part = buf[pos : pos + 32]
            if not part.startswith(b"\x1b[") and len(part) > 1:
                out.append(27)
                pos += 1
                continue
            end = re.search(rb"[@-~]", part[2:])
            if not end:
                if len(part) < 32 and (chunk or now < self.deadline):
                    self.tail = part
                    if chunk:
                        self.deadline = now + 0.045
                    break
                out.extend(part)
                pos += len(part)
                continue
            seq = part[: end.end() + 2]
            pos += len(seq)
            if seq == PASTE:
                self.paste = True
            elif seq == END:
                self.paste = False
            elif not self.paste:
                mouse = MOUSE.fullmatch(seq)
                if mouse:
                    code, x, y, phase = mouse.groups()
                    if self.pressed and phase == b"m" and code == b"0":
                        self.pressed = False
                        continue
                    if code == b"0" and phase == b"M":
                        self.pressed = False
                        if bar and not action:
                            action = bar.hit(int(x), int(y))
                            if action:
                                self.pressed = True
                                continue
                if bar and not action and seq in SHORTCUTS:
                    action = SHORTCUTS[seq]
                    continue
            out.extend(seq)
        return bytes(out), action
