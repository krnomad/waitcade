"""Composition, cinematic timing, and the player's Korean cues."""
from math import sin, pi
from duel import PACK_X, Duel, SHEATHE, STAGES, LIFE, RUSH, clamp, ease
from grove import landscape, rain, water
from ink import Paper, mix, gray, BLACK, FOG, WHITE, PEARL, JADE, GOLD, RED, width
from road import ACTIONS, Journey, TOTAL, load, save, ARTS
from road_ui import board, cue, BLUE, PINK, ORANGE, VIOLET
from scenery import roadscape, weather
from steel import fighter, star, arc

MIN_W, MIN_H = 80, 24
MAX_W, MAX_H = 160, 48
LOGO = {
    'S': (15,16,16,14,1,1,30), 'H': (17,17,17,31,17,17,17),
    'A': (14,17,17,31,17,17,17), 'D': (30,17,17,17,17,17,30),
    'O': (14,17,17,17,17,17,14), 'W': (17,17,17,21,21,21,10),
    'B': (30,17,17,30,17,17,30), 'L': (16,16,16,16,16,16,31),
    'E': (31,16,16,30,16,16,31)
}


def title(c,t):
    w,h = c.w,c.h
    sx = 2 if w>=146 else 1
    sy = 2 if h>=82 else 1
    gap = 2 if w>=96 and sx==1 else 1
    span = (5+gap)*11+5-gap
    y = 3
    for outline in (True,False):
        x = (w-span*sx)//2
        for letter in 'SHADOW BLADE':
            if letter == ' ':
                x += 5*sx
                continue
            for j,bits in enumerate(LOGO[letter]):
                for i in range(5):
                    if not bits & (16>>i):
                        continue
                    a,b = x+i*sx+(6-j)//3,y+j*sy
                    if outline:
                        c.box(a-1,b-1,sx+2,sy+3,BLACK)
                    else:
                        tint = mix(PEARL,0xff5460,(j/6)**2)
                        if (a+b-int(t*38))%(w+50)<3:
                            tint = WHITE
                        c.box(a,b,sx,sy,tint)
            x += (5+gap)*sx
    c.center((y+sy*7)//2+1,'   비 내리는 밤의 검객   ',PEARL)
    c.box(0,h-6,w,6,BLACK)
    c.center(h//2-3,'  N  장편 검객 여정     C  이어하기  ',GOLD)
    c.center(h//2-1,'   SPACE  짧은 결투 시작     V  자동 데모     Q  종료   ',BLACK,JADE)


def signal(g):
    if isinstance(g,Journey):
        custom = cue(g)
        if custom:
            return custom
    s = g.state
    if s == 'film':
        return ('일 섬', RED) if g.age<SHEATHE else ('납도', PEARL)
    if s == 'clear':
        return '돌파  /  '+g.name, JADE
    if s == 'hurt':
        return '피격  -1    '+g.reason, RED
    if g.can_special:
        label = '다섯을 한 번에' if g.level==1 else '두 칸 베기' if g.hp>1 else '마무리'
        return 'F   일섬  /  '+label, RED
    if s == 'enter':
        return (('다섯 그림자  /  일섬 준비' if g.focus==3 else '패링으로 집중을 채우세요') if g.level==1 else
                '섬광마다 패링  /  마지막에 반격' if g.level==2 else
                '붉은 돌진은 X로 회피'), PEARL
    if s == 'miss':
        return '반격 기회를 놓쳤습니다  /  패링 후 J', FOG
    if s == 'evade':
        return '회피 성공', JADE
    if s == 'cut':
        return '반격 명중  /  한 칸 베기', JADE
    if s == 'open':
        if g.level == 1:
            return '패링 성공  /  집중 +1', JADE
        return '패링 성공    J   반격', JADE
    if s == 'link':
        return '패링 성공   /   다음 섬광 대기', JADE
    if g.form == RUSH:
        if s == 'wind':
            return '핏빛 돌진  /  X 신호 대기', RED
        if g.rush_safe:
            return '회피 중', JADE
        if g.cool > g.span-g.age:
            return 'A D   붉은 선 밖으로', RED
        return '지금 X   돌진 회피', RED
    if g.lock:
        return '너무 일러요  /  잠시 대기', RED
    if s == 'flash':
        count = len(g.form.windows)
        return '지금 SPACE   패링'+(f'   {g.beat+1}/{count}' if count>1 else ''), GOLD
    beats = len(g.form.windows)
    detail = f' {beats}연격' if beats>1 else ''
    return g.form.name+detail+'  /  금빛 섬광에 SPACE', PEARL


def hud(c,g,demo):
    w,h = c.w,c.h
    s = g.state
    if s=='film' and g.age<SHEATHE:
        c.box(0,0,w,6,0)
        c.box(0,h-6,w,6,0)
        c.center(h//2-2,'  일   섬  ',RED,0)
        return
    c.box(0,0,w,4,BLACK)
    c.box(0,h-6,w,6,BLACK)
    c.text(2,0,'검객',JADE)
    c.text(9,0,'집중',FOG)
    for i in range(3):
        c.box(14+4*i,0,3,2,RED if g.focus==3 else GOLD if i<g.focus else 0x283849)
    road = isinstance(g,Journey)
    if road:
        c.center(0,f'{g.chapter+1}장 {g.place} {g.round+1}/5  {g.phase+1}식',PEARL)
    else:
        c.center(0,('DEMO ' if demo else '')+f'0{g.level+1}  /  {g.place}',PEARL)
    name = f'{g.name} {g.hp}/{g.maxhp}' if road else g.name
    c.text(w-width(name)-2,0,name,RED)
    if g.chain and not road:
        c.text(w-width(g.name)-14,0,f'{g.chain:2} 연속',GOLD)
    span = (w-16)//2
    for n,hp,start,color in ((g.maxlife if road else LIFE,g.life,2,JADE),(g.maxhp if road else STAGES[g.level][2],g.hp,w-2-span,RED)):
        for i in range(n):
            a,b = i*span//n,(i+1)*span//n
            c.box(start+a,3,b-a-int(span>=n*2),1,color if i<hp else 0x2e293f)
    text,color = signal(g)
    c.center(h//2-3,'   '+text+'   ',BLACK,color)
    if road:
        art = ARTS[g.art][0] if g.art>=0 else '기본'
        c.center(h//2-1,f'{g.index+1}/40  {art}   A D 발걸음   SPACE 패링   J 반격   F 일섬   X 회피   P 정지',FOG)
    elif demo:
        c.center(h//2-1,'자동 데모     SPACE  직접 시작     P  정지     Q  종료',FOG)
    else:
        x = '대기' if g.cool else '돌진'
        c.center(h//2-1,'A D  이동    X  '+x+'    SPACE  패링    J  반격    F  일섬    P  정지    Q  종료',FOG)
    tag = ''
    if road and s=='chase':
        tag = ' X / F ' if g.can_special else ' X '
    elif road and s in ('turn','break','seal','fake'):
        tag = {'turn':' '+g.arrow.upper()+' ','break':' J ','seal':' F ','fake':' 멈춤 '}[s]
    elif g.can_special:
        tag = ' F  일섬 '
    elif s=='flash' and not g.lock:
        tag = ' SPACE '
    elif g.can_cut and g.level != 1:
        tag = ' J  반격 '
    elif s=='rush' and color==RED and '지금 X' in text:
        tag = ' X  회피 '
    if tag:
        mid = c.X((g.x+g.foe)/2) if g.level!=1 else w//2
        if road and s=='turn':
            mid = c.X(g.other)
        c.text(int(clamp(mid-width(tag)//2,1,w-width(tag)-1)),max(3,(c.floor-round(31*c.scale))//2),
               tag,BLACK,color)
    elif s=='enter' and g.level>=2:
        c.center(h//6,'   '+g.name+'   ',PEARL,0x8a1939)


def panel(c,g,paused,record):
    c.wash(lambda col:mix(col, BLACK,.59))
    y = c.h//4
    c.box(c.w//2-28,2*y-7,56,15,BLACK)
    if paused:
        a,b,d,color = '일 시 정 지','금빛 SPACE 패링   /   붉은 돌진 X 회피','P 계속    R 재시작    M 타이틀    Q 종료',GOLD
    else:
        won = g.result=='won'
        color = JADE if won else RED
        a = '승리   /   새벽을 가른 검' if won else '패배   /   '+g.reason
        b = f'패링 {g.parries}회    최고 {g.best}연속    반격 {g.cuts}회    일섬 {g.specials}회'
        d = 'SPACE 다시 도전    R 재시작    M 타이틀    Q 종료'
    if isinstance(g,Journey):
        b = f'{g.index+1}/40   {g.school}   {g.name}   /   {g.style}'
        d = ('P 계속    R 이 결투 재시작' if paused else 'SPACE 이 결투 재도전')+'    M 타이틀    Q 종료'
    c.center(y-2,'   '+a+'   ',BLACK,color)
    c.center(y,b,PEARL)
    if not paused and g.result=='won':
        mark = '무상처' if g.life==LIFE else f'남은 생명 {g.life}'
        best = f'    최고 {record:.1f}초' if record else ''
        c.center(y+1,f'{mark}    {g.finish:.1f}초'+best,GOLD)
    c.center(y+2 if paused else y+3,d,FOG)


def pack(c,g,fall):
    film = g.state=='film'
    t = g.weather
    entry = ease(g.age/.66) if g.state=='enter' else 1
    for i,x in reversed(list(enumerate(PACK_X))):
        a = x+(24+i*6)*(1-entry)
        jump = (i%2)*(5+sin(t*6)*2)*(1-fall)
        pose = 'lunge' if film else 'run'
        if not i and g.state in ('open','flash'):
            pose = 'flash' if g.state=='flash' else 'stun'
        fighter(c,a,-1,t,1,pose,scale=.79,up=jump,fall=fall)
    pose = ('sheathe' if g.age>=SHEATHE else 'low' if g.age>.68 else 'draw') if film else (
        'guard' if g.state=='open' else 'hurt' if g.state=='hurt' else 'idle')
    fighter(c,g.x,-1 if g.x>60 else 1,t,0,pose)
    if g.state=='flash' and g.focus<3:
        star(c,c.X(23),c.floor-round(13*c.scale),5,GOLD)


def duelists(c,g,fall):
    s,u,t = g.state,g.u,g.weather
    x,e,d = g.x,g.foe,g.side
    hero = 'run' if g.move else 'dash' if g.dash else 'guard' if g.lock else 'idle'
    foe = 'idle'
    road = isinstance(g,Journey)
    if road:
        if s=='chase':
            foe = 'run'
            e = g.retreat_from+(e-g.retreat_from)*ease(g.age/.22)
            for j in range(5):
                c.line(c.X(e-d*18),c.floor-6-j*2,c.X(e-d*6),c.floor-6-j*2,FOG)
        if g.pair and s!='clear':
            fighter(c,g.other,1 if g.other<x else -1,t,g.partner,
                    'run' if s=='turn' else 'idle',scale=.88,up=4,fall=fall if not g.hp else 0)
            if s=='turn':
                star(c,c.X(g.other),c.floor-round(20*c.scale),4,BLUE)
        if s=='wind':
            tint = JADE if g.placed else BLUE if g.required else PEARL
            for j in range(-4,5,1 if g.required else 2):
                c.box(c.X(g.mark+j),c.floor-1,1,2,tint)
        if s in ('break','seal','fake'):
            foe = {'break':'guard','seal':'twin','fake':'low'}[s]
        if s=='link':
            foe = ACTIONS[g.pattern[g.beat]][1]
    if s == 'enter':
        e += 44*(1-ease(u*1.8))
        foe = 'run' if u<.5 else 'idle'
    elif s == 'wind':
        foe = g.form.pose
    elif s == 'flash':
        foe = 'flash'
    elif s in ('link','open'):
        hero = 'guard' if not g.dash else 'dash'
        if not road or s=='open':
            foe = 'lunge' if g.age<.12 else 'stun'
    elif s == 'cut':
        d = 1 if g.victim>g.origin else -1
        hero,foe = 'slash','hurt'
    elif s == 'film':
        hero,foe = ('sheathe' if g.age>=SHEATHE else 'low' if g.age>.55 else 'draw'),'stun'
    elif s == 'clear':
        hero = 'sheathe'
    elif s == 'hurt':
        hero,foe = 'hurt','lunge'
    elif s=='rush':
        foe = 'lunge'
        e += (g.aim-e)*ease((u-.48)/.52)
    if (g.form==RUSH and s in ('wind','rush')) or (road and s=='rush'):
        a,b = c.X(g.aim-16),c.X(g.aim+16)
        c.box(a,c.floor-1,b-a,1,RED)
        for j in range(a,b,3):
            c.box(j,c.floor-2,1,1,RED)
        if s=='rush':
            for i in (8,12,13,15):
                c.line(c.X(g.foe),c.floor-round(i*c.scale),c.X(g.aim),c.floor-round(i*c.scale),0xb82645)
    if g.dash or s=='cut':
        for i in (4,7,9,13,15):
            a = g.origin if s=='cut' else x-g.dir*17
            c.line(c.X(a),c.floor-round(i*c.scale),c.X(x),c.floor-round(i*c.scale),0x42a8b0)
    if s!='clear':
        dead = ease((u-.47)*2) if s=='cut' and not g.hp else fall if not g.hp else 0
        handle = fighter(c,e,-d,t,g.kind if road else g.level or 1,foe,g.beat%2,fall=dead)
    fighter(c,x,d,t,0,hero,fall=ease(g.end*2) if g.result=='lost' else 0)
    if s in ('seal','break','fake'):
        color = {'seal':PINK,'break':ORANGE,'fake':VIOLET}[s]
        if s=='fake':
            arc(c,e,-d,u,color)
        elif s=='break':
            c.box(handle[0]-1,handle[1]-5,3,11,color)
        else:
            for j in (-1,1):
                c.line(handle[0]-5,handle[1]-5*j,handle[0]+5,handle[1]+5*j,color)
        c.glow(*handle,8,color,.7)
    if s=='flash':
        star(c,*handle,round((5+2*sin(u*pi))*c.scale),GOLD)
    elif s in ('open','link') and g.age<.15:
        star(c,c.X(x+10*d),c.floor-round(13*c.scale),round(9*c.scale),GOLD)
        arc(c,x,d,.4,JADE)
    elif s=='cut':
        arc(c,x,d,ease(u*2),JADE)
        if u<.64:
            c.line(c.X(g.origin-6*d),c.floor-round(5*c.scale),c.X(g.target+9*d),
                   c.floor-round(19*c.scale),WHITE)
    elif s=='hurt' and u<.26:
        arc(c,e,-d,.7,RED)


def cinema(c,g):
    t = g.age
    if t<SHEATHE:
        c.wash(gray)
        if .47<t<1.26:
            end = round(c.w*ease((t-.47)/.19))
            a = c.floor-round(8*c.scale)
            b = a-round(end*.065)
            start = 0
            if g.target<g.origin:
                start,end = c.w-1,c.w-1-end
            c.line(start,a,end,b,0xff002b)
            if t<.86:
                c.line(start,a-1,end,b-1,0xff103a)
                star(c,end,b,6,RED)
    elif t<SHEATHE+.16:
        c.wash(lambda color:mix(color,PEARL,.39*(1-(t-SHEATHE)/.16)))
        star(c,c.X(g.x+4*g.side),c.floor-round(10*c.scale),6,GOLD)


def draw(g,w,rows,mode,demo,record=None):
    c = Paper(w,rows)
    s = g.state
    home = mode=='title'
    t = g.weather
    if g.freeze and s in ('hurt','cut','open','link'):
        c.shake = 1 if s=='hurt' else -1
    fall = ease((g.age-SHEATHE)/1.01) if s=='film' else 0
    cam = sin(t*.55)*12 if home else 0 if g.level==1 else g.x-55
    if s=='clear' and g.sheathed:
        fall = 1
    if s=='film' and g.level>1:
        cam = g.origin-55+(g.target-g.origin)*ease((g.age-SHEATHE)/1.24)
    road = isinstance(g,Journey)
    if road:
        roadscape(c,g,cam,fall)
    else:
        landscape(c,t,cam,fall,home)
    if home:
        fighter(c,31,1,t,0,scale=1.32)
        fighter(c,89,-1,t,3,'draw',scale=1.12)
    elif g.level==1 and s!='clear':
        pack(c,g,fall)
    else:
        duelists(c,g,fall)
    water(c,t)
    if road:
        weather(c,g)
    else:
        rain(c,t)
    if home:
        title(c,t)
        return c
    for p in g.particles:
        col = dict(gold=GOLD,cut=JADE,blood=RED,water=FOG)[p.kind]
        a,b = c.X(p.x),c.floor-1-round(p.y*c.scale)
        c.line(a,b,a-round(.054*p.dx*c.scale),b+round(.054*p.dy*c.scale),col)
        c.dot(a,b,WHITE if p.kind!='blood' else RED)
    if s=='film':
        cinema(c,g)
    if s=='clear' and g.level<3:
        c.wash(lambda col:mix(col,BLACK,.78*ease((g.u-.51)/.49)))
    if s=='hurt' and g.age<.19:
        c.wash(lambda col:mix(col,0xb10626,.32))
    hud(c,g,demo)
    if mode=='pause' or g.result and g.end>=.51:
        panel(c,g,mode=='pause',record)
    return c


class Game:
    def __init__(self,demo=False):
        self.demo = demo
        self.record = None
        self.mode = 'play' if demo else 'title'
        self.g = Duel()
        self.quit = False
        self.slot = load()
        self.warning = '' if self.slot is not None else '저장 파일 확인 필요 · 저장 안 됨'

    def checkpoint(self):
        if self.slot is not None and self.next<self.slot[0]:
            self.warning = '기존 기록까지는 연습 · 이전 진행 유지'
        elif save(self.next,self.art):
            self.slot = self.next,self.art
            self.warning = ''
        else:
            self.warning = '저장 실패 · 이전 파일 유지'

    def camp(self,n,art):
        self.demo = False
        self.mode = 'camp'
        self.next = n
        self.art = max(0,art) if n>=5 else -1
        self.g = Journey(min(n,TOTAL-1),self.art)
        if self.slot!=(n,self.art):
            self.checkpoint()
        else:
            self.warning = ''

    def retry(self):
        self.g = Journey(self.next,self.art)
        self.mode = 'play'

    def start(self,demo=False):
        self.g = Duel()
        self.demo = demo
        self.mode = 'play'

    def key(self,k):
        if k=='q':
            self.quit = True
        elif k=='m':
            self.start()
            self.mode = 'title'
        elif self.mode=='camp':
            if self.next<TOTAL:
                if k=='space':
                    self.retry()
                elif k in ('a','d') and self.next>=5:
                    self.art = (self.art+(1 if k=='d' else -1))%(self.next//5)
                    self.checkpoint()
        elif isinstance(self.g,Journey) and (k=='r' or k=='space' and self.g.result):
            self.retry()
        elif k=='r' or k=='space' and (self.mode=='title' or self.demo or self.g.result):
            self.start()
        elif self.mode=='title':
            if k in ('n','c'):
                self.camp(*(self.slot if k=='c' and self.slot else (0,-1)))
            elif k=='v':
                self.start(True)
        elif k in ('p','esc') and not self.g.result:
            self.mode = 'play' if self.mode=='pause' else 'pause'
        elif self.mode=='play' and not self.demo:
            self.g.key(k)

    def update(self,dt):
        if self.mode in ('title','camp'):
            self.g.weather += dt
        elif self.mode=='play':
            self.g.update(dt,self.demo)
            if isinstance(self.g,Journey) and self.g.result=='won':
                self.camp(self.next+1,self.art)
            elif not self.demo and self.g.result=='won':
                self.record = min(self.record or self.g.finish,self.g.finish)
            if self.demo and self.g.end>2.8:
                self.start(True)

    def draw(self,w,rows):
        c = draw(self.g,w,rows,self.mode,self.demo,self.record)
        if self.mode=='camp':
            c.labels.clear()
            board(c,self)
        elif self.mode=='title' and self.slot and self.slot[0]:
            c.center(rows-2,f'여정 {self.slot[0]}/40 승',JADE)
        return c
