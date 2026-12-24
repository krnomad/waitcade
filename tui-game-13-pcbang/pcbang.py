#!/usr/bin/env python3
"""별밤 PC방 · POSIX terminal entry point."""
import argparse
from functools import lru_cache
import os
from pathlib import Path
import random
import re
import select
import signal
import sys
import tempfile
import termios
import time
import tty

from club import Club
from season import Season, resume, save
from simulate import pilot
from ui import draw

ESC = '\033['
START = ESC+'?1049h'+ESC+'?7l'+ESC+'?25l'
END = ESC+'0m'+ESC+'?7h'+ESC+'?25h'+ESC+'?1049l'
RECORD = Path(__file__).with_name('.best')


def read_best(path):
    try:
        return max(0,min(int(path.read_text()),999999999))
    except (OSError, ValueError):
        return 0


def save_best(path,amount):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
            tmp = Path(f.name)
            f.write(str(amount)+'\n')
        tmp.replace(path)
        return True
    except OSError:
        if tmp:
            tmp.unlink(missing_ok=True)
        return False


class Keys:
    pending = b''
    arrows = dict(A='up',B='down',C='right',D='left')

    def feed(self,data):
        buf = self.pending + data
        self.pending = b''
        while buf:
            if buf[0]==27:
                if buf in (b'\033',b'\033[',b'\033O'):
                    self.pending = buf
                    break
                if buf[1:2] in (b'[',b'O'):
                    m = re.match(rb'..[0-9;?]*([@-~])',buf)
                    if not m:
                        self.pending = buf if len(buf)<24 else b''
                        break
                    k = self.arrows.get(chr(m[1][0]))
                    if k:
                        yield k
                    buf = buf[m.end():]
                    continue
            ch = chr(buf[0]).lower()
            buf = buf[1:]
            if ch in ' \r\n':
                yield 'enter'
            elif ch in 'psqrlcfb':
                yield ch
            elif ch=='\x03':
                yield 'q'


@lru_cache(8192)
def color(n,truecolor):
    rgb = (n>>16,n>>8&255,n&255)
    if truecolor:
        return '2;'+';'.join(map(str,rgb))+'m'
    levels = (0,95,135,175,215,255)
    cube = [min(range(6),key=lambda i: abs(levels[i]-v)) for v in rgb]
    gray = min(23,max(0,round((sum(rgb)/3-8)/10)))
    error = sum((v-levels[i])**2 for i,v in zip(cube,rgb))
    if sum((v-8-10*gray)**2 for v in rgb)<error:
        return f'5;{232+gray}m'
    return f'5;{16+36*cube[0]+6*cube[1]+cube[2]}m'


def ansi(row,truecolor):
    out = []
    fg = bg = None
    for cell in row:
        if cell is None:
            continue
        ch,f,b = cell
        if b!=bg:
            out.append(ESC+'48;'+color(b,truecolor))
            bg = b
        if ch!=' ' and fg!=f:
            out.append(ESC+'38;'+color(f,truecolor))
            fg = f
        out.append(ch)
    return ''.join(out)


class Display:
    size = None
    previous = None

    def __init__(self,mode='auto'):
        self.truecolor = mode=='truecolor' or (mode=='auto' and (
            os.environ.get('COLORTERM') in ('truecolor','24bit')
            or os.environ.get('TERM_PROGRAM')!='Apple_Terminal'))

    def frame(self,size,g,best,demo):
        cols,rows = size
        output = []
        if size!=self.size:
            self.size = size
            self.previous = None
            output.append(ESC+'0m'+ESC+'2J')
        if cols<80 or rows<24:
            if output:
                for i,line in enumerate(['80x24+  Q quit', '창을 키우세요 · 자동 정지' if cols>=26 else '',
                                        f'{cols}x{rows}'],1):
                    if i<=rows:
                        output.append(ESC+f'{i};1H'+line[:cols])
            return ''.join(output)
        w,h = min(120,cols),min(36,rows)
        current = list(draw(g,w,h,best,demo).cells())
        for i,row in enumerate(current):
            if self.previous is None or self.previous[i]!=row:
                output.append(ESC+f'{(rows-h)//2+i+1};{(cols-w)//2+1}H'+ansi(row,self.truecolor))
        self.previous = current
        return ''.join(output)


