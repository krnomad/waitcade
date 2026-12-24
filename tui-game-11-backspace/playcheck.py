"""Black-box PTY check. Reads the program's ANSI output and writes real keys."""
import codecs
import fcntl
import os
import pty
import re
import select
import signal
import struct
import subprocess
import sys
import termios
import time
from pathlib import Path
from types import SimpleNamespace

from engine import FIRST
from pilot import rectangle
from screen import span

ARROWS = dict(zip(('up','down','right','left'), (b'\x1b[A',b'\x1b[B',b'\x1b[C',b'\x1b[D')))
CONTROL = re.compile(r'\x1b\[([?;0-9]*)([a-zA-Z])')


class Session:
    def __init__(self, cols=80, rows=24, demo=False):
        self.master, self.slave = pty.openpty()
        self.resize(cols,rows)
        self.old = termios.tcgetattr(self.slave)
        self.proc = subprocess.Popen([sys.executable,'backspace.py','--seed','11',
                                      '--color','truecolor']+(['--demo'] if demo else []),
                                     cwd=Path(__file__).resolve().parent,
                                     stdin=self.slave,stdout=self.slave,stderr=self.slave)
        self.decoder = codecs.getincrementaldecoder('utf8')()
        self.buf = ''
        self.controls = set()
        self.start = time.monotonic()

    def resize(self, cols, rows):
        fcntl.ioctl(self.slave,termios.TIOCSWINSZ,struct.pack('HHHH',rows,cols,0,0))
        self.rows = [[' ']*cols for _ in range(rows)]
        self.x = self.y = 0

    def send(self,chunk):
        os.write(self.master,chunk)

    @property
    def text(self):
        return '\n'.join(''.join(row) for row in self.rows)

    def read(self, wait):
        if not select.select([self.master],[],[],max(0,wait))[0]:
            return
        buf = self.buf+self.decoder.decode(os.read(self.master,65536))
        i = 0
        while i<len(buf):
            if buf[i]=='\x1b':
                m = CONTROL.match(buf,i)
                if not m:
                    break
                args, cmd = m.groups()
                if cmd=='H':
                    self.y,self.x = (int(j)-1 for j in args.split(';'))
                elif cmd=='J':
                    for row in self.rows:
                        row[:] = [' ']*len(row)
                else:
                    self.controls.add(args+cmd)
                i = m.end()
            else:
                ch = buf[i]
                if 0<=self.y<len(self.rows) and 0<=self.x<len(self.rows[0]):
                    self.rows[self.y][self.x] = ch
                    if span(ch)==2 and self.x+1<len(self.rows[0]):
                        self.rows[self.y][self.x+1] = ''
                self.x += span(ch)
                i+=1
        self.buf = buf[i:]

    def wait(self, needle, timeout=5):
        deadline = time.monotonic()+timeout
        while needle not in self.text:
            if time.monotonic()>deadline:
                raise AssertionError(f'waiting for {needle}\n{self.text}')
            self.read(.04)

    def pump(self, seconds):
        end = time.monotonic()+seconds
        while time.monotonic()<end:
            self.read(end-time.monotonic())

    def close(self, key=b'q'):
        if isinstance(key,int):
            self.proc.send_signal(key)
        else:
            self.send(key)
        self.pump(.16)
        assert self.proc.wait(timeout=3)==0
        assert self.old == termios.tcgetattr(self.slave)
        assert {'?1049h','?25l','?7l','48;2;0;0;0m','0m','?7h','?25h','?1049l'} <= self.controls
        assert not any(cmd.startswith(('?100','?101')) for cmd in self.controls)
        os.close(self.master)
        os.close(self.slave)
        print('restored',repr(key),flush=True)

    def first(self):
        self.wait('guest@void')
        start = time.monotonic()
        self.pump(.6)
        for direction in FIRST:
            self.send(ARROWS[direction])
            self.pump(.11)
        self.wait('첫 포획 성공')
        elapsed = time.monotonic()-start
        assert elapsed<5
        print('first capture',round(elapsed,2),'s',flush=True)
        self.wait('WAVE  02 / 07')
        self.wait('BS 후퇴')

    def read_field(self):
        enemies = []
        pos = None
        for y,row in enumerate(self.rows[2:-4]):
            for x,ch in enumerate(row):
                if ch=='█':
                    pos = ((x-2)//2,y)
                if ch in '@#NE0123456789':
                    enemies.append(SimpleNamespace(x=(x-2)//2,y=y))
        return SimpleNamespace(pos=pos,enemies=enemies,w=38,h=18,
                               valid=lambda p: 0<=p[0]<38 and 0<=p[1]<18)

    def play(self):
        # Decide from the visible grid only. Replan after each circuit.
        end = time.monotonic()+140
        for wave in range(2,8):
            self.wait(f'WAVE  {wave:02} / 07',8)
            self.wait('BS 후퇴')
            print('wave',wave,flush=True)
            if wave == 3:
                self.send(b'\t')
                self.wait('Tab 점프 6s')
            if wave == 4:
                self.send(b' ')
                self.wait('Space 보호 9s')
            route = []
            while True:
                self.pump(.075)
                s = self.text
                assert time.monotonic()<end and 'MEMORY EXHAUSTED' not in s, s
                if ' CLEAR ' in s or '화면 전체 정화' in s:
                    break
                f = self.read_field()
                if not f.pos:
                    continue
                if not route:
                    route = rectangle(f)
                if '고리 1/1' in s and 'Enter 행 삭제' in s and any(
                        e.y==f.pos[1] for e in f.enemies):
                    self.send(b'\r')
                if wave>=5 and any(abs(e.x-f.pos[0])+abs(e.y-f.pos[1])<=1 for e in f.enemies):
                    self.send(b' ')
                self.send(ARROWS[route.pop(0)])
            if wave in (3,6,7):
                self.wait('Ctrl+L   화면 전체 정화')
                self.pump(1.1)
                self.send(b'\x0c')
                self.wait('SYSTEM RESTORED.')
                if wave == 6:
                    self.wait('WAVE 07_')
                print('Ctrl+L restored',wave,flush=True)
        self.wait('생존 성공')
        self.pump(.15)
        print(self.text,flush=True)


def check():
    s = Session()
    try:
        s.first()
        for code in (b'\x7f',b'\x08'):
            s.send(ARROWS['right']*3)
            s.pump(.24)
            assert s.read_field().pos == (21,8), s.text
            s.send(code)
            s.wait('BS 후퇴 3s')
            s.pump(.18)
            assert s.read_field().pos == (18,8), s.text
            print('rewind',repr(code),flush=True)
            s.pump(2.91)
        s.send(b'\r')
        s.wait('Enter 행 삭제 5s')
        s.wait('MEMORY EXHAUSTED.',32)
        print('defeat',flush=True)
        s.send(b'r')
        s.wait('guest@void')
        s.send(b'p')
        s.wait('PAUSED')
        s.resize(63,18)
        s.wait('80x24')
        s.resize(120,36)
        s.wait('PAUSED')
        s.send(b'p')
        s.wait('guest@void')
        s.resize(80,24)
        s.wait('guest@void')
        s.first()
        s.play()
        s.send(b'r')
        s.wait('guest@void')
    finally:
        s.close()
    for key in (b'\x03',signal.SIGTERM,signal.SIGINT,signal.SIGHUP):
        s = Session(120,36,True)
        s.wait('guest@void')
        s.close(key)


if __name__ == '__main__':
    check()
