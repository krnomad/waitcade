"""The game and GIF exporter share this terminal cell buffer."""
from functools import lru_cache
from itertools import chain
from math import atan2, cos, hypot, sin, pi
import unicodedata

from campaign import Campaign, DISTRICTS, REWARDS, ROUTES
from engine import FIRST, DIR, MAX_HP, QUOTA, PURGE, add, inside

BLACK = 0
MINT = 0x48FFD2
WHITE = 0xEAFFF9
ICE = 0x67D5FF
CORAL = 0xFF5976
GOLD = 0xFFCE66
LILAC = 0xC69BFF
PINK = 0xFF79CE
SOFT = 0xA7C2CA
DIM = 0x70959F
RULER = 0x245460
DEEP = 0x10363B
INK = 0x072522
HEAVY = str.maketrans('╮╭╯╰│─', '┓┏┛┗┃━')
ARROWS = dict(zip(DIR, '→↓←↑'))
NAMES = {'bs':'BS 후퇴', 'enter':'Enter 행 삭제', 'tab':'Tab 점프', 'space':'Space 보호'}
TOKEN = {'@': CORAL, '###': GOLD, 'NULL': LILAC, 'ERROR': 0xFF624D}


@lru_cache(None)
def span(ch):
    return 2 if unicodedata.east_asian_width(ch) in 'FW' else 1


def length(text):
    return sum(map(span, text))


