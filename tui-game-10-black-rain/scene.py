"""Terminal cells shared by ANSI output and GIF export."""
import math
import unicodedata

from hunt import FPS, MAG
from night import KITS, RULES, FINALE
from route import MISSIONS
from shapes import H, W, NAMES

ICE, WHITE, BLUE, DIM = 0x9FC7E1, 0xE6FAFF, 0x6394BA, 0x304E6A
GOLD, RED, MINT = 0xFFCA56, 0xFF634B, 0x60FFE6
RAIN = (0x1B344D, 0x274B69, 0x386786, 0x5085A7, 0x6BA6C7)


def width(s):
    return sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in s)


def fade(c, t):
    return sum(int((c >> i & 255)*t) << i for i in (16, 8, 0))


class Frame:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ph = (h-4)*2
        self.p = [[0]*w for _ in range(2*h)]
        self.labels = {}

    def pos(self, x, y):
        return int((x+.5)*self.w/W), 4+int((y+.5)*self.ph/H)

    def dot(self, x, y, c):
        if 0 <= x < self.w and 4 <= y < self.ph+4:
            self.p[y][x] = c
            self.labels.pop((x, y//2), None)

    def text(self, x, y, s, fg=WHITE, bg=0):
        for ch in s:
            n = width(ch)
            if 0 <= x <= self.w-n and 0 <= y < self.h:
                self.labels[x, y] = ch, fg, bg
                if n == 2:
                    self.labels[x+1, y] = None
            x += n

    def center(self, y, s, fg=WHITE, bg=0):
        self.text((self.w-width(s))//2, y, s, fg, bg)

    def cells(self):
        for y in range(self.h):
            row = []
            for x, (a, b) in enumerate(zip(self.p[y*2], self.p[y*2+1])):
                row.append(self.labels.get((x, y), ('▀' if a != b else ' ', a, b)))
            yield row


def rain(c, g):
    storm = g.storm
    owners = {b.id: b for b in g.targets}
    for x, y, speed, shade in storm.drops:
        if y < 0:
            continue
        u, v = c.pos(x, y)
        if v >= c.ph+4:
            continue
        if shade < 4:
            streak = {0: '|', 1: chr(92), -1: '/'}[storm.wind]
            c.text(u, v//2, streak if speed > 1.9 else "'", RAIN[shade])
        else:
            c.dot(u, v-1, DIM)
            c.dot(u, v, RAIN[shade])
    for x, age in storm.floor:
        u, v = c.pos(x, H-1)
        for d in (-1, 1):
            c.dot(u+d*(age//2), v, RAIN[3-age//2])
        if age <= 2:
            c.dot(u, v-1, ICE)
    for ident, x, y, _, life in storm.beads:
        b = owners.get(ident)
        if b:
            u, v = c.pos(b.x+x*b.s, b.y+y*b.s)
            c.dot(u, v, WHITE if life > 12 else ICE if life > 7 else BLUE)
    for x, y, _, _, life in storm.spray:
        u, v = c.pos(x, y)
        if 4 <= v < c.ph+4 and 0 <= u < c.w:
            if life > 5:
                c.dot(u, v, WHITE)
            elif not c.p[v][u]:
                c.text(u, v//2, '.' if v % 2 else "'", ICE if life > 2 else BLUE)


# A carved storm mask, visible only during the nine lightning ticks.
def titan(c, reduced):
    palette = [0, 0x0C1926, 0x172D43, 0x264765, 0x3D688B, 0x6597B7,
               0x8FC3DB, 0xBDE6FE, 0xF4FFFF]
    if reduced:
        palette = [fade(col, .45) for col in palette]
    for row in range(c.ph):
        y = row*60/c.ph
        for col in range(c.w):
            x = abs((col+.5)*120/c.w-60)
            noise = (col*17+row*61+row*col*7) % 13
            tone = 2 if y < 42 else 1
            if 29 < x < 40 and y < 27:
                tone = 4
            if y > 35+x*.24:
                tone = 0 if int(y-x*.29) % 7 else 2
            # Outer horns, crown, temporal plates.
            if 22+y*.18 < x < 40-y*.34 and y > 3+(40-x)*.53 and y < 34:
                tone = 5 if x > 38-y*.34 else 0
            edge = min(28, 24+y*.39, 35-(y-25)*.78)
            if x < edge:
                tone = 1 if x < edge-4 else 0
                if y < 21-x*.34:
                    tone = 2+int(x < 17)+int(x < 9)
                    if abs(x-6-y*.36) < 1 or abs(y+x*.34-16) < 1:
                        tone = 6
                    if x < 1+y*.18:
                        tone = 0
                if 14 < y+x*.38 < 23:
                    tone = 0
                if 3 < x < 23 and 23 < y+x*.38 < 26+(1-x/25)*3:
                    tone = 5 if y+x*.38 < 25 else 2
                # Under deep brows the slits flare white, with vertical pupils.
                if 5 < x < 20 and abs(y+x*.32-25.4) < 2.1-abs(x-12)*.18:
                    tone = 8 if abs(x-12) > .72 else 1
                if 26 < y+x*.32 < 33 and 5 < x < 24:
                    tone = 3 if y+x*.32 < 29 else 1
                if 28 < y < 46 and abs(x-(25-(y-28)*.8)) < 3:
                    tone = 4 if noise > 2 else 3
                if 24 < y < 35 and x < (y-22)*.49:
                    tone = 5 if x < 1 else 2
                if y > 35-abs(x)*.17 and x < 14:
                    tone = 0
                    if abs(y-40+x*.21) < 7-x*.17 and int(x)%4 in (1, 2):
                        tone = 4 if y < 41 else 2
                if x > edge-1:
                    tone = 6
                if noise == 0 and tone in (2, 3, 4):
                    tone -= 1
            # Forks behind the head.
            bolt = 48+4*math.sin(row*.55)+row%7*.74-y*.12
            if y < 46 and (abs(x-bolt) < .9 or
                           (14 < y < 33 and abs(x-36-y*.7-row%3) < .7)):
                tone = 8
            c.dot(col, row+4, palette[tone])


FONT = {
    'B': ('11110','10001','11110','10001','11110'),
    'L': ('10000','10000','10000','10000','11111'),
    'A': ('01110','10001','11111','10001','10001'),
    'C': ('01111','10000','10000','10000','01111'),
    'K': ('10001','10010','11100','10010','10001'),
    'R': ('11110','10001','11110','10010','10001'),
    'I': ('111','010','010','010','111'),
    'N': ('10001','11001','10101','10011','10001'),
    ' ': ('00',)*5
}


def title(c, g):
    y = c.h//2-5
    for j in range(y-2, y+9):
        c.text(0, j, ' '*c.w)
    c.center(y-1, '1 0    /    빗 속 의   사 냥 꾼', BLUE)
    for j in range(5):
        bits = '0'.join(FONT[ch][j] for ch in 'BLACK RAIN')
        scale = 2 if c.w >= len(bits)*2+4 else 1
        x = (c.w-len(bits)*scale)//2
        for i, bit in enumerate(bits):
            if bit == '1':
                for dx in range(scale):
                    u = x+i*scale+dx
                    c.dot(u, 2*(y+j+1), (WHITE, WHITE, ICE, ICE, BLUE)[j])
                    c.dot(u, 2*(y+j+1)+1, (ICE, WHITE, ICE, BLUE, DIM)[j])
    c.center(y+7, '빗물이 튀는 곳 바로 아래를 쏴라', WHITE)
    r = getattr(g, 'record', None)
    label = f'이어하기 {r.index+1:02}/{len(MISSIONS)}' if r and r.index < len(MISSIONS) else '시작'
    c.center(c.h-4, '  N  야간 원정 '+label+'    /    SPACE  단기 사냥 시작  ', 0, GOLD)
    if r and r.index == len(MISSIONS):
        c.center(c.h-3, f'새벽 도달   /   훈장 {r.stars}   명중 {r.hits}/{r.shots}', MINT)
    c.center(c.h-1, 'V 데모     F 섬광 '+('약함' if g.reduced else '보통')+'     Q 종료', ICE)


def reticle(c, g):
    x, y = c.pos(g.x, g.y)
    tone = RED if g.cool else GOLD
    for d in (-1, 1):
        for j in (2, 3):
            c.dot(x+d*j, y, tone)
            c.dot(x, y+d*j, tone)
        c.dot(x+d*3, y+1, tone)
        c.dot(x+d*3, y-1, tone)
    c.dot(x, y, tone)
    if g.effect:
        u, v, hit, tick = g.effect
        age = g.clock-tick
        if age < 16:
            a, b = c.pos(u, v)
            for i in range(24 if hit else 8):
                angle = i*math.pi/12 if hit else i*math.pi/4
                r = 2+age*(.54+(i*7%9)*.14) if hit else 2+age*.38
                c.dot(a+round(math.cos(angle)*r), b+round(math.sin(angle)*r),
                      fade((RED if i%2 else GOLD) if hit else BLUE, 1-age/17))
            if hit:
                for d in (-1, 1):
                    for j in range(-3, 4):
                        c.dot(a+j, b+j*d, WHITE if age < 4 else RED)


def hud(c, g):
    w, h = c.w, c.h
    name = NAMES[g.stage]
    c.text(1, 0, f'{g.stage+1:02} / 05   '+name, WHITE)
    c.text(21, 0, ('+'*g.hp).ljust(2), MINT)
    ammo = f'장전 {g.reload/FPS:.1f}s' if g.reload else '탄약 '+'I '*g.ammo+'. '*(MAG-g.ammo)
    c.center(0, ammo, GOLD)
    right = '기회 '+'+ '*g.lives+'  접근 '+f'{(g.limit-g.elapsed)/FPS:4.1f}s '
    c.text(w-width(right), 0, right, RED if g.limit-g.elapsed < 90 else ICE)
    left = round((1-g.elapsed/g.limit)*(w-2))
    for x in range(1, w-1):
        c.p[2][x] = (RED if left < w*.25 else BLUE) if x <= left else 0x142537
    tips = ('비가 튀는 곳 바로 아래를 쏴라', '낮게 기는 등판을 노려라',
            '양쪽 날개 사이를 노려라', '두 마리  /  겹치면 한 발씩', '빗물을 따라 손바닥을 쏴라')
    tip, color = tips[g.stage], ICE
    if g.mode == 'silence':
        tip, color = '...  비가 멎었다', BLUE
    elif g.feedback:
        tip, color = g.message, MINT if g.message.startswith(('명중', '사냥')) else RED
    if g.mode == 'clear':
        if g.stage < 4:
            tip += '   /   '+NAMES[g.stage+1]+' 접근'
    if g.mode not in ('won', 'lost'):
        c.center(h-2, tip, color)
    controls = '방향키 조준   SPACE 발사   R 장전   P 정지   F 섬광 '+('약함' if g.reduced else '보통')+'   Q 종료'
    if g.demo:
        controls = 'AUTO    /    SPACE 직접 플레이     P 정지     Q 종료'
    if g.mode not in ('won', 'lost'):
        c.center(h-1, controls, BLUE)


def panel(c, g):
    mid = c.h//2
    for y in range(mid-4, mid+5):
        c.center(y, ' '*56)
    if g.paused:
        c.center(mid-2, '일시 정지', GOLD)
        c.center(mid, '방향키 조준  /  SPACE 발사  /  마우스 클릭', ICE)
        c.center(mid+2, 'P 계속    R 처음부터    Q 종료')
    else:
        won = g.mode == 'won'
        c.center(mid-2, 'DAWN   /   사냥 완료' if won else 'BLACKOUT   /   사냥 실패', MINT if won else RED)
        score = round(100*g.hits/max(1, g.shots))
        c.center(mid, f'처치 {g.kills}/6    명중 {g.hits}/{g.shots}    명중률 {score}%', ICE)
        c.center(mid+2, 'SPACE 재도전     V 데모     Q 종료', GOLD)


def draw(g, w, h):
    c = Frame(w, h)
    if getattr(g, 'night', False):
        night_scene(c, g)
        return c
    if g.mode == 'flash':
        titan(c, g.reduced)
    elif g.mode == 'silence':
        for i in range(13):
            c.dot(*c.pos(i*37 % W, (i*7+36-g.timer)*1.6), DIM)
    else:
        rain(c, g)
    if g.mode == 'title':
        title(c, g)
    else:
        if g.mode in ('play', 'shift', 'clear'):
            reticle(c, g)
        if g.mode == 'hurt':
            for i in range(3):
                for y in range(min(c.ph, (37-g.timer)*4)):
                    x = (y*2)//3+i*4
                    for u in (x, w-1-x):
                        c.dot(u, y+4, fade(RED, g.timer/36))
        hud(c, g)
        if g.paused or g.mode in ('won', 'lost'):
            panel(c, g)
    return c


def night_scene(c, g):
    mid, r = c.h//2, g.record
    save = '저장 실패! 이번 실행에서만 유지' if g.save_error else '체크포인트 저장됨'
    if g.mode == 'dawn':
        for x in range(c.w):
            for y in range(4, 2*mid):
                d = (x-c.w//2)**2+(y-2*mid)**2
                c.dot(x, y, GOLD if d < 90 else fade(BLUE, .45*y/(2*mid)))
            if x % 4 != 0:
                c.dot(x, 2*mid+1+x%2, ICE)
        c.center(mid+2, 'D A W N    /    검은 비가 그쳤다', GOLD)
        c.center(mid+4, '등대 너머, 피난선에서 첫 무전이 돌아왔다. “전원 생존.”')
        c.center(mid+6, f'40구간 돌파   명중 {r.hits}/{r.shots}   훈장 {r.stars}   {r.ticks//1800}:{r.ticks//30%60:02}', MINT)
        c.center(c.h-2, save+'    T 처음 화면    Q 종료', ICE)
        return
    m = g.mission
    head = f'{r.index+1:02}/40  {g.area} / {m.name}'
    if g.mode == 'camp':
        if m.rule == 'siege':
            titan(c, True)
        for j in range(mid-8, mid+8):
            if m.rule == 'siege' and j%2 != mid%2:
                continue
            c.text(0, j, ' '*c.w)
        medal = '  +훈장' if r.last_accuracy >= 80 else ''
        c.center(mid-8, f'구간 {r.index} 확보   /   명중률 {r.last_accuracy}%{medal}   /   훈장 {r.stars}개', GOLD)
        c.center(mid-6, head+'   '+RULES[m.rule], MINT)
        c.center(mid-4, g.story, ICE)
        c.center(mid-2, objective(g, True))
        c.center(mid, '이번 구간의 장비를 선택하세요    /    숫자 또는 클릭', BLUE)
        for i, detail in enumerate(('탄창 4 > 6발', '약점 반경 5 > 8', '내구 4 > 6')):
            x = (2*i+1)*c.w//6
            for dy, line in [(2, f' {i+1}  {KITS[i+1]} '), (4, detail)]:
                c.text(x-width(line)//2, mid+dy, line, 0 if dy == 2 else WHITE, GOLD if dy == 2 else 0)
        c.center(mid+7, '명중률 80% 이상이면 훈장 획득', ICE)
        c.center(c.h-2, save+'    T 처음 화면    Q 종료', RED if g.save_error else BLUE)
        return
    rain(c, g)
    owners = {b.id: b for b in g.targets}
    for i, u, v, _, life in g.storm.beads:
        b = owners.get(i)
        if not b:
            continue
        tone = WHITE
        if b.kind == 'x':
            tone = 0xC584FF
        elif i == g.focus and (g.ordered or g.urgent):
            tone = MINT if g.ordered else RED
        x, y = c.pos(b.x+u*b.s, b.y+v*b.s)
        c.dot(x, y, tone if life > 5 else fade(tone, .65))
        if b.kind in 'bo' and abs(u) < 9:
            # Water entering the split shell drains to its weak point.
            for j in range(0, 13, 3):
                c.dot(*c.pos(b.x, b.y-j), tone)
            c.dot(*c.pos(b.x+1, b.y), WHITE)
            if b.kind == 'o':
                for j in range(-5, 6, 2):
                    c.dot(*c.pos(b.x+j, b.y), GOLD)
    if g.urgent:
        if m.rule == 'escort':
            x, y = g.ship
            for u in range(x-9, x+10):
                for v in range(y-9, y+5):
                    if g.friend(u, v):
                        c.dot(*c.pos(u, v), GOLD if v <= y or v == y+4 else 0xAC6623)
        else:
            if g.flare:
                for u in range(-4, 5):
                    for v in range(46, 54):
                        c.dot(*c.pos(60+u, v), GOLD if abs(u) == 4 or v in (46, 53) else DIM)
            for j in range(11):
                for u in range(-1-j//5, 2+j//5):
                    c.dot(*c.pos(60+u, 49+j), GOLD if j < 2 and g.flare else DIM)
    for post in g.posts:
        for x in range(post-5, post+6):
            for y in range(9, H):
                c.dot(*c.pos(x, y), BLUE if y == 9 or abs(x-post) == 5 else 0x142537)
    reticle(c, g)
    ammo = f'장전 {g.reload/FPS:.1f}s' if g.reload else f'탄 {g.ammo}/{g.capacity}'
    wind = {-1: '<<', 0: '||', 1: '>>'}[g.wind]
    c.text(1, 0, head)
    c.text(c.w-47, 0, f'{wind}  {ammo}  속장 {g.quick}', GOLD)
    c.text(c.w-22, 0, f'내구 {g.lives}   접근 {(g.deadline-g.elapsed)/FPS:4.1f}s', ICE)
    c.center(1, f'{RULES[m.rule]}  {g.hits}/{g.total}   '+objective(g), MINT)
    hint = 'E/우클릭 기둥 옆 이동' if m.cover else 'R/중클릭 장전'
    if g.flare:
        hint = '금빛 등대 사격 시 접근 초기화'+(' / E 사선 전환' if m.cover else '')
    if m.rule == 'cross':
        hint = ('왼쪽 열림' if g.side == 1 else '오른쪽 열림')+'   E/우클릭 전환'
    if g.save_error:
        hint = '저장 실패! P로 확인'
    c.center(c.h-2, g.message if g.feedback else hint+'   /   '+KITS[r.kit],
             RED if g.feedback and g.message != '명중' else ICE)
    c.center(c.h-1, '방향키 조준  SPACE 발사  R 장전  P 정지  F 섬광 '+('약함' if g.reduced else '보통')+'  Q 종료', BLUE)
    if g.paused or g.mode == 'fallen':
        for j in range(mid-4, mid+5):
            c.center(j, ' '*68)
        c.center(mid-3, '일시 정지' if g.paused else '방어선 붕괴  /  '+g.message, GOLD)
        c.center(mid-1, '보라 잔상 금지   /   흰 세로줄 끝은 약점   /   R 속장 2회', ICE)
        c.center(mid+1, ('P 계속   R 구간 재시작' if g.paused else 'SPACE 구간 재시도')+'   T 처음 화면   Q 종료')
        c.center(mid+3, save, RED if g.save_error else MINT)


def objective(g, briefing=False):
    pattern = g.mission.formations if briefing else ''.join(g.pattern[i] for i in sorted(g.remaining))
    tips = []
    if not briefing and g.pattern == FINALE:
        return '양손을 끊고 흰 줄 끝의 심장을 쏴라' if len(pattern)>1 else '심장 노출! 흰 줄 끝 사격'
    if g.ordered:
        tips.append('청록부터')
    if g.mission.rule == 'cross':
        tips.append('E 수문 전환')
    if g.urgent:
        tips.append('붉은 물부터' if g.mission.rule == 'guard' else '붉은 물 우선')
        if g.mission.rule == 'escort':
            tips.append('금빛 배 보호')
    if 'x' in pattern:
        tips.append('보라 금지')
    if 'o' in pattern:
        tips.append('금빛 눈은 마지막')
    if 'b' in pattern or 'o' in pattern:
        tips.append('흰 줄 끝 사격')
    if not tips:
        if 'h' in pattern:
            tips.append('다섯 손가락 아래 손바닥')
        elif 'f' in pattern:
            tips.append('날개 사이와 물보라 아래를 쏴라')
        elif 'c' in pattern:
            tips.append('낮고 긴 물결 아래 등판을 노려라')
        else:
            tips.append('흰 물방울 바로 아래를 쏴라')
    return ' / '.join(tips)
