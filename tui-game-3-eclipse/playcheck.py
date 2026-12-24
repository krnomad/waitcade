"""Optional real-time run. Only text decoded from the live PTY guides the player."""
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

from eclipse import LEAVE
from pixels import width

CSI = re.compile(r'\x1b\[([\d;?]*)([a-zA-Z])')


class Screen:
    """Read the cursor positions, clears and text used by the terminal front end."""
    def __init__(self):
        self.pending = ''
        self.decoder = codecs.getincrementaldecoder('utf8')()
        self.row = self.x = 0
        self.clear()

    def clear(self):
        self.lines = [[' ']*120 for _ in range(36)]

    def read(self, data):
        self.pending += self.decoder.decode(data)
        i = 0
        while i < len(self.pending):
            ch = self.pending[i]
            if ch == '\x1b':
                code = CSI.match(self.pending, i)
                if not code:
                    break
                if code[2] == 'H':
                    self.row, self.x = (int(a)-1 for a in code[1].split(';'))
                elif code[2] == 'J':
                    self.clear()
                i = code.end()
            else:
                n = width(ch)
                self.lines[self.row][self.x:self.x+n] = [ch]+['']*(n-1)
                self.x += n
                i += 1
        self.pending = self.pending[i:]

    def line(self, row):
        return ''.join(self.lines[row]).replace('▀', ' ').strip()


def fly(master, rush):
    screen = Screen()
    started = time.monotonic()
    last = ''
    up = left = True
    running = rush
    # A PTY may fragment one frame into many reads.
    cleared = 0
    while time.monotonic()-started < (300 if rush else 90):
        if not select.select([master], [], [], 30)[0]:
            raise TimeoutError("터미널 출력이 멈췄습니다.")
        screen.read(os.read(master, 65536))
        if not running and '출격' in screen.line(-1):
            running = True
            os.write(master, b' ')
        if rush and '다음 전투' in screen.line(21) and last != '다음 전투':
            print(screen.line(16), flush=True)
            assert '반사 6회' in screen.line(16)
            cleared += 1
            last = '다음 전투'
            os.write(master, b' ')
        msg = screen.line(-2)
        for token in ('지금 SPACE','낙뢰   좌우','열풍   위아래','반사 성공','명중','피격',
                      '깃털비   오른쪽','깃털비   왼쪽','발톱   위아래','파동   지금 X'):
            if token not in msg or last == token:
                continue
            print(f'{time.monotonic()-started:5.2f}s  {token}', flush=True)
            if token == '지금 SPACE':
                os.write(master, b' ')
            elif token.startswith('깃털비'):
                os.write(master, b'dx' if '오른쪽' in token else b'ax')
            elif token.startswith('발톱'):
                os.write(master, b'wx' if up else b'sx')
                up = not up
            elif token.startswith('파동'):
                os.write(master, b'x')
            elif token.startswith('낙뢰'):
                os.write(master, b'\x1b[D' if left else b'\x1b[C')
                left = not left
            elif token.startswith('열풍'):
                os.write(master, b'w' if up else b's')
                up = not up
            last = token
        if ('같은 순서 재도전' in screen.line(21) if rush else '다시 도전' in screen.line(20)):
            summary = screen.line(13 if rush else 14)
            print(summary, screen.line(16))
            assert ('전원 격파' in summary and cleared == 3) if rush else '승리' in summary
            assert '반사 6회' in screen.line(16)
            os.write(master, b'q')
            tail = bytearray()
            while LEAVE.encode() not in tail and select.select([master], [], [], 2)[0]:
                tail.extend(os.read(master, 65536))
            assert LEAVE.encode() in tail
            return
    raise TimeoutError("전투 결과를 읽지 못했습니다.")


def main():
    master, slave = pty.openpty()
    original = termios.tcgetattr(slave)
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH',36,120,0,0))
    path = Path(__file__).resolve().with_name('Eclipse.command')
    rush = '--rush' in sys.argv
    args = [str(path), '--color', 'truecolor']
    if not rush:
        args.append('--menu')
    proc = subprocess.Popen(args,
                            stdin=slave, stdout=slave, stderr=slave)
    try:
        fly(master, rush)
        status = proc.wait(timeout=2)
        assert status == 0
        select.select([slave], [], [], 0)
        assert original == termios.tcgetattr(slave)
        print("터미널 복원 확인")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(master)
        os.close(slave)


if __name__ == '__main__':
    main()
