"""Play the launcher in a PTY. Decisions use only the visible instructions."""
import codecs
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import struct
import subprocess
import termios
import time

from paint import width
from moonshot import LEAVE


class Terminal:
    esc = re.compile(r'\x1b\[([?;0-9]*)([a-zA-Z])')

    def __init__(self,color="truecolor"):
        self.master,self.slave = pty.openpty()
        self.before = termios.tcgetattr(self.slave)
        self.decoder = codecs.getincrementaldecoder('utf-8')()
        self.pending = ''
        self.resize(60,20)
        path = Path(__file__).resolve().with_name('Moonshot.command')
        self.proc = subprocess.Popen([str(path),"--no-save","--color",color],
                                     stdin=self.slave,stdout=self.slave,stderr=self.slave)
        self.begin = time.monotonic()

    def resize(self,w,h):
        self.w,self.h = w,h
        self.clear()
        fcntl.ioctl(self.slave,termios.TIOCSWINSZ,struct.pack('HHHH',h,w,0,0))

    def clear(self):
        self.lines = [[' ']*self.w for _ in range(self.h)]
        self.x = self.y = 0

    def read(self):
        if not select.select([self.master],[],[],.15)[0]:
            return
        self.pending += self.decoder.decode(os.read(self.master,131072))
        i = 0
        while i<len(self.pending):
            ch = self.pending[i]
            if ch=='\033':
                m = self.esc.match(self.pending,i)
                if m is None:
                    break
                if m[2]=='J':
                    self.clear()
                elif m[2]=='H':
                    self.y,self.x = (map(lambda n:int(n)-1,m[1].split(';')) if m[1] else (0,0))
                i = m.end()
            else:
                n = width(ch)
                if 0<=self.y<self.h and self.x+n<=self.w:
                    self.lines[self.y][self.x:self.x+n] = [' ' if ch=='▀' else ch]+['']*(n-1)
                self.x += n
                i += 1
        self.pending = self.pending[i:]

    def line(self,row):
        return ''.join(self.lines[row]).strip()

    def delay(self,seconds):
        # Drain the PTY while waiting, just like a real terminal emulator.
        until = time.monotonic()+seconds
        while time.monotonic()<until:
            if select.select([self.master],[],[],max(0,until-time.monotonic()))[0]:
                self.read()

    def wait(self,word,timeout=4):
        deadline = time.monotonic()+timeout
        while time.monotonic()<deadline:
            self.read()
            if any(word in self.line(j) for j in range(self.h)):
                self.log(word)
                return
        raise AssertionError((word,[self.line(j) for j in range(self.h) if self.line(j)]))

    def log(self,word):
        print(f'{time.monotonic()-self.begin:5.2f}  {word}',flush=True)

    def key(self,b):
        os.write(self.master,b)

    def quit(self,signal=None):
        if signal:
            self.proc.send_signal(signal)
        else:
            self.key(b'q')
        tail = b''
        while LEAVE.encode() not in tail and select.select([self.master],[],[],2)[0]:
            tail += os.read(self.master,131072)
        assert LEAVE.encode() in tail
        assert self.proc.wait(2)==0
        assert termios.tcgetattr(self.slave)==self.before
        self.log('종료 및 터미널 복원')

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        os.close(self.master)
        os.close(self.slave)


def route(term):
    """Read the Korean course indicator, then physically send CSI arrow bytes."""
    deadline = time.monotonic()+4
    while time.monotonic()<deadline:
        term.read()
        m = re.search(r'코스 (.+?) +/ +조준',term.line(-3))
        if m and '?' not in m[1]:
            target = m[1]
            for text,b in (('왼쪽',b'D'),('오른쪽',b'C'),('위',b'A'),('아래',b'B')):
                if text in target:
                    term.key(b'\033['+b)
            term.wait('조준 일치' if '가운데 그대로' not in term.line(-3) else '가운데 그대로')
            return target
    raise AssertionError(term.line(-3))


def play(term):
    term.wait('Resize')
    term.resize(120,36)
    term.wait('10구 도전')
    term.key(b' ')
    start = time.monotonic()
    for num in range(1,11):
        term.wait(f'{num:02}/10구')
        if num==1:
            term.wait('가운데 그대로')
        elif num==4:
            # Swing before the fastball travels, and deliberately aim off the plate.
            term.wait('코스 ')
            term.key(b'\x1b[A')
            term.delay(1.14)
            term.key(b' ')
            term.wait('헛스윙')
            term.wait('너무 빠름')
            term.wait('조준 이동')
        elif num==5:
            # The curve dives into a corner. Staying in the center misses it.
            term.wait('지금 SPACE')
            term.delay(.17)
            term.key(b' ')
            term.wait('헛스윙')
            term.wait('조준 이동')
        else:
            if num==6:
                term.wait('찬스볼')
            if num==9:
                # Spend the one replay after intentionally missing the legend.
                term.wait('지금 SPACE')
                term.key(b' ')
                term.wait('Z 이 공 다시 치기')
                term.key(b'z')
                term.wait('다시 치기')
                term.wait('09/10구')
            route(term)
        if num not in (4,5):
            term.wait('지금 SPACE')
            lead = .19 if num<=2 else .195
            term.delay(lead-.018+{6:.47, 7:.20}.get(num,0))
            term.key(b' ')
            if num==6:
                term.wait('너무 늦음')
                term.wait('파울')
            elif num==7:
                term.wait('안타')
            else:
                term.wait('완벽한 정타!')
                term.wait('홈런')
            if num==1:
                term.wait('비거리 신기록!')
                elapsed = time.monotonic()-start
                assert elapsed<5,elapsed
                term.log(f'첫 타격 {elapsed:.2f}s')
            if num==2:
                term.wait('충전 완료')
            if num==3:
                term.wait('전광판 직격!')
                term.wait('파워 스윙')
                term.log(term.line(-3))
                # Let the entire camera sequence play out.
                term.wait('04/10구',5)
                continue
        term.log(term.line(-3)+' '+term.line(-2))
        term.delay(.40)
        term.key(b' ')
    term.wait('10구 결과')
    term.wait('별 4 / 5')
    term.wait('다시 도전')
    term.log(term.line(term.h//2-6))
    term.key(b' ')
    term.wait('01/10구')
    term.wait('가운데 그대로')
    term.key(b'p')
    term.wait('일 시 정 지')
    term.resize(64,20)
    term.wait('Resize')
    term.resize(96,29)
    term.wait('일 시 정 지')
    term.key(b'\x1b')
    term.wait('가운데 그대로')
    term.key(b'\x1b[')
    term.delay(.01)
    term.key(b'D')
    term.wait('조준 왼쪽')
    term.key(b'r')
    term.wait('조준 중앙')
    term.quit()


def resize_check(term):
    import signal
    term.resize(80,24)
    term.wait('10구 도전')
    term.key(b'v')
    term.wait('AUTO DEMO')
    term.key(b' ')
    term.wait('가운데 그대로')
    term.delay(.25)
    term.resize(72,20)
    term.wait('Resize')
    term.delay(3.7)
    term.resize(120,36)
    term.wait('01/10구')
    term.wait('가운데 그대로')
    term.wait('지켜봄',5)
    term.quit(signal.SIGTERM)


if __name__=='__main__':
    t = Terminal()
    try:
        play(t)
    finally:
        t.close()
    t = Terminal("256")
    try:
        resize_check(t)
    finally:
        t.close()
