#!/usr/bin/env python3
"""BACKSPACE · POSIX terminal front end. Only campaign checkpoints touch disk."""
import argparse
from functools import lru_cache
import os
import select
import signal
import sys
import termios
import time
import tty

from campaign import Campaign, load, save_path
from engine import Game, FPS
from pilot import Pilot
from screen import render, size, span

CSI = '\x1b['
OPEN = CSI+'?1049h'+CSI+'?25l'+CSI+'?7l'
CLOSE = CSI+'0m'+CSI+'?7h'+CSI+'?25h'+CSI+'?1049l'
ARROW = {65:'up', 66:'down', 67:'right', 68:'left'}
RAW = {127:'bs', 8:'bs', 12:'clear', 9:'tab', 32:'space', 13:'enter', 10:'enter',
       3:'quit', 26:'quit', 4:'quit', 27:'esc'}
ALPHA = dict(c='campaign', x='cut', n='new', q='quit', r='restart', p='pause', w='up', a='left', s='down', d='right')


ALPHA.update({'1':'1','2':'2'})


class Keyboard:
    def __init__(self):
        self.pending = b''
        self.expiry = 0

    def read(self, data, now):
        if data:
            self.expiry = now+.05
        buf = self.pending + data
        keys = []
        while buf:
            if buf.startswith((b'\x1b[', b'\x1bO')):
                end = next((i for i in range(2,len(buf)) if 64 <= buf[i] < 127), None)
                if end is None:
                    if now >= self.expiry or len(buf)>64:
                        buf = b''
                    break
                key = ARROW.get(buf[end])
                buf = buf[end+1:]
            else:
                if buf == b'\x1b' and now < self.expiry:
                    break
                key = RAW.get(buf[0]) or ALPHA.get(chr(buf[0]).lower())
                buf = buf[1:]
            if key:
                keys.append(key)
        self.pending = buf
        return keys


@lru_cache(8192)
def color(rgb, true):
    r,g,b = rgb>>16, (rgb>>8)&255, rgb&255
    if true:
        return f'2;{r};{g};{b}m'
    levels = (0,95,135,175,215,255)
    a,d,e = (min(range(6), key=lambda i: abs(levels[i]-v)) for v in (r,g,b))
    grey = max(0,min(23,round(((r+g+b)/3-8)/10)))
    v = 8+grey*10
    cube = 16+36*a+6*d+e
    if (r-v)**2+(g-v)**2+(b-v)**2 < (r-levels[a])**2+(g-levels[d])**2+(b-levels[e])**2:
        cube = grey+232
    return f'5;{cube}m'


class Display:
    def __init__(self, true=True):
        self.true = true
        self.old = []
        self.size = None

    def draw(self, g, cols, rows, demo=False):
        new = render(g,cols,rows,demo).rows
        out = []
        if (cols,rows) != self.size:
            self.size = cols,rows
            self.old = []
            out.append(CSI+'0m'+CSI+'48;'+color(0,self.true)+CSI+'2J')
        fg = bg = None
        for j,row in enumerate(new):
            cursor = -1
            for i,cell in enumerate(row):
                if not cell or self.old and self.old[j][i]==cell:
                    continue
                ch,front,back = cell
                if cursor != i:
                    out.append(f'{CSI}{j+1};{i+1}H')
                if bg != back:
                    bg = back
                    out.append(CSI+'48;'+color(bg,self.true))
                if fg != front and ch!=' ':
                    fg = front
                    out.append(CSI+'38;'+color(fg,self.true))
                out.append(ch)
                cursor = i+span(ch)
        self.old = new
        return ''.join(out).encode('utf-8')


def run(demo, true, seed):
    fd = sys.stdin.fileno()
    out = sys.stdout.buffer
    saved = termios.tcgetattr(fd)
    kb, display = Keyboard(), Display(true)
    game = None
    pilot = Pilot() if demo else None
    try:
        tty.setraw(fd)
        out.write(OPEN.encode())
        deadline = time.monotonic()
        while True:
            dims = os.get_terminal_size(out.fileno())
            ready = dims.columns>=80 and dims.lines>=24
            if ready and (not game or (game.mode == 'prompt' and not game.paused
                                        and display.size != dims)):
                game = Game(*size(*dims), seed=11 if pilot else seed)
            if ready and display.size == dims:
                if pilot:
                    if game.mode in ('won','lost') and game.age>=105:
                        game, pilot = Game(*size(*dims),seed=11), Pilot()
                    key = pilot.key(game)
                    if key:
                        game.press(key)
                game.step()
            out.write(display.draw(game,*dims,demo=bool(pilot)))
            out.flush()
            deadline = max(deadline+1/FPS,time.monotonic())
            while True:
                wait = deadline-time.monotonic()
                if wait <= 0:
                    break
                readable,_,_ = select.select([fd],[],[],wait)
                data = os.read(fd,512) if readable else b''
                if readable and not data:
                    return
                for key in kb.read(data,time.monotonic()):
                    if key == 'quit':
                        return
                    if not ready:
                        continue
                    if key == 'campaign' and game.mode == 'prompt' and not pilot:
                        session = load()
                        if session is None:
                            game.note('저장 파일 읽기 실패 · 원본 보존', 150)
                        else:
                            game = session
                    elif isinstance(game,Campaign) and key == 'new' and game.mode == 'won':
                        try:
                            path = save_path()
                            if path.exists():
                                path.rename(path.with_name(path.name+f'.{time.time_ns()}'))
                            game = Campaign()
                        except OSError:
                            game.saved = False
                    elif isinstance(game,Campaign) and key == 'restart' and game.mode != 'won':
                        if game.mode in ('play','lost','full'):
                            game.retry()
                    elif key == 'restart':
                        game, pilot = Game(*size(*dims),seed=seed), None
                    elif not pilot or key in ('pause','esc'):
                        game.press(key)
    finally:
        try:
            termios.tcsetattr(fd, termios.TCSANOW, saved)
            # Darwin clears PENDIN on the next tty read/poll.
            select.select([fd],[],[],0)
        finally:
            out.write(CLOSE.encode())
            out.flush()


def stop(signum, frame):
    raise KeyboardInterrupt


def main():
    cli = argparse.ArgumentParser(description='BACKSPACE · 터미널 속 생존자')
    cli.add_argument('--demo', action='store_true', help='자동 플레이 반복')
    cli.add_argument('--seed', type=int, help='일반 플레이 난수 시드')
    cli.add_argument('--color',choices=['auto','truecolor','256'],default='auto')
    args = cli.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit('터미널에서 python3 backspace.py 를 실행하세요.')
    true = args.color == 'truecolor' or args.color == 'auto' and (
        os.getenv('COLORTERM') in ('24bit','truecolor') or
        (os.getenv('TERM_PROGRAM') != 'Apple_Terminal' and
         not os.getenv('TERM','').startswith(('tmux','screen'))))
    for sig in (signal.SIGHUP,signal.SIGTERM,signal.SIGQUIT):
        signal.signal(sig,stop)
    try:
        run(args.demo,true,args.seed)
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
