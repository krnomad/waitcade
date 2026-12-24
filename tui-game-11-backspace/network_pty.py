"""Real-time campaign smoke test, reusing the original ANSI decoder."""
from tempfile import TemporaryDirectory
from unittest.mock import patch

from campaign import Campaign, load
from engine import FIRST, DIR, add
from network_check import plan
from playcheck import Session, ARROWS


def check():
    with TemporaryDirectory() as root, patch.dict('os.environ',BACKSPACE_SAVE=root+'/test.json'):
        s = Session()
        try:
            s.wait('장편 복구')
            s.send(b'c')
            s.wait('A를 감싸세요')
            assert 'P 도움' in s.text and 'X 선 끊기' in s.text
            for direction in FIRST:
                s.send(ARROWS[direction])
                s.pump(.17)
            s.wait('남은 연결 F')
            s.send(b'p')
            s.wait('PAUSED')
            s.resize(64,19)
            s.wait('80x24')
            s.resize(120,36)
            s.wait('PAUSED')
            s.send(b'p')
            s.wait('남은 연결 F')
            # Mirror the two remaining legs with a local copy of the board.
            g = Campaign()
            for k in FIRST:
                g.press(k)
                for _ in range(5):
                    g.step()
            while not g.stage:
                s.send(b'x')
                g.press('cut')
                for q in plan(g,False):
                    k = next(k for k,v in DIR.items() if add(g.pos,v)==q)
                    s.send(ARROWS[k])
                    s.pump(.17)
                    g.press(k)
                    for _ in range(5):
                        g.step()
            s.wait('02/30')
            s.wait('갈림길')
            assert load().stage==1
        finally:
            s.close()
        s = Session(120,36)
        try:
            s.wait('장편 복구')
            s.send(b'c')
            s.wait('02/30')
            s.wait('갈림길')
            s.send(b'a')
            s.pump(.18)
            s.send(b'\x7f')
            s.wait('BS 후퇴 3s')
            s.send(b'\t')
            s.wait('Tab 점프 6s')
            s.send(b'r')
            s.wait('02/30')
            s.pump(.2)
            assert 'Tab 점프 6s' not in s.text and '체크포인트' in s.text
        finally:
            s.close()
        print('campaign restored at 02/30')
        # Exercise the last paired boss, final purge and completed save in real time.
        g = Campaign(29,'12121')
        g.checkpoint()
        s = Session()
        try:
            s.wait('장편 복구')
            s.send(b'c')
            s.wait('동시 AD')
            while g.mode=='play':
                path = plan(g,False)
                for q in ['cut']+path:
                    if 'Space 보호   X' in s.text and ('이탈' in s.text or 'ERROR' in s.text):
                        s.send(b' ')
                        s.pump(.17)
                    if q=='cut':
                        s.send(b'x')
                        g.press('cut')
                    else:
                        key = next(k for k,v in DIR.items() if add(g.pos,v)==q)
                        s.send(ARROWS[key])
                        g.press(key)
                    s.pump(.17)
                    for _ in range(5):
                        g.step()
                    assert g.mode!='lost' and 'MEMORY EXHAUSTED' not in s.text, s.text
            s.wait('화면 전체 정화')
            s.send(b'\x0c')
            s.wait('30개 구간 복구 완료',8)
            assert load().mode=='won'
            s.send(b'n')
            s.wait('01/30')
            assert load().stage==0
        finally:
            s.close()
        print('final purge and replay OK')


if __name__=='__main__':
    check()
