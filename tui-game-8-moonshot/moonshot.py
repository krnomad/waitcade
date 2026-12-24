#!/usr/bin/env python3
"""POSIX terminal front end for MOONSHOT."""
import argparse
from functools import lru_cache
from pathlib import Path
import os
import select
import signal
import sys
import termios
import time
import tty

from derby import Game, Records
from paint import width

MIN_W, MIN_H, MAX_W, MAX_H = 80, 24, 160, 48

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
                if cols >= 38 and rows >= 2:
                    changes.extend((CSI+"2;1H", "창을 키우면 게임이 이어집니다"))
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


def run(demo,rgb,save):
    path = Path(__file__).resolve().with_name('records.json') if save else None
    game = Game(demo, records=Records(path), checkpoint=path.with_name('league-v1.json') if path else None)
    screen,keyboard = Display(rgb),Keyboard()
    fd,output = sys.stdin.fileno(),sys.stdout.buffer
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        output.write(ENTER.encode())
        last = time.monotonic()
        while not game.quit:
            now = time.monotonic()
            size = os.get_terminal_size(output.fileno())
            active = large_enough(*size)
            if active and size==screen.size:
                game.update(min(.1,now-last))
            last = now
            output.write(screen.frame(game,*size).encode('utf8'))
            output.flush()
            deadline = now+1/30
            while not game.quit:
                ready,_,_ = select.select([fd],[],[],max(0,deadline-time.monotonic()))
                chunk = os.read(fd,512) if ready else b''
                if ready and not chunk:
                    return
                stamp = time.monotonic()
                if chunk and active:
                    game.update(min(.1,stamp-last))
                    last = stamp
                for k in keyboard.decode(chunk,stamp):
                    if active or k=='q':
                        game.key(k)
                        if game.quit:
                            break
                if time.monotonic()>=deadline:
                    break
    finally:
        termios.tcsetattr(fd,termios.TCSANOW,old)
        # Darwin sets PENDIN when restoring canonical mode. Let the tty process it.
        select.select([fd],[],[],0)
        output.write(LEAVE.encode())
        output.flush()


def stop(signum,frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description='MOONSHOT · 홈런의 전설')
    parser.add_argument('--no-save',action='store_true',help='기록 파일 사용 안 함')
    parser.add_argument('--demo',action='store_true',help='자동 시연')
    parser.add_argument('--color',choices=['truecolor','256','auto'],default='auto')
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit('터미널에서 python3 moonshot.py 를 실행하세요.')
    rgb = args.color=='truecolor' or (args.color=='auto' and
          (os.getenv('COLORTERM') in ('truecolor','24bit') or
           os.getenv('TERM_PROGRAM')!='Apple_Terminal' and not os.getenv('TERM','').startswith(('tmux','screen'))))
    for sig in (signal.SIGHUP,signal.SIGTERM):
        signal.signal(sig,stop)
    try:
        run(args.demo,rgb,not args.no_save)
    except KeyboardInterrupt:
        pass


if __name__=='__main__':
    main()
