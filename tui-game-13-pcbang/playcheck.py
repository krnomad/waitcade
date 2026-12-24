"""Play an actual terminal session. All decisions use visible text and real keys."""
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
from tempfile import TemporaryDirectory
import termios
import time

from art import width



class Terminal:
    def __init__(self,master):
        self.master = master
        self.decode = codecs.getincrementaldecoder('utf-8')()
        self.buf = ''
        self.rows = {}
        self.line = ''
        self.row = 1
        self.restore = False

    def resize(self,w,h):
        self.w = w
        fcntl.ioctl(self.master,termios.TIOCSWINSZ,struct.pack('HHHH',h,w,0,0))
        self.rows = {}

    def read(self):
        if select.select([self.master],[],[],.05)[0]:
            self.buf += self.decode.decode(os.read(self.master,65536))
        while self.buf:
            if self.buf[0]=='\x1b':
                m = re.match(r'\x1b\[([?0-9;]*)([a-zA-Z])',self.buf)
                if not m:
                    break
                if m[2]=='H':
                    self.row = int(m[1].split(';')[0])
                    self.line = ''
                elif m[2]=='J':
                    self.rows.clear()
                elif m[1]=='?1049' and m[2]=='l':
                    self.restore = True
                self.buf = self.buf[m.end():]
            else:
                s,esc,rest = self.buf.partition('\x1b')
                self.line += s
                self.buf = esc+rest
                if width(self.line)>=self.w or self.w<80:
                    self.rows[self.row] = self.line
        return '\n'.join(self.rows.values())

    def wait(self,pattern,timeout=5):
        start = time.monotonic()
        while time.monotonic()-start<timeout:
            view = self.read()
            if re.search(pattern,view):
                return view
        raise TimeoutError(pattern+'\n'+view)

    def send(self,keys):
        os.write(self.master,keys)


def check(speed=8):
    master,slave = pty.openpty()
    term = Terminal(master)
    before = termios.tcgetattr(slave)
    term.resize(80,24)
    started = time.monotonic()
    def log(msg):
        print(f'{time.monotonic()-started:6.2f}s  {msg}',flush=True)
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as d:
        # Keep the PTY's score separate from the player's record.
        cmd = [sys.executable,'-c',
               'import pcbang,sys; pcbang.RECORD=pcbang.Path(sys.argv.pop(1)); pcbang.main()',
               str(Path(d)/'best'),'--speed',str(speed),'--seed','13']
        proc = subprocess.Popen(cmd,stdin=slave,stdout=slave,stderr=slave)
        try:
            term.wait('첫 손님')
            term.send(b' ')
            term.wait('이용료 1,200')
            term.send(b'p')
            term.wait('계속하기')
            term.resize(48,16)
            term.wait('80x24')
            term.resize(120,36)
            term.wait('계속하기')
            term.send(b'p')
            term.wait('마감까지')
            log('첫 거래 +1,200원 · 정지 · 축소/복원')
            expanded = False
            for day in range(1,5):
                term.wait(f'{day}일 / 4')
                term.wait('기다리면 보류')
                if expanded:
                    term.wait('빈자리 [0-7]/7')
                    log(f'{day}일차 B열 확인')
                limit = time.monotonic()+65/speed+4
                last = None
                while True:
                    view = term.read()
                    if '마감 투자' in view or '최종 결산' in view:
                        break
                    if time.monotonic()>limit:
                        raise TimeoutError(view)
                    m = re.search(r'마감까지 (\d+)초',view)
                    if not m or m[1]==last:
                        continue
                    last = m[1]
                    if day<4 or int(last)>28:
                        # On day 1 let the solo wait, then take the team.
                        if day==1 and int(last) in range(47,51):
                            continue
                        term.send(b'\x1b[B\rs' if day==1 and last=='45' else b's ')
                    elif '대회 6인' in view and int(last)<=13 and '대회팀 대기' in view:
                        term.send(b'\r')
                        term.wait('대회 성공')
                        log('6명 대회 착석')
                if day==4:
                    break
                view = term.wait('다음 날 영업을 선택')
                log(f'{day}일차 마감')
                term.send(b'p')
                term.wait('계속하기')
                term.send(b'p')
                view = term.wait('다음 날 영업을 선택')
                if not expanded and day>=2:
                    term.send(b'\x1b[B')
                    term.wait('▶ B열')
                    term.send(b'\r')
                    term.wait('총 7석')
                    expanded = True
                    log('B열 구매')
                term.send(b' ')
            term.wait('대회 개최 성공')
            term.wait('다시 도전')
            record = int((Path(d)/'best').read_text())
            assert record>0
            log(f'성공 · 최고 순익 {record:,}원')
            term.send(b'r')
            term.wait('첫 손님')
            term.wait('빈자리 4/4')
            term.send(b'q')
            deadline = time.monotonic()+3
            while not term.restore and time.monotonic()<deadline:
                term.read()
            assert proc.wait(timeout=3)==0
            while select.select([master],[],[],.1)[0]:
                term.read()
            assert term.restore and termios.tcgetattr(slave)==before
            log('재도전 · 정상 종료 · 터미널 복원')
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            os.close(slave)
            os.close(master)


if __name__=='__main__':
    check(int(sys.argv[1]) if len(sys.argv)>1 else 8)
