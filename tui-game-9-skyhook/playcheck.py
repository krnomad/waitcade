"""SKYHOOK live test. PTY screen reader adapted from SHADOW BLADE."""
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

from art import width
from skyhook import END


class Terminal:
    esc = re.compile(r'\x1b\[([?;0-9]*)([a-zA-Z])')

    def __init__(self,color="truecolor"):
        self.master,self.slave = pty.openpty()
        self.before = termios.tcgetattr(self.slave)
        self.decoder = codecs.getincrementaldecoder('utf-8')()
        self.pending = ''
        self.resize(60,20)
        path = Path(__file__).resolve().with_name('Skyhook.command')
        self.proc = subprocess.Popen([str(path),'--no-save','--color',color],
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


def victory(term,slow=False):
    term.key(b' ')
    term.wait('연결 성공')
    begin = time.monotonic()
    pending = None
    last = ''
    sent = 0
    seen = set()
    while time.monotonic()-begin < 60:
        term.read()
        msg = term.line(-3)
        if '완주' in term.line(term.h//2-4):
            term.wait('다시 도전')
            term.log(term.line(term.h//2))
            term.log(term.line(term.h//2+1))
            assert sent==43, sent
            assert len(seen)==9,seen
            return
        assert '추락' not in term.line(term.h//2-4),term.line(term.h//2-2)
        for word in ('노을 지붕','대나무 협곡','공중 유적','폭풍 도시','신들의 정원',
                     '마지막 도약','마지막 비행','구름 돌파','착지 성공'):
            if word not in seen and word in term.line(0)+msg:
                seen.add(word)
                term.log(word)
        label = next((s for s in ('SPACE  놓기','SPACE  연결') if s in msg),'')
        if label and label!=last:
            last = label
            if slow and sent in (7,10):
                # Stop draining the PTY on the 5th catch and 6th release.
                # Send Space while the game is blocked on a slow display.
                term.log('출력 지연 중 입력  '+label)
                time.sleep(.28)
                term.key(b' ')
                time.sleep(.12)
                sent += 1
                continue
            delay = (.35,.30) if slow and sent<17 else (.18,.14)
            pending = time.monotonic()+delay[sent%2]
        if pending and time.monotonic()>=pending:
            term.key(b' ')
            sent += 1
            pending = None
    raise AssertionError('완주 시간 초과')


def main():
    slow = "--slow" in sys.argv
    term = Terminal("256" if slow else "truecolor")
    try:
        term.wait('80x24')
        term.resize(120,36)
        term.wait('첫 고리에 연결')
        term.key(b'v')
        term.wait('DEMO')
        term.key(b'm')
        term.wait('첫 고리에 연결')
        begin = time.monotonic()
        term.key(b'   ')
        term.wait('SKYHOOK')
        term.wait('연결 성공')
        for offset in (.44,.49,.54,.59,.64):
            while time.monotonic()<begin+offset:
                term.read()
            term.key(b' ')
        term.log('Space 반복 입력')
        term.wait('SPACE  놓기')
        deadline = time.monotonic()+.18
        while time.monotonic()<deadline:
            term.read()
        term.key(b' ')
        term.wait('PERFECT')
        term.wait('가속 비행')
        term.wait('SPACE  연결')
        term.key(b' ')
        term.wait('COMBO 01')
        term.wait('연결 성공')
        assert time.monotonic()-begin<5
        term.key(b'p')
        term.wait('일시정지')
        term.resize(72,20)
        term.wait('창을 키우면')
        term.resize(120,36)
        term.wait('일시정지')
        term.key(b'\x1b')
        term.wait('SPACE  놓기')
        term.wait('고리를 지나쳤어요')
        term.key(b' ')
        term.wait('연결 성공')
        term.wait('SPACE  놓기')
        term.key(b' ')
        term.wait('고리를 놓쳤어요')
        victory(term,slow)
        term.key(b' ')
        term.wait('연결 성공')
        term.wait('COMBO 00')
        term.resize(60,20)
        term.wait('창을 키우면')
        time.sleep(1.9)
        term.resize(80,24)
        term.wait('연결 성공')
        term.wait('SPACE  놓기')
        term.quit()
    finally:
        term.close()


def expedition_check():
    term = Terminal('256')
    try:
        term.wait('80x24')
        term.resize(80,24)
        term.wait('군도 원정 시작')
        term.key(b'e')
        term.wait('귤빛 포구')
        term.wait('정확한 해제')
        term.wait('SPACE  놓기')
        term.key(b' ')
        term.wait('SPACE  연결')
        term.key(b' ')
        term.wait('연결 성공')
        term.key(b'p')
        term.wait('군도 원정   /   일시정지')
        term.resize(72,18)
        term.wait('창을 키우면')
        term.resize(120,36)
        term.wait('이동 고리')
        term.key(b'\x1b')
        term.wait('추락')
        term.key(b'r')
        term.wait('첫 항로')
        term.wait('콤보 000')
        for _ in range(11):
            for cue,delay in (('SPACE  놓기',.16),('SPACE  연결',.18)):
                term.wait(cue)
                until = time.monotonic()+delay
                while time.monotonic()<until:
                    term.read()
                term.key(b' ')
        term.wait('민트색 별길')
        term.wait('SPACE  별길')
        term.key(b' ')
        term.wait('별길  /  다음 거점까지 8고리')
        term.key(b'm')
        term.wait('원정 이어하기  1/70')
        term.key(b'e')
        term.wait('민트색 별길')
        term.quit()
    finally:
        term.close()


if __name__=='__main__':
    if '--expedition' in sys.argv:
        expedition_check()
    else:
        main()
