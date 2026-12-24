"""League smoke test through the real launcher, always --no-save."""
from playcheck import Terminal, route


def check(t):
    t.wait('Resize')
    t.resize(80,24)
    t.wait('L 순회 리그 시작')
    t.key(b'l')
    t.wait('01/48 문포트 예선')
    t.wait('안타 0/3')
    t.wait('펜스 116m')
    t.key(b'j')
    t.wait('스윙 좌')
    t.key(b'k')
    t.wait('스윙 중')
    for i in range(10):
        t.wait(f'{i+1:02}/10구')
        if i==1:
            t.key(b'p')
            t.wait('일 시 정 지')
            t.resize(70,20)
            t.wait('Resize')
            t.resize(120,36)
            t.wait('일 시 정 지')
            t.key(b'p')
            t.wait('01/48 문포트 예선')
            t.wait('안타 1/3')
            t.key(b'l')
            t.wait('스윙 우')
        if i:
            route(t)
        t.wait('지금 SPACE')
        t.delay(.17)
        t.key(b' ')
        t.wait('넘기기' if i==0 else 'SPACE ')
        t.delay(.45)
        t.key(b' ')
    t.wait('승리!')
    t.wait('2차전')
    t.key(b'm')
    t.wait('이어하기')
    t.key(b'l')
    t.wait('높은 공 배합')
    t.key(b' ')
    t.wait('02/48 문포트 예선')
    t.quit()


if __name__=='__main__':
    term = Terminal('256')
    try:
        check(term)
    finally:
        term.close()
