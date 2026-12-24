"""Waitcade host for the eight Korean games. Standalone entry points stay independent."""

import importlib
import os
import secrets
import select
import signal
import sys
import termios
import time
import tty
from pathlib import Path

from catalog import CLASSES, GAMES
from game_state import Codec
from waitcade_gate import Gate

ROOT = Path(__file__).resolve().parent.parent
ENTER = b"\033[?1049h\033[?25l\033[?7l\033[0m"
LEAVE = b"\033[0m\033[?7h\033[?25h\033[?1049l"


class Session:
    def __init__(self, name, root, long_game=False, cols=80, rows=24):
        self.name = name
        self.long = long_game
        self.root = root
        self.acc = 0.0
        self.best = 0
        self.escape = 0
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.environ.update(
            SHADOW_BLADE_HOME=str(root),
            BACKSPACE_SAVE=str(root / "network.json"),
            PCBANG_SAVE_DIR=str(root),
        )
        directory = next(d for d, f in GAMES if f == name + ".py")
        sys.path.insert(0, str(ROOT / directory))
        m = self.m = importlib.import_module(name)
        self.codec = Codec(name, root)
        self.reset_display()
        seed = secrets.randbits(36)
        if name == "sunshift":
            g = m.Game(m.Records(root / "records.json"))
            g.key("t" if long_game else "space")
        elif name == "shadow_blade":
            g = m.Game()
            g.key("c" if long_game else "space")
        elif name == "moonshot":
            g = m.Game(records=m.Records(root / "records.json"), checkpoint=root / "league-v1.json")
            g.key("l" if long_game else "space")
        elif name == "skyhook":
            g = m.Game(records=root / ".skyhook.json")
            g.key("e" if long_game else " ")
        elif name == "black_rain":
            g = m.Night(folder=root)
            g.key("n" if long_game else "space")
        elif name == "backspace":
            g = m.load() if long_game else m.Game(*m.size(max(cols, 80), max(rows, 24)))
            if g is None:
                raise ValueError("Network checkpoint is unreadable")
        elif name == "bungeoppang":
            m.RECORD = root / ".best"
            self.best = m.read_best()
            g = m.Winter(seed, self.best) if long_game else m.Game(seed, False, self.best)
        elif name == "pcbang":
            m.RECORD = root / ".best"
            self.best = m.read_best(m.RECORD)
            g = m.Season(seed) if long_game else m.Club(seed)
        self.game = g

    def checkpoint(self):
        g = self.game
        if self.name == "pcbang" and g.season:
            g.path = self.root / ".league-waitcade.json"
            g.save_error = not self.m.save(g)
        if self.name == "bungeoppang" and g.winter:
            try:
                self.m.save(g, self.root / ".winter.json")
                g.save_failed = False
            except OSError:
                g.save_failed = True

    def reset_display(self):
        m = self.m
        rgb = os.getenv("COLORTERM") in ("truecolor", "24bit") or not os.getenv(
            "TERM", ""
        ).startswith(("screen", "tmux"))
        if self.name in ("shadow_blade", "skyhook", "black_rain"):
            self.display, self.keys = m.Screen(rgb), m.Input()
        elif self.name == "pcbang":
            self.display, self.keys = m.Display(), m.Keys()
        elif self.name == "bungeoppang":
            self.display, self.keys = m.Display(), None
        else:
            self.display = m.Display() if self.name == "sunshift" else m.Display(rgb)
            self.keys = m.Keyboard()

    def draw(self, w, h):
        g = self.game
        if self.name == "black_rain":
            return self.display.render(g, (w, h))
        if self.name == "backspace":
            return self.display.draw(g, w, h)
        if self.name == "bungeoppang":
            return self.display.render(g, w, h).encode()
        if self.name == "pcbang":
            return self.display.frame((w, h), g, self.best, False).encode()
        return self.display.frame(g, w, h).encode()

    def finished(self):
        g = self.game
        if self.name == "moonshot":
            return g.state in ("end", "title", "champion")
        if self.name == "skyhook":
            return g.screen == "title" or (g.f.over and not g.f.expedition)
        if self.name == "shadow_blade":
            return (
                g.mode == "title"
                or (g.mode == "camp" and g.next == self.m.TOTAL)
                or (not self.long and bool(g.g.result))
            )
        return g.mode in ("won", "lost", "result", "dawn", "title", "menu", "results", "ending")

    def decode(self, chunk, now, size):
        if self.name == "black_rain":
            return self.keys.parse(chunk, now, size)
        if self.name == "backspace":
            return self.keys.read(chunk, now)
        if self.name == "bungeoppang":
            result = []
            for c in chunk:
                if c == 27:
                    self.escape = 1
                elif self.escape == 1 and c in (91, 79):
                    self.escape = 2
                elif self.escape == 2:
                    if 64 <= c <= 126:
                        self.escape = 0
                else:
                    self.escape = 0
                    if chr(c).lower() in "q1234pfr wcv asd":
                        result.append(chr(c).lower())
            return result
        if self.name == "pcbang":
            return self.keys.feed(chunk)
        return self.keys.decode(chunk, now)

    def press(self, k):
        g, m = self.game, self.m
        if self.name == "backspace":
            if k == "campaign" and g.mode == "prompt":
                self.game = m.load() or g
                self.long = isinstance(self.game, m.Campaign)
            elif k == "restart" and isinstance(g, m.Campaign) and g.mode != "won":
                if g.mode in ("play", "full", "lost"):
                    g.retry()
            elif k == "restart":
                self.game = m.Game(g.w, g.h)
                self.long = False
            else:
                g.press(k)
        elif self.name == "pcbang":
            if g.wait_start and not g.season and k == "c":
                try:
                    self.game = m.resume()
                    self.long = True
                except (OSError, ValueError, TypeError, IndexError):
                    g.say("시즌 기록을 확인할 수 없습니다")
            elif g.wait_start and not g.season and k == "l":
                self.game = m.Season(secrets.randbits(36))
                self.long = True
            elif k == "r" and g.mode == "result":
                self.game = m.Club(secrets.randbits(36))
                self.long = False
            else:
                g.key(k)
        elif self.name == "bungeoppang" and g.mode == "ready" and k == "c":
            try:
                self.game = m.restore(self.root / ".winter.json", g.best)
                self.long = True
            except (OSError, ValueError, KeyError, IndexError, TypeError):
                g.notice = "겨울 기록을 확인할 수 없습니다"
        elif self.name == "bungeoppang" and g.mode == "ready" and k == "w":
            self.game = m.Winter(g.seed, g.best)
            self.long = True
        else:
            g.key(k)

    def advance(self, dt):
        g = self.game
        if self.name in ("black_rain", "backspace", "pcbang"):
            rate = 10 if self.name == "pcbang" else self.m.FPS
            self.acc += dt * rate
            while self.acc >= 1:
                self.acc -= 1
                if self.name == "backspace":
                    g.step()
                else:
                    g.tick()
            if (
                self.name == "pcbang"
                and not g.season
                and g.mode == "result"
                and g.total > self.best
            ):
                self.best = g.total
                self.m.save_best(self.m.RECORD, self.best)
        elif self.name == "bungeoppang":
            g.step(dt)
            if g.best > self.best:
                self.best = g.best
                g.save_failed = not self.m.write_best(self.best)
        else:
            g.update(min(1 / 24, dt) if self.name == "skyhook" else dt)


