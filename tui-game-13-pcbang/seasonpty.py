"""Drive the real launcher through a PTY, including a fresh process resume."""
import os
from pathlib import Path
import pty
import subprocess
from tempfile import TemporaryDirectory
import termios
import time

from playcheck import Terminal


def session(folder,continue_game):
    master,slave = pty.openpty()
    term = Terminal(master)
    saved = termios.tcgetattr(slave)
    term.resize(80,24)
    proc = subprocess.Popen(['./별밤 PC방.command','--seed','13','--speed','10'],
                            stdin=slave,stdout=slave,stderr=slave,
                            env=dict(os.environ,PCBANG_SAVE_DIR=folder,PYTHONDONTWRITEBYTECODE='1'))
    try:
        term.wait('L 장편 20일 시작')
        if not continue_game:
            term.send(b'l')
            term.wait('1/20일')
            term.wait('방문 인원')
            term.send(b'\033[C ')
            term.wait('A2  단골')
            term.send(b'p')
            term.wait('계속하기')
            term.resize(49,16)
            term.wait('80x24')
            term.resize(120,36)
            term.wait('계속하기')
        else:
            term.send(b'c')
            term.wait('계속하기')
            term.wait('이용료 1,200')
            term.resize(120,36)
            term.wait('1/20일')
            term.send(b'p')
            for day in range(1,21):
                if day>1:
                    term.send(b' ')
                    term.wait(f' {day}/20일')
                    term.wait('영업 시작')
                    term.send(b' ')
                deadline = time.monotonic()+10
                last = 0
                while time.monotonic()<deadline:
                    view = term.read()
                    if '마감 투자' in view or '최종 결산' in view:
                        break
                    if '대회 무산' in view:
                        raise AssertionError(view)
                    # Leave rows free on league nights and take both reservations.
                    if day%5==0:
                        if '예약 지금!' in view and time.monotonic()-last>.4:
                            term.send(b' ')
                            last = time.monotonic()
                    elif time.monotonic()-last>.14:
                        term.send(b's ')
                        last = time.monotonic()
                else:
                    raise TimeoutError(view)
                if day<20:
                    term.wait('구매 또는 영업')
                print(day,flush=True)
            term.wait('지역 리그 결승 개최 성공')
        term.send(b'q')
        deadline = time.monotonic()+3
        while not term.restore and time.monotonic()<deadline:
            term.read()
        assert proc.wait(timeout=2)==0 and term.restore and termios.tcgetattr(slave)==saved
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(master)
        os.close(slave)


if __name__=='__main__':
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
        session(folder,False)
        session(folder,True)
        print('복원 · 결승 · 터미널 정상')