def tint(c, f):
    f = min(1, max(0, f))
    return (int((c >> 16)*f) << 16) + (int((c >> 8 & 255)*f) << 8) + int((c & 255)*f)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rows = [[(' ', BLACK, BLACK)]*w for _ in range(h)]

    def put(self, x, y, text, fg=WHITE, bg=BLACK):
        if not 0 <= y < self.h:
            return
        row = self.rows[y]
        for ch in text:
            width = span(ch)
            if 0 <= x <= self.w-width:
                if row[x] is None:
                    row[x-1] = (' ', 0, bg)
                if x+width < self.w and row[x+width] is None:
                    row[x+width] = (' ', 0, bg)
                row[x] = ch, fg, bg
                if width == 2:
                    row[x+1] = None
            x += width

    def center(self, y, text, fg=WHITE, bg=BLACK):
        self.put((self.w-length(text))//2, y, text, fg, bg)

    def right(self, y, text, fg=WHITE, pad=2):
        self.put(self.w-pad-length(text), y, text, fg)

    def box(self, x, y, w, h, color, bg=BLACK):
        self.put(x, y, '╭'+'─'*(w-2)+'╮', color, bg)
        for j in range(y+1, y+h-1):
            self.put(x, j, '│'+' '*(w-2)+'│', color, bg)
        self.put(x, y+h-1, '╰'+'─'*(w-2)+'╯', color, bg)

    def dim(self, f):
        for row in self.rows:
            for i, cell in enumerate(row):
                if cell:
                    ch, fg, bg = cell
                    row[i] = ch, tint(fg, f), tint(bg, f)


def size(cols, rows):
    return min(70, (cols-4)//2), min(36, rows-6)


def view(n, limit, focus):
    return min(max(0, focus-limit//2), n-limit) if n > limit else (n-limit)//2


class Field:
    def __init__(self, g, c):
        self.g, self.c = g, c
        self.w, self.h = size(c.w, c.h)
        self.x0 = view(g.w, self.w, g.pos[0])
        self.y0 = view(g.h, self.h, g.pos[1])

    def xy(self, p):
        return 2+2*(p[0]-self.x0), 2+p[1]-self.y0

    def mark(self, p, text, fg, bg=0, shift=0):
        x, y = self.xy(p)
        x += shift
        if 2 <= y < self.h+2 and 2 <= x and x+len(text) <= 2*self.w+2:
            self.c.put(x, y, text, fg, bg)

    def grid(self):
        g, c = self.g, self.c
        x, y = self.xy((max(0,self.x0), max(0,self.y0)))
        w, h = 2*min(g.w,self.w)+2, min(g.h,self.h)+2
        edge = CORAL if g.hurt else RULER
        c.box(x-1, y-1, w, h, edge)
        for i in range(4, w-1, 8):
            c.put(x-1+i, y-1, '┬', edge)
            c.put(x-1+i, y+h-2, '┴', edge)
        for j in range(3, h-1, 4):
            c.put(x-1, y-1+j, '├', edge)
            c.put(x+w-2, y-1+j, '┤', edge)
            for i in range(4,w-1,8):
                c.put(x-1+i, y-1+j, '·', 0x143136)
        if g.wave > 1:
            if self.x0 > 0:
                c.put(x-1,y+h//2,'◀',WHITE)
            if self.x0+self.w < g.w:
                c.put(x+w-2,y+h//2,'▶',WHITE)
            if self.y0 > 0:
                c.put(x+w//2,y-1,'▲',WHITE)
            if self.y0+self.h < g.h:
                c.put(x+w//2,y+h-2,'▼',WHITE)

    def path(self, line, flash=0, ghost=False):
        corners = {'DL':'╮','DR':'╭','LU':'╯','RU':'╰','DU':'│','LR':'─'}
        for i, p in enumerate(line):
            if not flash and not ghost and i == len(line)-1:
                continue
            neighbors = line[i-1:i] if i else ([line[-1]] if flash else [])
            neighbors += line[i+1:i+2] or ([line[0]] if flash else [])
            arms = ''.join(sorted('L' if a < p[0] else 'R' if a > p[0] else
                                  'U' if b < p[1] else 'D' for a,b in neighbors))
            ch = corners.get(arms, '◆')
            if not ghost:
                ch = ch.translate(HEAVY)
            glow = max(.78, 1-.025*(len(line)-i))
            fg = tint(MINT, glow)
            bg = tint(INK, glow)
            if flash:
                fg, bg = tint(WHITE, flash), tint(MINT, flash*.52)
            if ghost:
                fg, bg = RULER, 0
            self.mark(p, ch, fg, bg)
            if 'R' in arms:
                self.mark(p, '─' if ghost else '━', fg, bg, 1)
            if 'L' in arms:
                self.mark(p, '─' if ghost else '━', fg, bg, -1)

    def enemies(self):
        g = self.g
        for e in g.enemies:
            if e.target:
                self.mark(e.target, '[··]', LILAC, 0x371B49 if e.wait%8 < 4 else 0)
            if e.word == 'ERROR' and e.state and e.wait > 2:
                for x in range(e.x+e.dx, g.w if e.dx>0 else -1, e.dx):
                    self.mark((x,e.y), '>' if e.dx>0 else '<',
                              0x963645 if e.wait%8 < 4 else 0x511832)
        tail = set(g.path)
        for e in g.enemies:
            fg = TOKEN.get(e.word, PINK)
            bg = tint(fg, .13)
            if any(g.safe(p) for p in e.cells()):
                fg, bg = ICE, 0x103452
            if e.flash:
                fg = WHITE
            if tail.intersection(e.cells()):
                bg = 0x115B57
            self.mark((e.x,e.y), e.word, fg, bg)

    def effects(self):
        g = self.g
        for fx in g.effects:
            age = g.tick-fx.birth
            t = age/fx.life
            data = fx.data
            if fx.kind == 'loop':
                line, area, count = data
                self.path(line, 1-t)
                x0 = min(p[0] for p in line)
                x1 = max(p[0] for p in line)
                for p in area:
                    d = (p[0]-x0)/(x1-x0)
                    front = 1-1.5*t
                    glow = max(0,1-abs(d-front)*4)
                    base = MINT if count else LILAC
                    if d <= front+.23:
                        self.mark(p, '▏ ' if glow>.5 else '· ', tint(base,.6),
                                  tint(base, .14+glow*.28))
            elif fx.kind == 'row':
                for i in range(g.w):
                    self.mark((i,data[1]), '══' if age < 4 else '──',
                              tint(WHITE,1-t),tint(ICE,.5*(1-t)**3))
            elif fx.kind == 'delete':
                x,y,word = data
                cut = int(len(word)*min(1,t*1.8))
                self.mark((x,y), word[:len(word)-cut]+'▌', tint(WHITE,1-t))
                for i in range(6):
                    self.mark((x+round(cos(i*1.1)*3*t),y+round(sin(i*1.1)*3*t)),
                              '*+·'[int(t*3)],tint(MINT,1-t))
            elif fx.kind == 'points':
                p, score, n = data
                msg = f'+{score:,}' + (f' x{n}' if n>1 else '')
                self.mark(add(p,(0,1 if p[1]<4 else -1),1+int(t*2)),
                          msg, tint(GOLD, min(1, (1-t)*2)), 0, -len(msg)//2)
            elif fx.kind in ('hit','jump'):
                for p in ([data] if fx.kind == 'hit' else data):
                    for i in range(12):
                        self.mark((p[0]+round(cos(i*pi/6)*4*t),
                                   p[1]+round(sin(i*pi/6)*4*t)),
                                  '+', tint(CORAL if fx.kind=='hit' else LILAC,1-t))
            elif fx.kind == 'rub':
                self.mark(data, '░', tint(ICE, 1-t))
            elif fx.kind == 'wall':
                self.mark(data,'!',GOLD,0,1)

    def cursor(self):
        g = self.g
        x,y = self.xy(g.pos)
        hot = g.contact or g.hurt
        color = CORAL if hot else ICE if g.grace else MINT
        self.c.put(x-1,y,'▐',color)
        self.c.put(x+1,y,'▌',color)
        self.c.put(x,y,'█', WHITE if g.tick%26 < 21 else color, color)
        if hot:
            self.mark(add(g.pos, (0, -1 if g.pos[1] else 1)), '!', WHITE, CORAL)

    def draw(self, opportunity=None):
        g = self.g
        self.grid()
        if g.ward:
            p, end = g.ward
            for i in range(-4,5):
                for j in range(-4,5):
                    if i*i+j*j <= 16:
                        rim = i*i+j*j >= 13
                        self.mark(add(p,(i,j)), '· ' if rim else '  ',
                                  ICE, 0x184379 if rim and end-g.tick>15 else 0x07192A)
        if g.wave == 1 and g.mode == 'play':
            points = [g.path[0]]
            for k in FIRST:
                points.append(add(points[-1], DIR[k]))
            self.path(points, ghost=True)
        if opportunity:
            for p in opportunity[2]:
                self.mark(p, '  ', MINT, 0x072C24)
        self.effects()
        if isinstance(g,Campaign):
            links(self)
        self.enemies()
        self.path(g.path)
        # Preserve colored enemy glyphs where a word straddles the trail.
        for e in g.enemies:
            if any(q in g.path for q in e.cells()):
                self.mark((e.x,e.y), e.word, TOKEN.get(e.word,PINK), 0x105557)
        if isinstance(g,Campaign):
            # A target on the trail still needs to be readable.
            for label,tracks in g.links.items():
                for points,i,_ in tracks:
                    p = points[i]
                    if p in g.path and not any(p in e.cells() for e in g.enemies):
                        self.mark(p,label,WHITE,DEEP)
        self.cursor()


def opener(g, c):
    f = Field(g,c)
    x,y = f.xy(g.pos)
    c.put(x-14, y, 'guest', MINT)
    c.put(x-9, y, '@void', ICE)
    c.put(x-4, y, ':~$ ', SOFT)
    c.put(x,y,'█' if g.age%30<20 else '_', WHITE)
    c.center(y-5,'▐ B A C K S P A C E   /   끊어진 터미널 ▌',MINT)
    c.center(y-3,' C   장편 복구 · 시작 / 이어하기   20분 내외 ',BLACK,ICE)
    c.center(y-2,g.notice if g.tick<g.until else '방향키   7웨이브 생존',GOLD)
    if g.age >= 15:
        c.put(x+2,y+1,'@',CORAL)
        c.center(y+5,'방향키로 @를 감싸고 출발점에 닿으세요',SOFT)
        c.center(y+7,'→ →   ↓ ↓   ← ←   ↑ ↑', MINT)
        c.center(c.h-2,'BACKSPACE    /    7개 웨이브 생존     P 정지    Q 종료', DIM)


def hud(g, c, demo, opportunity):
    c.put(1, 0, '▐ BACKSPACE', MINT)
    if demo:
        c.put(15, 0, 'DEMO', GOLD)
    c.center(0, f'WAVE  {g.wave:02} / 07', WHITE)
    c.right(0, f'{g.score:>9,}', WHITE)
    c.right(0, 'SCORE ', DIM, 11)
    if g.wave == 1:
        c.center(1, ' 첫 포획 ', ICE)
    else:
        c.put(3,1,' MEMORY ',SOFT)
        c.put(11,1,'▰ '*g.hp, MINT if g.hp>2 else CORAL)
        c.put(11+g.hp*2,1,'▱ '*(MAX_HP-g.hp), RULER)
        goal = QUOTA[g.wave]
        label = '충전' if g.wave in PURGE else '삭제'
        c.center(1, f' 고리 {"1" if g.caught else "0"}/1   {label} {min(goal,g.kills):02}/{goal:02} ',
                 MINT if g.caught else GOLD)
        c.right(1, f' COMBO x{g.combo} ', GOLD if g.combo else DIM, 3)
    if g.wave == 1 and g.mode == 'play':
        route = [g.path[0]]
        for k in FIRST:
            route.append(add(route[-1],DIR[k]))
        c.center(c.h-3,'선 안에 @를 넣고 출발점으로 돌아오세요', WHITE)
        for i,key in enumerate(FIRST):
            done = route[:len(g.path)] == g.path and i<len(g.path)-1
            c.put(c.w//2-10+2*i+i//2*2,c.h-2,ARROWS[key], RULER if done else MINT)
        c.put(2,c.h-2,'BS 처음 위치',SOFT)
        c.right(c.h-2, 'P 정지  Q 종료',DIM)
        return
    if g.mode == 'next':
        msg = '첫 포획 성공' if g.wave == 1 else f'WAVE {g.wave:02}  CLEAR'
        c.center(c.h-3, f' {msg}   /   WAVE {g.wave+1:02}_ ',BLACK,MINT)
        c.center(c.h-2, g.notice, GOLD)
        return
    text = g.notice if g.tick<g.until else (
        '고리를 한 번 이상 완성해 적을 포획하세요' if not g.caught
        else '적 삭제로 Ctrl+L 충전' if g.wave in PURGE
        else '목표 수만큼 삭제하세요 · 큰 고리는 보너스')
    hint = WHITE
    if opportunity[0]:
        text = f' {ARROWS[opportunity[1]]}  고리 닫기    {opportunity[0]}개 포획 가능 '
        hint = MINT
    elif len(g.path)>26:
        text = '긴 궤적 · @와 숫자의 추격 속도 증가'
        hint = GOLD
    c.put(1, c.h-3, text, hint)
    c.right(c.h-3,'P 정지  Q 종료',DIM)
    x = 2
    for key in g.unlocked:
        label = NAMES[key]
        wait = g.cd[key]
        text = f' {label} ' + (f'{(wait+29)//30}s ' if wait else '')
        c.put(x,c.h-2,text,DIM if wait else MINT,0x0B1417 if wait else INK)
        x += length(label)+6
    if g.wave in PURGE:
        charge = 100*g.kills//QUOTA[g.wave]
        label = '고리 필요' if charge>=100 and not g.caught else f'Ctrl+L {min(100,charge):2}%'
        c.right(c.h-2, label, GOLD)


@lru_cache(8)
def flood(w, h, wave):
    """A deterministic field of fictional, non-executable buffer fragments."""
    import random
    rng = random.Random(1024*wave)
    words = ['ERROR', '0x00', '@', '###', 'NULL', '1011', 'VOID', '///', '[]',
             '00110100', 'lost', '::', 'overflow', 'NaN', '110', '###', '01101']
    out = []
    for y in range(h):
        x = rng.randrange(4)
        while x < w:
            s = rng.choice(words)
            color = rng.choice([ICE, MINT, RULER, CORAL, LILAC, PINK, GOLD])
            delay = rng.random()
            for i, ch in enumerate(s[:w-x]):
                out.append((x+i,y,ch,tint(color,rng.uniform(.46,.96)),delay))
            x += len(s)+rng.randrange(1,6)
    return out


def tokens(g,c):
    f = Field(g,c)
    for e in g.enemies or g.absorbed:
        x,y = f.xy((e.x,e.y))
        for i,ch in enumerate(e.word):
            yield x+i,y,ch,TOKEN.get(e.word,PINK),.36


def wipe(g, c):
    x0,y0 = Field(g,c).xy(g.pos)
    ready = g.mode == 'full'
    age = 0 if ready else g.age
    if age < 51:
        if ready:
            Field(g,c).draw()
        for x,y,ch,fg,delay in chain(flood(c.w,c.h,g.wave),tokens(g,c)):
            if ready:
                if g.age >= 4+delay*28 and abs(x-x0)+abs(y-y0)*2>4:
                    c.put(x,y,ch,fg)
            else:
                t = min(1, max(0,(age-8*delay)/43))
                if t >= 1:
                    continue
                dx,dy = x-x0,(y-y0)*2
                radius = hypot(dx,dy)
                phi = atan2(dy,dx)
                # Converge toward three curved streams while spiralling inward.
                arm = round(phi*3/(2*pi))*(2*pi/3)
                f = min(1, t*3)
                a = phi+(arm-phi)*f*.94 + 7*t - radius*.092*f
                r = radius*(1-t**2)**1.6
                u = round(x0+r*cos(a))
                v = round(y0+r*sin(a)/2)
                if t>.38 and delay<.55:
                    fg = MINT if delay > .18 else WHITE
                c.put(u,v,ch,fg)
        if ready:
            y = c.h//2-2
            if abs(y+2-y0)<3:
                y += 5 if y0<=c.h//2 else -5
            c.box(c.w//2-18,y,36,5,MINT)
            c.center(y+1,'B U F F E R   /   1 0 0 %',WHITE)
            c.center(y+3,'  Ctrl+L   화면 전체 정화  ',BLACK,MINT)
        c.put(x0,y0,'█',WHITE)
    elif age < 78:
        if age%14 < 9:
            c.put(x0,y0,'█', WHITE)
    else:
        y = c.h//2-1
        msg = 'SYSTEM RESTORED.'
        n = min(len(msg), (age-78)//2)
        c.put(c.w//2-8, y, msg[:n]+('█' if n<len(msg) else ''),MINT)
        if age>=112:
            wave = 'WAVE 07_' if g.wave == 6 else (
                'SESSION OK_' if g.wave == 7 else f'WAVE {g.wave+1:02}_')
            c.put(c.w//2-len(wave)//2, y+2, wave[:1+(age-112)//2],WHITE)


def overlay(g,c,demo):
    pause = g.paused
    won = g.mode == 'won'
    c.dim(.24)
    y = c.h//2-5
    color = MINT if pause or won else CORAL
    c.box(c.w//2-24,y,48,11,color,0)
    if pause:
        c.center(y+2,'▌▌   PAUSED',MINT)
        c.center(y+4,'검은 칸을 달려 적을 고리 안에 가두세요',WHITE)
        c.center(y+5,'웨이브마다 포획 1회 + 삭제 목표 달성',SOFT)
        c.center(y+6,'03 · 06 · 07은 충전 후 Ctrl+L',GOLD)
        c.center(y+8,'P 계속    R 재시작    Q 종료',MINT)
    else:
        c.center(y+2,'SYSTEM RESTORED.' if won else 'MEMORY EXHAUSTED.',color)
        c.center(y+3,'생존 성공' if won else '메모리 소진', WHITE)
        c.center(y+5,f'WAVE {g.wave:02}/07    SCORE {g.score:,}    x{g.best}',WHITE)
        c.center(y+6,f'고리 {g.captures}회   최대 {g.largest}칸   삭제 {g.total}개',SOFT)
        c.center(y+8,' R 직접 플레이   Q 종료 ' if demo else ' R 다시 도전   Q 종료 ', BLACK,color)


def render(g, cols, rows, demo=False):
    c = Canvas(cols,rows)
    if cols<80 or rows<24:
        c.put(0,0,'80x24   Q quit'[:cols], MINT)
        if cols>=34 and rows>=4:
            c.center(rows//2,'창을 키우면 이어집니다',WHITE)
        return c
    if g.mode == 'prompt':
        opener(g,c)
    elif g.mode in ('full','vortex'):
        wipe(g,c)
    elif isinstance(g,Campaign):
        network(g,c)
        return c
    elif g.mode != 'won':
        opportunity = g.opportunity() if g.mode=='play' else (0, '', set())
        Field(g,c).draw(opportunity)
        hud(g,c,demo,opportunity)
    if isinstance(g,Campaign) and g.paused:
        panel(g,c)
    elif g.paused or g.mode in ('won','lost'):
        overlay(g,c,demo)
    return c


def links(f):
    g = f.g
    if not g.stage and 'A' in g.links:
        route = [(5,3)]
        for k in FIRST:
            route.append(add(route[-1],DIR[k]))
        f.path(route,ghost=True)
    for p in g.beam:
        f.mark(p,'!!',CORAL,0x541227 if g.warning%10<5 else BLACK)
    for p in g.walls:
        f.mark(p,'▓▓',ICE,DEEP)
    for p in g.keep:
        f.mark(p,'+ ',GOLD,0x503515)
    for label,tracks in g.links.items():
        active = not g.order or label in g.required
        fg = (LILAC if label in g.pair else MINT) if active else DIM
        for points,i,_ in tracks:
            for p in points:
                if p not in g.path and p not in g.beam and not any(
                        p in e.cells() for e in g.enemies):
                    f.mark(p,'· ',fg,INK)
            p = points[i]
            f.mark(p,label+('!' if g.region>=4 else ' '),BLACK if active else fg,
                   (ICE if g.safe(p) else fg) if active else DEEP)
    f.mark(g.exit,'>>',DIM if g.links else BLACK,DEEP if g.links else GOLD)


def panel(g,c):
    c.dim(.22)
    y = c.h//2-7
    c.box(c.w//2-31,y,62,15,MINT)
    if g.mode=='won':
        lines = ['SYSTEM RESTORED.', '6개 지역  /  30개 구간 복구 완료',
                 '접속부 ━ 방화벽 ━ 보관소 ━ 압축기 ━ 격리실 ━ 코어',
                 f'SCORE {g.score:,}    성공 구간 {g.elapsed//1800}:{g.elapsed//30%60:02}',
                 'N 새 장편    R 첫 화면    Q 종료']
    elif g.mode=='reward':
        a,b = REWARDS[g.region-1]
        lines = [DISTRICTS[g.region-1][0]+' 복구 완료  /  능력 선택',
                 '1   '+a, '2   '+b,
                 '다음 지역   '+DISTRICTS[g.region][0],DISTRICTS[g.region][1]]
    elif g.mode=='lost':
        lines = ['MEMORY EXHAUSTED.',f'{g.stage+1:02}   {g.title}  /  연결 끊김',
                 '이전 구간과 선택한 능력은 유지됩니다',
                 'R 이 구간 재도전    Q 종료']
    else:
        lines = ['▌▌ PAUSED   /   같은 글자는 한 고리 안에 모두',
                 '점선은 이동 범위 · 보라색 두 그룹은 한 번에',
                 '▓ 벽 우회   + 원본은 선 위나 밖에   ! 경보 이탈',
                 'X 선 끊기   BS 후퇴   Tab 점프   Enter 적만 삭제',
                 '능력 '+(' · '.join(('보호 연장','무적 연장','점프','후퇴','회복','행 삭제',
                                       '경보 연장','보호 단축','감속','복구 무적')[2*i+int(k)-1]
                                      for i,k in enumerate(g.choices)) or '첫 지역 복구 시 선택'),
                 'P 계속    R 구간 재시작    Q 종료']
    for i,line in enumerate(lines):
        c.center(y+2+i*2,line,MINT if not i else GOLD if i==len(lines)-1 else WHITE)
    if not g.saved:
        c.center(y+13,'저장 실패 · 파일 경로 확인',CORAL)


def network(g,c):
    if g.mode!='won':
        f = Field(g,c)
        best = g.opportunity()
        f.draw(best)
        zone,hint,_ = DISTRICTS[g.region]
        c.put(2,0,f'{g.stage+1:02}/30  {zone} · {g.title}',ICE)
        c.right(0,f'HP {g.hp}/5   {g.score:,}점   P 도움  Q 종료',MINT if g.hp>2 else CORAL)
        goal = ('순서 '+g.order if g.order else '남은 연결 '+''.join(g.links))
        if g.pair:
            goal += '   동시 '+g.pair
        if g.limit:
            goal += '   내부 ≤16'
        if g.region>=4:
            goal += f'   ERROR ×{len(g.links)}'
        if not g.links:
            goal = '>> 출구로 이동   /   '+('Ctrl+L 정화' if g.stage==29 else
                    '능력 선택' if g.stage%5==4 else '다음 '+ROUTES[g.stage+1][1])
        c.center(1,' '+goal+' ',BLACK,GOLD if not g.links else MINT)
        if not g.links:
            hint = '밝은 >> 칸을 밟아 탈출하세요'
        elif not g.stage and 'A' in g.links:
            hint = 'A를 감싸세요   → → ↓ ↓ ← ← ↑ ↑'
        elif not g.stage:
            hint = 'F 두 개를 한 번에 감싸세요 · X로 새 선 시작'
        elif g.pair:
            hint = g.pair+' 두 그룹을 한 고리로 연결'+(' · +는 밖에' if g.keep else '')
        elif g.order:
            hint = g.required+'부터 순서대로 · '+hint
        if g.tick<g.until:
            hint = g.notice
        if best[0]:
            hint = f'{ARROWS[best[1]]} 닫기 · 연결 {len(g.eligible(best[2]))}개 / 내부 {len(best[2])}칸'
        for key,v in DIR.items():
            q = add(g.pos,v)
            if q in g.path[:-2]:
                area = inside(g.path[g.path.index(q):])
                if area & g.keep:
                    hint = f'{ARROWS[key]} 원본 손상 -1 · +를 빼고 닫으세요'
                    break
                if g.limit and len(area)>g.limit:
                    hint = f'{ARROWS[key]} 내부 {len(area)}칸 · {g.limit}칸 이하로 줄이세요'
                    break
        if g.warning:
            hint = f'ERROR  {g.warning/30:.1f}초   !! 선에서 이탈 또는 Space 보호'
        if not g.saved:
            hint = '저장 실패 · 파일 경로 확인'
        c.center(c.h-3,hint,CORAL if g.warning or not g.saved or '손상' in hint else GOLD)
        badges = [NAMES[k]+(f' {(g.cd[k]+29)//30}s' if g.cd[k] else '') for k in g.unlocked]
        c.center(c.h-2,'   '.join(badges+['X 선 끊기']),MINT)
        c.center(c.h-1,'체크포인트 · 구간 시작   /   R 재도전   /   '+(
            '복구 보상까지 '+str(5-g.stage%5)+'구간' if g.region<5 else '최종 정화'),DIM)
    if g.paused or g.mode in ('won','reward','lost'):
        panel(g,c)
