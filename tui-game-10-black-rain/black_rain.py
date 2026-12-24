#!/usr/bin/env python3
"""BLACK RAIN — POSIX terminal front end."""
import argparse
from functools import lru_cache
import os
import re
import select
import signal
import sys
import termios
import time
import tty

from hunt import FPS, Game
from night import Night
from scene import draw, width
from shapes import W, H

ESC = '\x1b['
ENTER = '\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[0m'
LEAVE = '\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l'
MOUSE = '\x1b[?1006h\x1b[?1003h'
OFF = '\x1b[?1003l\x1b[?1006l'
ARROWS = {'A': 'up', 'B': 'down', 'C': 'right', 'D': 'left'}
KEYS = dict(zip('wasd', ['up', 'left', 'down', 'right']))
KEYS.update({' ': 'space', '\r': 'space', '\n': 'space', 'p': 'pause', '\x1b': 'pause', '\x03': 'q'})


def viewport(size):
    cols, rows = size
    w, h = min(144, cols), min(44, rows)
    return w, h, (cols-w)//2, (rows-h)//2


def fits(size):
    return size[0] >= 80 and size[1] >= 24


class Input:
    def __init__(self):
        self.buffer = b''
        self.timeout = 0

    def parse(self, data, now, size):
        if data:
            self.timeout = now+.065
        b = self.buffer+data
        events = []
        while b:
            if b.startswith((b'\x1b[', b'\x1bO')):
                i = next((i for i in range(2, len(b)) if 64 <= b[i] <= 126), None)
                if i is None:
                    if len(b) > 64 or now >= self.timeout:
                        b = b''
                    break
                seq, b = b[2:i+1], b[i+1:]
                code = chr(seq[-1])
                if code in ARROWS:
                    events.append(ARROWS[code])
                elif re.fullmatch(rb'<\d{1,3};\d{1,6};\d{1,6}M', seq):
                    button, x, y = map(int, seq[1:-1].split(b';'))
                    w, h, left, top = viewport(size)
                    x, y = x-1-left, y-3-top
                    if button in (1, 2):
                        events.append('e' if button == 2 else 'r')
                    elif button in (0, 32, 35) and 0 <= x < w and 0 <= y < h-4:
                        events.append(('click' if not button else 'move',
                                       int((x+.5)*W/w), int((y+.5)*H/(h-4))))
                elif seq == b'M':  # legacy X10 packet, never treat coordinates as keys
                    if len(b) < 3 and now < self.timeout:
                        b = b'\x1b[M'+b
                        break
                    b = b[3:]
            elif b == b'\x1b' and now < self.timeout:
                break
            else:
                ch, b = chr(b[0]).lower(), b[1:]
                if ch in KEYS or ch in 'frqvnet123':
                    events.append(KEYS.get(ch, ch))
        self.buffer = b
        return events


@lru_cache(2048)
def color(value, rgb):
    channels = [(value >> k) & 255 for k in (16, 8, 0)]
    if rgb:
        return '2;'+';'.join(map(str, channels))+'m'
    levels = (0, 95, 135, 175, 215, 255)
    indices = [min(range(6), key=lambda i: abs(levels[i]-v)) for v in channels]
    index = 16+36*indices[0]+6*indices[1]+indices[2]
    error = sum((v-levels[i])**2 for i, v in zip(indices, channels))
    gray = max(0, min(23, round((sum(channels)/3-8)/10)))
    if sum((v-8-gray*10)**2 for v in channels) < error:
        index = 232+gray
    return f'5;{index}m'


class Screen:
    def __init__(self, rgb):
        self.rgb, self.size, self.old = rgb, None, []

    def render(self, game, size):
        out = []
        w, h, left, top = viewport(size)
        if size != self.size:
            self.old, self.size = [], size
            out.append(ESC+'48;'+color(0, self.rgb)+ESC+'38;'+color(0xffffff, self.rgb)+ESC+'2J'+ESC+'H')
            if not fits(size):
                out.append('80x24 minimum   Q quit'[:w])
                if w >= 28 and h >= 3:
                    out.append(ESC+'3;1H창을 키우면 이어집니다')
        if fits(size):
            rows = list(draw(game, w, h).cells())
            fg = bg = None
            for y, row in enumerate(rows):
                cursor = -1
                for x, cell in enumerate(row):
                    if cell is None or (self.old and self.old[y][x] == cell):
                        continue
                    ch, front, back = cell
                    if cursor != x:
                        out.append(f'{ESC}{top+y+1};{left+x+1}H')
                    if ch != ' ' and front != fg:
                        fg = front
                        out.append(ESC+'38;'+color(fg, self.rgb))
                    if back != bg:
                        bg = back
                        out.append(ESC+'48;'+color(bg, self.rgb))
                    out.append(ch)
                    cursor = x+(1 if ch == '▀' else width(ch))
            self.old = rows
        return ''.join(out).encode()


def run(args):
    game = Night(args.seed, args.reduced_flash,
                 os.getenv('BLACK_RAIN_HOME') or os.path.expanduser('~/.black-rain/night'))
    if args.demo:
        game.start(True)
    auto = os.getenv('TERM_PROGRAM') != 'Apple_Terminal' or os.getenv('COLORTERM') in ('truecolor', '24bit')
    screen = Screen(auto if args.color == 'auto' else args.color == 'truecolor')
    keyboard = Input()
    fd, out = sys.stdin.fileno(), sys.stdout.buffer
    saved = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        out.write((ENTER+('' if args.no_mouse else MOUSE)).encode())
        last = time.monotonic()
        debt = 0
        while not game.quit:
            now = time.monotonic()
            size = os.get_terminal_size(out.fileno())
            if fits(size) and size == screen.size:
                debt += min(.1, now-last)*FPS
                while debt >= 1:
                    game.tick()
                    debt -= 1
            last = now
            out.write(screen.render(game, size))
            out.flush()
            deadline = now+1/FPS
            while not game.quit:
                ready = select.select([fd], [], [], max(0, deadline-time.monotonic()))[0]
                chunk = os.read(fd, 1024) if ready else b''
                if ready and not chunk:
                    return
                for key in keyboard.parse(chunk, time.monotonic(), size):
                    if key == 'q' or fits(size):
                        game.key(key)
                if time.monotonic() >= deadline:
                    break
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, saved)
        select.select([fd], [], [], 0)  # Darwin PENDIN
        out.write((('' if args.no_mouse else OFF)+LEAVE).encode())
        out.flush()


def stop(*_):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description='10 BLACK RAIN · 빗속의 사냥꾼')
    parser.add_argument('--demo', action='store_true', help='자동 사냥 반복')
    parser.add_argument('--reduced-flash', action='store_true', help='섬광 밝기 감소')
    parser.add_argument('--no-mouse', action='store_true', help='마우스 추적 끄기')
    parser.add_argument('--color', choices=['auto', 'truecolor', '256'], default='auto')
    parser.add_argument('--seed', type=int, help='재현용 난수 시드')
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit('터미널에서 python3 black_rain.py 를 실행하세요.')
    for sig in (signal.SIGHUP, signal.SIGTERM, signal.SIGTSTP):
        signal.signal(sig, stop)
    try:
        run(args)
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
