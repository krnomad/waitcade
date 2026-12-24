#!/usr/bin/env python3
"""POSIX terminal front end for ECLIPSE."""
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

from pixels import width
from screens import Game, MIN_W, MIN_H, MAX_W, MAX_H

CSI = "\033["
ENTER = "\033[?1049h\033[?25l\033[?7l"
LEAVE = "\033[0m\033[?7h\033[?25h\033[?1049l"
ARROWS = dict(A="up", B="down", C="right", D="left")
KEYS = dict(w="up", a="left", s="down", d="right")
KEYS.update({" ": "space", "\r": "space", "\n": "space", "\033": "esc", "\003": "q"})


class Keyboard:
    """Buffer split CSI/SS3 arrows, giving a bare Esc a short timeout."""
    def __init__(self):
        self.buffer = bytearray()
        self.until = 0.

    def decode(self, data, now):
        if data:
            self.until = now+.045
            self.buffer.extend(data)
        result = []
        b = self.buffer
        while b:
            if b[:2] in (b'\033[', b'\033O'):
                end = next((i for i in range(2, len(b)) if 64 <= b[i] <= 126), None)
                if end is None:
                    if now >= self.until or len(b) > 64:
                        b.clear()
                    break
                code = chr(b[end])
                if code in ARROWS:
                    result.append(ARROWS[code])
                del b[:end+1]
            elif b == b'\033' and now < self.until:
                break
            else:
                ch = chr(b.pop(0)).lower()
                result.append(KEYS.get(ch, ch))
        return result


@lru_cache(maxsize=16384)
def color(rgb, truecolor):
    r, g, b = rgb >> 16, (rgb >> 8) & 255, rgb & 255
    if truecolor:
        return f"2;{r};{g};{b}"
    cube = (0, 95, 135, 175, 215, 255)
    a, d, e = (0 if x < 48 else max(1, (x-35)//40) for x in (r, g, b))
    gray = min(23, max(0, round(((r+g+b)/3-8)/10)))
    v = 8+gray*10
    if (r-v)**2+(g-v)**2+(b-v)**2 < (r-cube[a])**2+(g-cube[d])**2+(b-cube[e])**2:
        return f'5;{232+gray}'
    return f'5;{16+36*a+6*d+e}'


def large_enough(cols, rows):
    return cols >= MIN_W and rows >= MIN_H


class Display:
    def __init__(self, rgb=True):
        self.rgb = rgb
        self.size = None
        self.previous = []

    def frame(self, game, cols, rows):
        changes = []
        if self.size != (cols, rows):
            self.size = cols, rows
            self.previous = []
            changes.append(CSI+"0m"+CSI+"2J")
            if not large_enough(cols, rows):
                changes.extend((CSI+"H", f"Resize to {MIN_W}x{MIN_H}   Q quit"[:cols]))
        if large_enough(cols, rows):
            w, h = min(cols, MAX_W), min(rows, MAX_H)
            canvas = game.draw(w, h)
            changes.extend(self.diff(canvas, (cols-w)//2+1, (rows-h)//2+1))
        return ''.join(changes)

    def diff(self, canvas, left, top):
        cells = list(canvas.cells())
        fg = bg = None
        for y, row in enumerate(cells):
            cursor = -1
            for x, cell in enumerate(row):
                if cell is None or (self.previous and self.previous[y][x] == cell):
                    continue
                if x != cursor:
                    yield f"{CSI}{top+y};{left+x}H"
                ch, front, back = cell
                if ch != ' ' and front != fg:
                    fg = front
                    yield CSI+"38;"+color(fg, self.rgb)+"m"
                if back != bg:
                    bg = back
                    yield CSI+"48;"+color(bg, self.rgb)+"m"
                yield ch
                cursor = x+(1 if ch == '▀' or ch.isascii() else width(ch))
        self.previous = cells


def run(mode, rgb):
    game, display, keyboard = Game(mode == 'demo'), Display(rgb), Keyboard()
    if mode == 'rush':
        game.rush()
    elif mode == 'journey':
        game.key('j')
    fd = sys.stdin.fileno()
    output = sys.stdout.buffer
    saved = termios.tcgetattr(fd)
    gate = Gate()
    try:
        restored = gate.start(game, "eclipse")
    except OSError:
        sys.exit("WAITCADE · Game in use or storage unavailable / 다른 창에서 실행 중이거나 저장 불가")
    try:
        tty.setcbreak(fd)
        output.write(ENTER.encode())
        then = time.monotonic()
        while not game.quit:
            now = time.monotonic()
            action = gate.poll(now, game)
            if action == "return":
                break
            if action == "resume":
                keyboard = Keyboard()
                display.size = None
                now = then = time.monotonic()
            size = os.get_terminal_size(sys.stdout.fileno())
            ready = large_enough(*size)
            if ready and display.size == size and now >= gate.grace:
                game.update(min(.12, now-then))
            then = now
            output.write(display.frame(game, *size).encode('utf8'))
            output.flush()
            deadline = now+1/30
            while not game.quit:
                wait = max(0., deadline-time.monotonic())
                available, _, _ = select.select([fd], [], [], wait)
                data = os.read(fd, 256) if available else b''
                if available and not data:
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
        termios.tcsetattr(fd, termios.TCSANOW, saved)
        output.write(LEAVE.encode())
        output.flush()
        if gate.slot:
            gate.save(game)
            gate.slot.lock.close()


def stop(signum, frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False, description=tr('ECLIPSE · 달을 삼키는 용'))
    language_option(parser)
    modes = parser.add_mutually_exclusive_group()
    parser.set_defaults(mode='rush')
    modes.add_argument('--rush', dest='mode', action='store_const', const='rush',
                       help=tr('랜덤 보스 연전 시작 (기본값)'))
    modes.add_argument('--journey', dest='mode', action='store_const', const='journey',
                       help=tr('수호신 여정 시작 또는 이어하기'))
    modes.add_argument('--menu', dest='mode', action='store_const', const='menu',
                       help=tr('타이틀에서 보스 선택'))
    modes.add_argument('--demo', dest='mode', action='store_const', const='demo',
                       help=tr('자동 전투 데모 반복'))
    parser.add_argument('--color', choices=('auto','truecolor','256'), default='auto')
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit(tr('터미널에서 python3 eclipse.py 를 실행하세요.'))
    term = os.getenv("TERM", "")
    rgb = (os.getenv("COLORTERM") in ("truecolor","24bit") or "direct" in term
           or (os.getenv("TERM_PROGRAM") != "Apple_Terminal"
               and not term.startswith(("screen","tmux"))))
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        run(args.mode, rgb if args.color == 'auto' else args.color == 'truecolor')
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
