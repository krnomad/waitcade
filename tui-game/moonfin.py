#!/usr/bin/env python3
"""Run python3 moonfin.py in a UTF-8 terminal."""
import argparse
from functools import lru_cache
import os
import select
import signal
import sys
import termios
import time
import tty

from waitcade_gate import Gate
from waitcade_i18n import configure_cli, language_option, tr

if __name__ == "__main__":
    configure_cli()

from ocean import Logbook
from screens import Game, MIN_H, MIN_W

ESC = "\x1b["
ENTER = ESC+"?1049h"+ESC+"?25l"+ESC+"?7l"
LEAVE = ESC+"0m"+ESC+"?7h"+ESC+"?25h"+ESC+"?1049l"


class Keyboard:
    def __init__(self):
        self.pending = b''
        self.since = 0

    def decode(self, data, now):
        buf = self.pending + data
        self.pending = b''
        keys = []
        while buf:
            if buf.startswith((b'\x1b[', b'\x1bO')):
                end = next((i for i in range(2, len(buf)) if 64 <= buf[i] <= 126), None)
                if end is None:
                    if data:
                        self.since = now
                    if now-self.since < .05:
                        self.pending = buf
                    break
                key = dict(A="up", B="down", C="right", D="left").get(chr(buf[end]))
                buf = buf[end+1:]
            elif buf == b'\x1b' and (data or now-self.since < .05):
                self.pending = buf
                if data:
                    self.since = now
                break
            else:
                ch = chr(buf[0]).lower()
                key = {'a':'left','d':'right',' ':'space','\r':'space','\n':'space',
                       '\x1b':'esc','\x03':'q'}.get(ch, ch)
                buf = buf[1:]
            if key:
                keys.append(key)
        return keys


@lru_cache(maxsize=8192)
def color(rgb, truecolor):
    r, g, b = rgb >> 16, rgb >> 8 & 255, rgb & 255
    if truecolor:
        return f"2;{r};{g};{b}"
    def cube(v):
        return 0 if v < 48 else max(1, (v-35)//40)
    levels = (0, 95, 135, 175, 215, 255)
    a, d, e = map(cube, (r, g, b))
    gray = max(0, min(23, round(((r+g+b)/3-8)/10)))
    v = 8+10*gray
    if (r-v)**2+(g-v)**2+(b-v)**2 < (r-levels[a])**2+(g-levels[d])**2+(b-levels[e])**2:
        return f"5;{232+gray}"
    return f"5;{16+36*a+6*d+e}"


class Display:
    def __init__(self):
        self.size = None
        self.previous = []
        self.rgb = (os.environ.get('COLORTERM') in ('truecolor','24bit')
                    or 'direct' in os.environ.get('TERM','')
                    or os.environ.get('TERM_PROGRAM') not in ('Apple_Terminal',)
                    and not os.environ.get('TERM','').startswith(('screen','tmux')))

    def frame(self, game, cols, rows):
        out = []
        if self.size != (cols, rows):
            self.size = cols, rows
            self.previous = []
            out.append(ESC+"0m"+ESC+"2J")
        if cols < MIN_W or rows < MIN_H:
            return ''.join(out)+ESC+f"1;1HResize to {MIN_W}x{MIN_H} (Q: quit)"[:cols]
        w, h = min(cols, 144), min(rows, 48)
        left, top = (cols-w)//2+1, (rows-h)//2+1
        current = list(game.draw(w, h).cells())
        fg = bg = None
        for y, line in enumerate(current):
            cursor = -1
            for x, cell in enumerate(line):
                if cell is None or (self.previous and cell == self.previous[y][x]):
                    continue
                if x != cursor:
                    out.append(ESC+f"{top+y};{left+x}H")
                ch, f, b = cell
                if ch != " " and f != fg:
                    fg = f
                    out.append(ESC+"38;"+color(f, self.rgb)+"m")
                if b != bg:
                    bg = b
                    out.append(ESC+"48;"+color(b, self.rgb)+"m")
                out.append(ch)
                cursor = x+1
        self.previous = current
        return ''.join(out)


def run():
    game, keyboard, screen = Game(Logbook()), Keyboard(), Display()
    fd = sys.stdin.fileno()
    original = termios.tcgetattr(fd)
    gate = Gate()
    try:
        restored = gate.start(game, "moonfin")
    except OSError:
        sys.exit("WAITCADE · Game in use or storage unavailable / 다른 창에서 실행 중이거나 저장 불가")
    try:
        tty.setcbreak(fd)
        sys.stdout.write(ENTER)
        then = time.monotonic()
        if not restored and os.getenv("WAITCADE_LONG"):
            game.key("e")
        elif not restored and (gate.path or gate.demo):
            game.key("space")
        while not game.quit:
            now = time.monotonic()
            action = gate.poll(now, game)
            if action == "return":
                break
            if action == "resume":
                keyboard = Keyboard()
                screen.size = None
                now = then = time.monotonic()
            cols, rows = os.get_terminal_size()
            ready = cols >= MIN_W and rows >= MIN_H
            if ready and now >= gate.grace:
                game.update(min(.25, now-then))
            then = now
            sys.stdout.write(screen.frame(game, cols, rows))
            sys.stdout.flush()
            deadline = now+1/30
            while not game.quit:
                wait = max(0, deadline-time.monotonic())
                readable, _, _ = select.select([fd], [], [], wait)
                data = os.read(fd, 256) if readable else b''
                if readable and not data:
                    return
                for key in keyboard.decode(data, time.monotonic()):
                    if ready or key == 'q':
                        if gate.slot and key == "q":
                            return
                        gate.grace = 0.
                        game.key(key)
                if time.monotonic() >= deadline:
                    break
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, original)
        sys.stdout.write(LEAVE)
        sys.stdout.flush()
        if gate.slot:
            gate.save(game)
            gate.slot.lock.close()


def stop(signum, frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MOONFIN", allow_abbrev=False)
    language_option(parser)
    parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit(tr('터미널에서 python3 moonfin.py 를 실행해 주세요.'))
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        run()
    except KeyboardInterrupt:
        pass
