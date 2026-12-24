"""Read the visible Korean cues and fight the last master in a real PTY."""
import os
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch

from playcheck import Terminal
from road import TOTAL, save, load


def finale(t):
    t.wait('80x24')
    t.resize(80,24)
    t.wait('39/40 승')
    t.key(b'c')
    t.wait('검성 무명')
    t.key(b' ')
    t.wait('40/40')
    prev = ''
    keys = 0
    phases = set()
    deadline = time.monotonic()+120
    while time.monotonic()<deadline:
        t.read()
        if '칼집을 잇다' in t.line(t.h//2-4):
            t.wait('무명검 계승')
            assert load()==(TOTAL,1)
            assert len(phases)==3
            t.log(f'결말 도달 · 전투 입력 {keys}회')
            return
        for phase in ('1식','2식','3식'):
            if phase in t.line(0) and phase not in phases:
                t.log(phase)
                phases.add(phase)
        msg = t.line(-3)
        if msg==prev:
            continue
        prev = msg
        assert not any(word in msg for word in ('피격','놓쳤','너무 빨라요')),msg
        for cue,key in [('한 발',msg[:1].lower().encode()),('지금 SPACE',b' '),
                        ('지금 J',b'j'),('지금 X',b'x'),('지금 F',b'f'),
                        ('일섬',b'f'),('J   반격',b'j')]:
            if cue in msg:
                time.sleep(.22)
                t.key(key)
                keys += 1
                break
    raise TimeoutError(prev)


if __name__=='__main__':
    with TemporaryDirectory(dir='.') as tmp, patch.dict(os.environ,SHADOW_BLADE_HOME=os.path.abspath(tmp)):
        assert save(TOTAL-1,1)
        term = Terminal()
        try:
            finale(term)
            term.quit()
        finally:
            term.close()
