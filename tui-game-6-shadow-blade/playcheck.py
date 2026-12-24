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
import sys
import termios
import time

from ink import width
from shadow_blade import END


class Terminal:
    esc = re.compile(r'\x1b\[([?;0-9]*)([a-zA-Z])')

    def __init__(self):
        self.master,self.slave = pty.openpty()
        self.before = termios.tcgetattr(self.slave)
        self.decoder = codecs.getincrementaldecoder('utf-8')()
        self.pending = ''
        self.resize(60,20)
        path = Path(__file__).resolve().with_name('ShadowBlade.command')
        self.proc = subprocess.Popen([str(path),'--color','truecolor'],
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

    def quit(self):
        self.key(b'q')
        tail = b''
        while END.encode() not in tail and select.select([self.master],[],[],2)[0]:
            tail += os.read(self.master,131072)
        assert END.encode() in tail
        assert self.proc.wait(2)==0
        assert termios.tcgetattr(self.slave)==self.before
        self.log('종료 및 터미널 복원')

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        os.close(self.master)
        os.close(self.slave)


def victory(term,mistakes):
    term.key(b'r')
    term.wait('금빛 섬광에')
    started = time.monotonic()
    prev = ''
    sent = set()
    missed = set()
    reasons = set()
    while time.monotonic()-started < 75:
        term.read()
        msg = term.line(-3)
        for reason in ('반격 기회를 놓쳤','일섬을 놓쳤','돌진은 패링 불가'):
            if reason in msg and reason not in reasons:
                reasons.add(reason)
                term.log(reason)
        if '승리' in term.line(term.h//2-2):
            term.wait('다시 도전')
            assert {'지금 X','패링 성공','일 섬','지금 SPACE'} <= sent
            if mistakes:
                assert len(reasons)==3, reasons
            else:
                assert '피격' not in sent
            term.log(term.line(term.h//2))
            term.log(term.line(term.h//2+1))
            return
        assert '패배' not in term.line(term.h//2-2)
        for text,key in [('지금 SPACE',b' '),('J   반격',b'j'),('F   일섬',b'f'),
                         ('지금 X',b'x'),('다음 섬광',None),('금빛 섬광',None),('명중',None),
                         ('패링 성공',None),('피격',None),('일 섬',None)]:
            if text in msg:
                if text!=prev:
                    term.log(msg)
                    sent.add(text)
                    if mistakes and key in (b'j',b'f',b'x') and key not in missed:
                        missed.add(key)
                        key = b' ' if key==b'x' else None
                    if key:
                        time.sleep(.20)
                        term.key(key)
                    prev = text
                break
        if '패링 성공' in msg:
            sent.add('패링 성공')
        if '일   섬' in term.line(-2):
            sent.add('일 섬')
    raise TimeoutError(term.line(-3))


def main():
    term = Terminal()
    try:
        term.wait('80x24')
        term.resize(80,24)
        term.wait('결투 시작')
        term.key(b'v')
        term.wait('직접 시작')
        term.key(b' ')
        term.wait('금빛 섬광에')
        term.key(b'p')
        term.wait('일 시 정 지')
        term.resize(120,36)
        term.wait('일 시 정 지')
        term.key(b'r')
        start = time.monotonic()
        term.key(b'\033[C')
        term.wait('지금 SPACE')
        time.sleep(.3)
        term.key(b' ')
        term.wait('패링 성공')
        assert time.monotonic()-start < 5
        term.key(b'j')
        term.wait('반격 명중')
        term.wait('금빛 섬광에')
        term.key(b' ')
        term.wait('너무 일러요')
        term.wait('너무 이른 패링')
        term.wait('패링이 늦었습니다')
        term.wait('패배',16)
        term.key(b' ')
        term.wait('금빛 섬광에')
        victory(term,'--mistakes' in sys.argv)
        term.key(b'r')
        term.wait('금빛 섬광에')
        term.key(b'm')
        term.wait('결투 시작')
        term.quit()
    finally:
        term.close()


if __name__=='__main__':
    main()