def play(args):
    fd = sys.stdin.fileno()
    keys = Keys()
    screen = Display(args.color)
    best = read_best(RECORD)
    g = Club(args.seed)
    last = time.monotonic()
    acc = 0
    dirty = True
    while True:
        size = os.get_terminal_size(sys.stdout.fileno())
        small = size.columns<80 or size.lines<24
        now = time.monotonic()
        dt,last = min(.3,now-last),now
        if not small and not g.paused and size==screen.size:
            acc += dt*args.speed
            while acc>=.1:
                dirty = True
                acc -= .1
                if args.demo:
                    pilot(g)
                old = g.mode
                g.tick()
                if g.season and g.mode!=old:
                    g.save_error = not save(g)
                if not g.season and g.mode=='result' and old!='result' and not args.demo and g.total>best:
                    best = g.total
                    if not save_best(RECORD,best):
                        g.note = '파일 저장 실패 · 이번 실행에서만 기록 유지'
                if args.demo and g.mode=='result' and g.age>=65:
                    return
        else:
            acc = 0
        if dirty or size!=screen.size:
            frame = screen.frame(size,g,best,args.demo)
            dirty = False
            if frame:
                sys.stdout.buffer.write(frame.encode('utf-8'))
                sys.stdout.buffer.flush()
        if select.select([fd],[],[],.04)[0]:
            data = os.read(fd,1024)
            if not data:
                return
            for k in keys.feed(data):
                if k=='q':
                    if g.season and not save(g):
                        if getattr(g,'save_error',False):
                            return
                        g.save_error = dirty = True
                        continue
                    return
                if small or args.demo and k!='p':
                    continue
                dirty = True
                if not g.season and g.wait_start and not g.paused and k in ('l','c'):
                    if k=='l':
                        g = Season(args.seed)
                        g.save_error = not save(g)
                    else:
                        try:
                            g = resume()
                        except (ValueError,TypeError,OSError,IndexError):
                            g.say('이어갈 시즌이 없거나 저장 파일을 읽을 수 없습니다')
                elif k=='r' and g.mode=='result' and not g.paused:
                    g = Club(args.seed)
                else:
                    before = g.mode
                    g.key(k)
                    if g.season and (before!=g.mode or before=='shop' and k in ('enter','f','left','right')):
                        g.save_error = not save(g)


def main():
    parser = argparse.ArgumentParser(description='별밤 PC방 · 심야 좌석 경영 타이쿤')
    parser.add_argument('--demo',action='store_true',help='자동 시연')
    parser.add_argument('--seed',type=int,help='같은 손님 구성으로 시작')
    parser.add_argument('--speed',type=int,choices=range(1,11),help='시간 배속 (기본 1, 데모 3)')
    parser.add_argument('--color',choices=('auto','truecolor','256'),default='auto',help='색상 모드')
    args = parser.parse_args()
    args.seed = args.seed if args.seed is not None else (13 if args.demo else random.randrange(2**31))
    args.speed = args.speed or (3 if args.demo else 1)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        parser.error('터미널에서 실행해 주세요.')
    def stop(*_):
        raise SystemExit(0)
    for sig in (signal.SIGHUP,signal.SIGTERM):
        signal.signal(sig,stop)
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        sys.stdout.write(START)
        sys.stdout.flush()
        play(args)
    finally:
        termios.tcsetattr(fd,termios.TCSAFLUSH,saved)
        sys.stdout.write(END)
        sys.stdout.flush()


if __name__=='__main__':
    main()
