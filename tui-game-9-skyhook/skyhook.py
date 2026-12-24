#!/usr/bin/env python3
"""POSIX terminal and ANSI diff writer adapted from SHADOW BLADE."""
import argparse
from functools import lru_cache
import os
from pathlib import Path
import select
import signal
import sys
import time
import termios
import tty

from art import Scenery, width
from stage import Game, MIN_W, MIN_H, MAX_W, MAX_H

CSI = '\x1b['
BEGIN = CSI+'?1049h'+CSI+'?25l'+CSI+'?7l'
END = CSI+'0m'+CSI+'?7h'+CSI+'?25h'+CSI+'?1049l'


class Input:
    """Suppress the first repeat and then require a quiet gap between taps."""
    def __init__(self):
        self.pending = b''
        self.until = 0.
        self.last = {}

    def decode(self, chunk, now):
        if chunk:
            self.until = now+.043
        b = self.pending+chunk
        while b:
            if b.startswith((b'\033[',b'\033O')):
                i = next((n for n in range(2,len(b)) if 64<=b[n]<=126),None)
                if i is None:
                    if len(b)>64 or now>=self.until:
                        b = b''
                    break
                b = b[i+1:]
                continue
            if b==b'\033' and now<self.until:
                break
            key = chr(b[0]).lower()
            b = b[1:]
            key = {'\033':'p','\003':'q'}.get(key,key)
            if key in ' pmrqve':
                gap = now-self.last.get(key,-100)
                self.last[key] = now
                if gap>.16 or key=='q':
                    yield key
        self.pending = b


@lru_cache(65536)
def paint(c,rgb):
    r,g,b = c>>16,c>>8&255,c&255
    if rgb:
        return f'2;{r};{g};{b}m'
    levels = (0,95,135,175,215,255)
    i,j,k = (0 if v<48 else min(5,max(1,(v-35)//40)) for v in (r,g,b))
    grey = max(0,min(23,round(((r+g+b)/3-8)/10)))
    v = 8+grey*10
    n = 16+36*i+6*j+k
    if (v-r)**2+(v-g)**2+(v-b)**2 < (levels[i]-r)**2+(levels[j]-g)**2+(levels[k]-b)**2:
        n = 232+grey
    return f'5;{n}m'


def fits(w,h):
    return w>=MIN_W and h>=MIN_H


class Screen:
    def __init__(self,rgb):
        self.rgb,self.size = rgb,None
        self.scenery = Scenery()
        self.old = []

    def frame(self,game,w,h):
        out = []
        if self.size != (w,h):
            self.old = []
            self.size = w,h
            out.append(CSI+'0m'+CSI+'2J'+CSI+'H')
            if not fits(w,h):
                out.append(f'Resize: {MIN_W}x{MIN_H}  Q quit'[:w])
                if w>=34 and h>=3:
                    out.append(CSI+'3;1H창을 키우면 이어집니다')
        if not fits(w,h):
            return ''.join(out)
        columns,rows = min(w,MAX_W),min(h,MAX_H)
        left,top = (w-columns)//2+1,(h-rows)//2+1
        c = game.draw(columns,rows,self.scenery)
        fg = bg = None
        new = []
        for y in range(rows):
            line = []
            cursor = -1
            for x,(a,b) in enumerate(zip(c.p[2*y],c.p[2*y+1])):
                # Compare what the terminal can display. Nearby RGB shades
                # often collapse to one colour on macOS Terminal.
                if not self.rgb:
                    a,b = paint(a,False),paint(b,False)
                cell = c.labels.get((x,y),('▀' if a!=b else ' ',a,b))
                if cell and not self.rgb and isinstance(cell[1],int):
                    ch,f,g = cell
                    cell = ch,paint(f,False),paint(g,False)
                line.append(cell)
                if cell is None or self.old and self.old[y][x]==cell:
                    continue
                ch,f,g = cell
                if cursor!=x:
                    out.append(f'{CSI}{top+y};{left+x}H')
                if ch!=' ' and f!=fg:
                    fg = f
                    color = CSI+'38;'+(paint(f,True) if self.rgb else f)
                    if bg!=g:
                        bg = g
                        color = color[:-1]+';48;'+(paint(g,True) if self.rgb else g)
                    out.append(color)
                elif bg!=g:
                    bg = g
                    out.append(CSI+'48;'+(paint(g,True) if self.rgb else g))
                out.append(ch)
                cursor = x+(1 if ch=='▀' or ch.isascii() else width(ch))
            new.append(line)
        self.old = new
        return ''.join(out)


def run(demo,rgb,save):
    path = Path(__file__).resolve().with_name(".skyhook.json") if save else None
    game,screen,keyboard = Game(demo,path),Screen(rgb),Input()
    fd,output = sys.stdin.fileno(),sys.stdout.buffer
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        output.write(BEGIN.encode())
        last = time.monotonic()
        while not game.quit:
            now = time.monotonic()
            size = os.get_terminal_size(output.fileno())
            active = fits(*size)
            if active and size==screen.size:
                # Never fast-forward through an input window after a slow flush.
                game.update(min(1/24,now-last))
            last = now
            output.write(screen.frame(game,*size).encode('utf8'))
            output.flush()
            deadline = now+1/30
            while not game.quit:
                ready,_,_ = select.select([fd],[],[],max(0,deadline-time.monotonic()))
                chunk = os.read(fd,512) if ready else b''
                if ready and not chunk:
                    return
                for k in keyboard.decode(chunk,time.monotonic()):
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
        output.write(END.encode())
        output.flush()


def stop(signum,frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description='SKYHOOK · 구름 위의 질주')
    parser.add_argument('--no-save',action='store_true',help='기록 파일 사용 안 함')
    parser.add_argument('--demo',action='store_true',help='자동 시연')
    parser.add_argument('--color',choices=['truecolor','256','auto'],default='auto')
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit('터미널에서 python3 skyhook.py 를 실행하세요.')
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