def stop(*_):
    raise KeyboardInterrupt


def run(name):
    folder = Path(os.environ["WAITCADE_SLOTS"])
    session = Session(
        name,
        folder.parent / "data" / name,
        bool(os.getenv("WAITCADE_LONG")),
        *os.get_terminal_size(),
    )
    gate = Gate()
    gate.start(session, name)
    session.reset_display()
    out = sys.stdout.buffer
    original = termios.tcgetattr(0)
    mouse = name == "black_rain"
    try:
        tty.setraw(0)
        out.write(ENTER + (session.m.MOUSE.encode() if mouse else b""))
        last = time.monotonic()
        small = False
        while True:
            now = time.monotonic()
            action = gate.poll(now, session)
            if action == "return":
                break
            if action == "resume":
                last = now = time.monotonic()
                session.reset_display()
            w, h = os.get_terminal_size()
            if w < 80 or h < 24:
                if not small:
                    out.write(b"\033[0m\033[2J\033[H80x24 minimum   Q quit")
                small = True
            else:
                if small:
                    session.reset_display()
                    small = False
                if now >= gate.grace:
                    session.advance(min(0.1, now - last))
                out.write(session.draw(w, h))
            out.flush()
            last = now
            ready = select.select([0], [], [], max(0, now + 1 / 30 - time.monotonic()))[0]
            data = os.read(0, 1024) if ready else b""
            if ready and (not data or b"\x03" in data):
                break
            for key in session.decode(data, time.monotonic(), (w, h)):
                if key in ("q", "quit"):
                    return
                if not small:
                    gate.grace = 0
                    session.press(key)
    finally:
        termios.tcsetattr(0, termios.TCSANOW, original)
        out.write((session.m.OFF.encode() if mouse else b"") + LEAVE)
        out.flush()
        gate.save(session)
        gate.slot.lock.close()


if __name__ == "__main__":
    signal.signal(signal.SIGHUP, stop)
    signal.signal(signal.SIGTERM, stop)
    if sys.argv[1] not in CLASSES:
        sys.exit(2)
    try:
        run(sys.argv[1])
    except KeyboardInterrupt:
        pass
    except BlockingIOError:
        sys.exit("이미 실행 중인 게임입니다.")
