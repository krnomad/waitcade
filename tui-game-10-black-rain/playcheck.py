"""End-to-end checks on real POSIX PTYs. No game internals or time acceleration."""
from concurrent.futures import ThreadPoolExecutor
import codecs
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import signal
import struct
import subprocess
import sys
import termios
import time
from tempfile import TemporaryDirectory
import unicodedata

CSI = re.compile(r'\x1b\[([?;0-9]*)([A-Za-z])')
ROOT = Path(__file__).resolve().parent


class Terminal:
    def __init__(self, w, h, options):
        self.master, self.slave = pty.openpty()
        self.old = termios.tcgetattr(self.slave)
        self.decoder = codecs.getincrementaldecoder('utf8')()
        self.pending = ''
        self.tail = b''
        self.fg = self.bg = 0
        self.resize(w, h)
        self.proc = subprocess.Popen([sys.executable, 'black_rain.py', '--seed', '10',
                                      '--color', 'truecolor', *options], cwd=ROOT,
                                     stdin=self.slave, stdout=self.slave, stderr=self.slave)

    def resize(self, w, h):
        self.w, self.h = w, h
        self.clear()
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack('HHHH', h, w, 0, 0))

    def clear(self):
        self.cells = [[(' ', 0, 0)]*self.w for _ in range(self.h)]
        self.x = self.y = 0

    def feed(self, data):
        self.tail = (self.tail+data)[-1024:]
        s = self.pending+self.decoder.decode(data)
        i = 0
        while i < len(s):
            if s[i] == '\x1b':
                match = CSI.match(s, i)
                if not match:
                    break
                params, code = match.groups()
                i = match.end()
                if code == 'J':
                    self.clear()
                elif code == 'H':
                    self.y, self.x = (int(j)-1 for j in (params or '1;1').split(';'))
                elif code == 'm' and ';2;' in params:
                    part, _, r, g, b = map(int, params.split(';'))
                    color = (r << 16)+(g << 8)+b
                    if part == 38:
                        self.fg = color
                    else:
                        self.bg = color
                continue
            ch = s[i]
            i += 1
            if self.x < self.w and self.y < self.h:
                self.cells[self.y][self.x] = ch, self.fg, self.bg
                if unicodedata.east_asian_width(ch) in 'WF' and self.x+1 < self.w:
                    self.x += 1
                    self.cells[self.y][self.x] = None
            self.x += 1
        self.pending = s[i:]

    def read(self, timeout):
        if select.select([self.master], [], [], timeout)[0]:
            self.feed(os.read(self.master, 65536))

    def line(self, n):
        return ''.join(cell[0] for cell in self.cells[n] if cell)

    def wait(self, word, timeout=5, row=None):
        end = time.monotonic()+timeout
        while time.monotonic() < end:
            self.read(.04)
            if word in (self.line(row) if row is not None else '\n'.join(self.line(i) for i in range(self.h))):
                return
        raise AssertionError((word, self.line(0), self.line(-2), self.line(self.h//2-2), self.tail[-120:]))

    def send(self, s):
        os.write(self.master, s.encode())

    def aim(self, dx, dy):
        self.send(('\x1b[C' if dx > 0 else '\x1b[D')*abs(dx)+
                  ('\x1b[B' if dy > 0 else '\x1b[A')*abs(dy))

    def capture(self, name):
        if '--stills' in sys.argv:
            from preview import still
            (ROOT/'.check').mkdir(exist_ok=True)
            still(ROOT/'.check'/('pty-'+name+'.png'), [row[:] for row in self.cells])

    def settle(self, seconds=.08):
        end = time.monotonic()+seconds
        while time.monotonic() < end:
            self.read(.01)

    def finish(self, sig=None):
        if sig:
            self.proc.send_signal(sig)
        else:
            self.send('q')
        end = time.monotonic()+3
        while self.proc.poll() is None and time.monotonic() < end:
            self.read(.03)
        self.settle(.08)
        assert self.proc.poll() == 0, self.tail
        assert self.tail.endswith(b'\x1b[?1003l\x1b[?1006l\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l'), self.tail[-90:]
        assert termios.tcgetattr(self.slave) == self.old


@contextmanager
def terminal(w, h, *options):
    t = Terminal(w, h, options)
    try:
        yield t
    finally:
        if t.proc.poll() is None:
            t.proc.terminate()
            while t.proc.poll() is None:
                t.read(.03)
        os.close(t.master)
        os.close(t.slave)


def victory():
    with terminal(120, 36) as t:
        t.wait('사냥 시작')
        t.send(' ')
        t.wait('WALKER')
        t.wait('9.5s', row=0)
        t.capture('walker')
        t.send(' ')
        t.wait('사냥 성공')
        t.wait('CRAWLER', row=0)
        t.aim(0, 7)
        t.wait('10.2s', row=0)
        t.send(' ')
        t.wait('명중')
        t.wait('8.9s', row=0)
        t.send(' ')
        t.wait('WING', row=0)
        t.aim(0, -12)
        t.wait('10.9s', row=0)
        t.send(' ')
        t.wait('장전', row=0)
        t.aim(0, 7)
        # The fourth round starts a 1.7 s reload. Catch the next low pass.
        t.aim(0, -4)
        t.wait('7.3s', row=0)
        t.send(' ')
        t.wait('TWINS', row=0)
        t.aim(-5, 4)
        t.wait('11.6s', row=0)
        t.send(' ')
        t.wait('명중')
        t.wait('10.6s', row=0)
        t.send(' ')
        t.wait('비가 멎었다')
        t.settle(.18)
        t.capture('silence')
        t.settle(.98)
        # Detect the portrait by density, independently of its exact timing.
        end = time.monotonic()+.55
        while sum(bool(cell and cell[2]) for row in t.cells for cell in row) < 1800:
            t.read(.01)
            assert time.monotonic() < end, 'missing flash'
        t.settle(.04)
        t.capture('flash')
        t.aim(2, -1)
        t.wait('14.1s', row=0)
        t.capture('palm')
        t.send(' ')
        t.wait('반대편 손')
        t.aim(6, 0)
        t.wait('11.6s', row=0)
        t.send(' ')
        t.wait('사냥 완료')
        t.wait('처치 6/6')
        t.wait('SPACE 재도전')
        t.settle(.1)
        t.capture('won')
        t.send(' ')
        t.wait('WALKER', row=0)
        t.finish()
        print('120x36 keyboard victory, portrait, palm, restart, Q and restoration OK', flush=True)


def failure():
    with terminal(80, 24) as t:
        t.wait('사냥 시작')
        t.send(' f')
        t.wait('섬광 약함')
        t.aim(-18, 0)
        for _ in range(4):
            t.send(' ')
            t.settle(.42)
        t.wait('장전', row=0)
        t.wait('탄약 I I I I', row=0)
        t.send('p')
        t.wait('일시 정지')
        t.resize(48, 14)
        t.wait('80x24')
        t.resize(80, 24)
        t.wait('일시 정지')
        t.send('p')
        t.wait('습격!', 12)
        t.wait('사냥 실패', 28)
        t.wait('SPACE 재도전')
        t.settle(.1)
        t.capture('lost')
        t.send('r')
        t.wait('기회 + + +', row=0)
        t.send('\x1b[<35;41;13M\x1b[<0;41;13M')
        t.wait('사냥 성공')
        t.finish(signal.SIGINT)
        print('80x24 misses, reload, pause, resize, loss, restart, SGR click, SIGINT and restoration OK', flush=True)


def demo():
    with terminal(80, 24, '--demo', '--reduced-flash') as t:
        t.wait('AUTO')
        t.wait('사냥 완료', 35)
        t.finish(signal.SIGTERM)
        print('80x24 demo victory, SIGTERM and restoration OK', flush=True)


def expedition():
    with terminal(80, 24) as t:
        t.wait('야간 원정 시작')
        t.send('nf')
        t.wait('외곽선 / 첫 물보라', row=0)
        t.wait('섬광 약함', row=-1)
        t.wait('흰 물방울 바로 아래를 쏴라', row=1)
        t.send(' ')
        t.wait('1/17', row=1)
        t.send('rp')
        t.wait('일시 정지')
        t.resize(60, 17)
        t.wait('80x24')
        t.resize(120, 36)
        t.wait('일시 정지')
        t.send('p')
        t.settle(.5)
        t.send('\x1b[<0;61;19M')
        t.wait('2/17', row=1)
        t.finish()
    with terminal(120, 36, '--reduced-flash') as t:
        t.wait('이어하기 01/40')
        t.send('n')
        t.wait('0/17', row=1)
        t.send('\x1b[C ')
        t.wait('1/17', row=1)
        t.finish(signal.SIGTERM)
    print('campaign HUD, pause, resize, SGR, checkpoint, resume, restoration OK', flush=True)


if __name__ == '__main__':
    with TemporaryDirectory() as folder, ThreadPoolExecutor(4) as pool:
        os.environ['BLACK_RAIN_HOME'] = folder
        checks = [pool.submit(fn) for fn in (victory, failure, demo, expedition)]
        for check in checks:
            check.result()
