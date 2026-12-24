"""Virtual stadium pixels plus native terminal labels."""
from math import sin, cos, pi, tau
from paint import Paper, mix, width, letters, INK, WHITE, GOLD, JADE, PEARL, RED, FOG
from derby import TURN, CX, CY, DX, DY, NAMES, TIPS, clamp, location
from park import baseball, flight, field
from players import TEAM, pitcher, batter, EDGE

BAR = 0x111733
ORANGE = 0xff814c


def reticle(c,x,y,color):
    for i in (-1,1):
        for j in (-1,1):
            a,b = x+5*i,y+4*j
            c.box(a-1,b-1,3,3,INK)
            c.line(a,b,a-2*i,b,color)
            c.line(a,b,a,b-2*j,color)


def star(c,x,y,won,active=False):
    """Five-point badge with a bright rim and shaded lower tips."""
    top,base = (PEARL,ORANGE) if won else ((JADE,0x218289) if active else (0x58668c,0x303959))
    rows = ('   x   ','  xxx  ','xxxxxxx',' xxxxx ','  xxx  ',' xx xx ',' x   x ')
    for j,row in enumerate(rows):
        for i,ch in enumerate(row):
            if ch=='x':
                c.dot(x+i-3,y+j-3,mix(top,base,j/6))


def trophies(c,g):
    stars = g.stars
    # Keep the five opponents visible without covering the pitch or the meter.
    c.box(78,52,41,11,EDGE)
    c.box(79,53,39,9,BAR)
    for i in range(5):
        x = 82+i*8
        active = (i==g.pitch.kind)
        if active and g.new_star:
            c.glow(x,57,7,GOLD,.42+.19*sin(max(0,g.age-g.hold)*14))
        star(c,x,57,i in stars,active)
        if active:
            c.box(x-2,62,5,1,GOLD if i in stars else JADE)


def directions(dx,dy):
    return ('←' if dx<0 else '→')*abs(dx) + ('↑' if dy<0 else '↓')*abs(dy)


def zone(c,g):
    p = g.pitch
    ux,uy = g.aim
    for j in range(-1,2):
        for i in range(-1,2):
            x,y = CX+DX*i,CY+DY*j
            c.dot(x,y,0xffd99d)
            if g.age >= p.reveal and (i,j)==(p.x,p.y):
                c.arc(x,y,4,3,0,tau,INK)
                c.arc(x,y,3,2,0,tau,GOLD)
    x,y = CX+DX*ux,CY+DY*uy
    reticle(c,x,y,JADE if not g.cue else GOLD)
    c.box(x-1,y,3,1,WHITE)
    c.box(x,y-1,1,3,WHITE)
    u = g.progress
    if u < 0:
        return
    if g.age>=p.reveal and g.aim==(p.x,p.y) and g.delta<=0:
        # Converging pointers let the player keep looking at the ball.
        gap = 7+round(14*clamp(-g.delta/(p.flight*.80)))
        for side in (-1,1):
            a = x+gap*side
            for j in range(-2,3):
                b = a+side*abs(j)
                c.box(b-1,y+j,3,1,EDGE)
                c.dot(b,y+j,GOLD if g.cue else JADE)
    for i in range(9,0,-1):
        t = u-.025*i
        if t>=0:
            a,b = p.position(t)
            c.disk(round(a),round(b),1 if i<6 else 0,mix(TEAM[p.kind],WHITE,1-i/10))
    a,b = p.position(u)
    baseball(c,a,b,round(1+3.1*clamp(u)**2),g.clock)
    if g.cue:
        for k in range(4):
            t = pi/2*k
            c.arc(x,y,7,6,t-.27,t+.27,GOLD)


def impact(c,g):
    r = g.result
    if r.name in ('헛스윙','파울','지켜봄') and g.age>.4:
        # Keep the intended pitch and the player's last aim visible for correction.
        reticle(c,CX+g.aim[0]*DX,CY+g.aim[1]*DY,JADE)
        tx,ty = CX+g.pitch.x*DX,CY+g.pitch.y*DY
        c.arc(tx,ty,4,3,0,tau,INK)
        c.arc(tx,ty,3,2,0,tau,GOLD)
    if r.name == '지켜봄':
        return
    s = max(0,g.age-g.hold)
    x,y = map(round,g.contact)
    if g.age < TURN:
        baseball(c,x,y,round(1+3.1*clamp(1+r.timing/g.pitch.flight)**2),g.hit_clock)
        return
    if r.name in ('헛스윙','파울'):
        x += round((r.angle*.65 if r.name=='파울' else 4)*s*4)
        y += round((-25 if r.name=='파울' else 54)*s)
        if s < .52:
            baseball(c,x,y,3,g.clock)
        return
    if r.perfect:
        c.glow(x,y,24,0xffbf33,.76)
        for i in range(18):
            a = i*2.4
            d = 9+i%7+65*s
            c.line(x+round(cos(a)*d),y+round(sin(a)*d*.72),
                   x+round(cos(a)*d*1.5),y+round(sin(a)*d*1.16),GOLD if i%2 else WHITE)
        for i,col in ((0,GOLD),(2,PEARL)):
            c.arc(x,y,12+i+s*60,9+i+s*42,0,tau,col)
        letters(c,'PERFECT!',67,8,2,WHITE,GOLD,.65,EDGE)
    a,b = round(x+s*r.angle*.6),round(y-65*s)
    c.line(x,y,a,b,GOLD)
    baseball(c,a,b,4,g.hit_clock+s,True)


def header(c,g):
    w = c.w
    p = g.pitch
    n = min(10,len(g.history)+(g.state=='pitch'))
    c.box(0,0,w,4,BAR)
    c.box(0,4,w,1,0x354276)
    badge = 'MOONSHOT'
    if g.demo:
        badge = 'AUTO DEMO'
    elif g.replay:
        badge = '다시 치기'
    elif p.chance:
        badge = '찬스볼'
    c.text(1,0,f' {badge} ',INK,JADE if g.replay or p.chance else GOLD)
    c.text(13,0,f'{n:02}/10구',WHITE,BAR)
    c.text(23,0,f'{NAMES[p.kind]}  {p.speed} km/h',TEAM[p.kind],BAR)
    a = f'홈런 {g.hr:02}   최장 {g.longest:3}m'
    c.text(w-width(a)-2,0,a,GOLD,BAR)
    for i in range(10):
        col = (0x343860 if i>=len(g.history) else
               {'홈런':GOLD,'안타':JADE,'파울':ORANGE}.get(g.history[i].name,RED))
        c.box(1+2*i,2,1,2,col)
    c.text(23,1,'POWER',PEARL,BAR)
    for i in range(2):
        c.box(29+i*4,2,3,2,JADE if g.charge>i else 0x35416c)
    if g.charge==2:
        c.text(37,1,'충전 완료',JADE,BAR)
    elif g.state == 'result' and g.result.power:
        c.text(37,1,'파워 스윙',GOLD,BAR)
    c.text(48,1,f'별 {len(g.stars)}/5',GOLD,BAR)
    if g.tour:
        tour_hud(c,g)
        return
    a = f'BEST  {g.records.hr} HR   {g.records.longest}m'
    c.text(w-width(a)-2,1,a,FOG,BAR)


def bottom(c,g):
    w,h = c.w,c.h//2
    c.box(0,c.h-6,w,6,BAR)
    if g.state == 'result':
        r = g.result
        desc = f'{r.name}   '+(f'{r.direction} {abs(r.angle)}도   {r.distance}m   ' if r.distance else '')
        if r.board:
            desc += '전광판 직격!  '
        if g.new:
            desc += '경기 최장!' if g.tour else '비거리 신기록!'
        if g.tour and r.name in ('홈런','안타'):
            side = (r.angle>10)-(r.angle< -10)
            if side==g.season.target(g.pitch,len(g.history)-1):
                desc += '  표적 명중!'
        c.center(h-3,desc,INK,GOLD if r.name=='홈런' else JADE if r.name=='안타' else ORANGE)
        c.center(h-2,r.feedback + ('' if r.name=='지켜봄' else f'   {r.timing*1000:+.0f} ms'),WHITE,BAR)
        if g.demo:
            c.center(h-1,'SPACE 직접 시작',FOG,BAR)
        elif g.can_retry:
            c.center(h-1,' Z 이 공 다시 치기 (한 판에 1회)     SPACE 다음 ',INK,JADE)
        elif g.new_star:
            msg = '다섯 투수 정복!' if len(g.stars)==5 else NAMES[g.pitch.kind]+' 공략!  별 +1'
            c.center(h-1,msg+'     SPACE 넘기기',GOLD,BAR)
        else:
            c.center(h-1,'SPACE 넘기기     R 재도전     Q 종료',FOG,BAR)
        return
    p = g.pitch
    reveal = g.age >= p.reveal
    course = location(p.x,p.y) if reveal else '?'
    if reveal:
        keys = directions(p.x-g.aim[0],p.y-g.aim[1])
        guide = '방향키  '+keys if keys else '조준 일치'
    else:
        guide = TIPS[p.kind]
    if not g.history and (p.x,p.y)==(0,0) and not g.cue and g.aim==(0,0):
        guide = TIPS[0]
    prefix = '찬스볼 · 슬로 모션    ' if p.chance else ''
    if g.replay and not reveal:
        guide = '같은 코스와 같은 박자'
    c.center(h-3,prefix+f'코스 {course}   /   조준 {location(*g.aim)}     {guide}',JADE,BAR)
    # Faster deliveries also sweep the marker faster.
    sweep = .66*p.flight
    mid = w//2
    half = min(w//3, 30)
    span = round(half*p.window*.30/sweep)
    c.box(mid-half,2*h-4,2*half+1,2,0x2e3961)
    c.box(mid-span*2,2*h-4,span*4+1,2,0xb5533b)
    c.box(mid-span,2*h-4,span*2+1,2,GOLD)
    c.box(mid,2*h-4,1,2,PEARL)
    if g.progress >= 0:
        at = mid + round(half*clamp(g.delta/sweep,-1,1))
        c.box(at-1,2*h-4,3,2,INK)
        c.box(at,2*h-4,1,2,WHITE)
    c.text(mid-half-6,h-2,'빠름',FOG,BAR)
    c.text(mid+half+3,h-2,'늦음',FOG,BAR)
    if g.cue:
        c.center(h-1,'  지금 SPACE !  ' if not g.demo else '  스윙 타이밍  ',INK,GOLD)
    else:
        c.center(h-1,'SPACE 직접 시작    Q 종료' if g.demo else
                 '방향키 조준    SPACE 스윙    P 정지    Q 종료',PEARL,BAR)


def title(c,g):
    w,h = c.w,c.h//2
    c.box(0,0,w,2,BAR)
    c.center(0,'08    /    M O O N P O R T     P A R K    /    홈런의 전설',GOLD,BAR)
    a = f'최고 홈런  {g.records.hr}     최장 거리  {g.records.longest} m'
    c.box(0,c.h-8,w,8,BAR)
    from league import TOTAL
    action = '우승 기록' if g.season.index==TOTAL else '이어하기' if g.season.index else '시작'
    c.center(h-4,f'L 순회 리그 {action}  {g.season.index}/{TOTAL}승    '+a,JADE,BAR)
    c.center(h-3,'  SPACE   10구 도전  ',INK,GOLD if sin(g.clock*4)>0 else PEARL)
    c.center(h-2,'방향키로 조준하고 금빛 칸에 맞춰 SPACE',WHITE,BAR)
    if g.book.error:
        c.center(h-1,'리그 저장 오류 · 기존 파일 보존 · 이번 실행에서만 진행',ORANGE,BAR)
    else:
        c.center(h-1,'투수마다 홈런으로 별 모으기     V 자동 데모     Q 종료',FOG,BAR)


def modal(c,g):
    h = c.h//2
    w = min(66,c.w-4)
    x,y = (c.w-w)//2,h//2
    d = 5 if g.paused else 9
    c.wash(lambda a:mix(a,INK,.54))
    c.box(x-1,(y-d)*2-1,w+2,4*d+2,GOLD)
    c.box(x,(y-d)*2,w,4*d,BAR)
    if g.paused:
        c.center(y-3,'일 시 정 지',GOLD,BAR)
        c.center(y-1,'방향키 조준    금빛 칸에서 SPACE 스윙',WHITE,BAR)
        c.center(y,'연속 정타 2번이면 다음 공에 파워 스윙',JADE,BAR)
        c.center(y+1,'첫 공 홈런 실패 시 찬스볼   /   Z 한 번 다시 치기',GOLD,BAR)
        c.center(y+3,'P 계속    R 재도전    M 처음    Q 종료',FOG,BAR)
    else:
        stars = g.stars
        banner = '다섯 투수 정복!' if len(stars)==5 else f'별 {len(stars)} / 5'
        for i in range(5):
            # Light the five places in pitching order above the scorecard.
            sx = c.w//2 + (i-2)*10
            sy = (y-d)*2-6
            active = i in stars and g.age>=.12*i
            if active and sy>=4:
                c.glow(sx,sy,6,GOLD,.42)
            if sy>=4:
                star(c,sx,sy,active)
        c.center(y-8,('DEMO  ' if g.demo else '')+'10구 결과    /    '+banner,GOLD,BAR)
        c.center(y-6,f'홈런  {g.hr} / 10      최장 거리  {g.longest} m',WHITE,BAR)
        for i,name in enumerate(NAMES):
            def stat(r):
                s = r.name + (f' {r.distance}m' if r.distance else '')
                return s+' '*(14-width(s))
            c.text(x+4,y-4+i,name,TEAM[i],BAR)
            c.text(x+16,y-4+i,'별 +1' if i in stars else '  - ',GOLD if i in stars else FOG,BAR)
            for k in range(2):
                c.text(x+23+k*17,y-4+i,stat(g.history[2*i+k]),PEARL,BAR)
        c.center(y+2,f'PERFECT  {sum(r.perfect for r in g.history)}     전광판 직격  {sum(r.board for r in g.history)}',JADE,BAR)
        best = f'최고 기록   {g.records.hr} 홈런    {g.records.longest} m'
        if not g.demo and (g.hr>g.old_hr or g.longest>g.old_long):
            best = 'NEW!   '+best
        c.center(y+3,best,GOLD,BAR)
        if g.records.error:
            c.center(y+4,'저장 실패 / 이번 실행 동안만 기록 유지',ORANGE,BAR)
        c.center(y+5,' SPACE 직접 시작 ' if g.demo else ' SPACE 다시 도전 ',INK,GOLD)
        c.center(y+7,'M 처음     Q 종료',FOG,BAR)


def draw(g,w,h):
    c = Paper(120,36)
    result = g.state == 'result'
    if result and g.result.name in ('홈런','안타') and g.age > g.hold+.38:
        s = g.age-g.hold-.38
        flight(c,g,s)
        if g.result.name=='홈런' and s >= 1.58:
            letters(c,'HOME RUN',60,7,2,WHITE,GOLD,.47,EDGE)
    else:
        field(c,g.hit_clock if result and g.age<g.hold else g.clock)
        if g.tour:
            c.wash(lambda rgb:mix(rgb,g.season.park[5],.17))
            if g.state in ('pitch','result'):
                tour_board(c,g)
        pitcher(c,g)
        batter(c,g)
        if g.state == 'pitch':
            zone(c,g)
        if result:
            impact(c,g)
        if g.state == 'title':
            letters(c,'MOONSHOT',61,5,2,WHITE,GOLD,.69,EDGE)
    if result and g.result.name=='홈런' and not g.paused and h>=30:
        trophies(c,g)
    c.resize(w,h)
    if g.state == 'title':
        title(c,g)
    elif g.state in ('brief','summary','train','champion'):
        tour_panel(c,g)
    elif g.state == 'end' or g.paused:
        modal(c,g)
    else:
        header(c,g)
        bottom(c,g)
    return c


def visible_target(g):
    if (g.state=='pitch' and g.age<g.pitch.reveal
            and 'outside' in dict(g.season.goals)):
        return None
    return g.season.target(g.pitch,len(g.history)-int(g.state=='result'))


def tour_board(c,g):
    # Put the three outfield sectors on the LED board above the mound.
    target = visible_target(g)
    c.box(45,10,33,9,BAR)
    for side in (-1,0,1):
        x = 61+side*10
        if side==target:
            c.glow(x,15,7,GOLD,.5)
            c.disk(x,15,3,PEARL)
            c.disk(x,15,2,RED)
            c.disk(x,15,1,GOLD)
        else:
            c.disk(x,15,2,0x435179)
        if side==g.stance:
            c.box(x-3,18,7,1,JADE)
    wind = g.season.wind
    if wind:
        for base in (29,93):
            c.line(base,14,base,24,PEARL)
            for j in range(1,abs(wind)+3):
                wave = round(sin(g.clock*5-j*.55))
                x = base+j*(1 if wind>0 else -1)
                c.box(x,14+wave,1,4-j//4,RED if j%4<2 else WHITE)


def tour_hud(c,g):
    from league import SIDES,TOTAL
    s = g.season
    name,fence,carry,_,_,_ = s.park
    target = visible_target(g)
    aim = '?' if target is None else SIDES[1+target]
    c.box(0,4,c.w,4,BAR)
    report = s.report(s.stats(g.history,g.pitches))
    c.center(2,f'{s.index+1:02}/{TOTAL} {name}   {report}   표적 {aim}',GOLD,BAR)
    line = (f'펜스 {fence}m  바람 {carry:+}m {s.wind:+}도    '
            f'J 좌  K 중  L 우   스윙 {SIDES[g.stance+1]}')
    rival = s.chase(len(g.history))
    if rival:
        line += '   vs '+rival
    c.center(3,line,JADE,BAR)


def tour_panel(c,g):
    from league import TOTAL, MIX, LABEL
    s = g.season
    mid = c.h//4
    x = c.w//2-37
    c.wash(lambda a:mix(a,INK,.55))
    c.box(x-1,2*mid-19,76,39,GOLD)
    c.box(x,2*mid-18,74,37,BAR)

    def line(y,msg,col=WHITE):
        c.center(mid+y,msg,col,BAR)

    for j in range(8):
        for k in range(6):
            idx = j*6+k
            c.box(x+6+j*8+k,2*mid-12,1,2,
                  GOLD if idx<s.index else JADE if idx==s.index else 0x414367)
    if g.book.error:
        line(8,'저장 실패 · 이번 실행에서만 진행 유지',ORANGE)
    else:
        line(8,'M 처음     Q 종료',FOG)
    totals = f'{s.index}/{TOTAL} 승    안타 {s.hits}    홈런 {s.homers}    별 {s.stars}'
    levels = f'장타 {s.strength}    정밀 {s.control}    선구 {s.vision}'
    if g.state=='champion':
        line(-8,'M O O N S H O T    /    순회 리그 우승!',GOLD)
        for j in range(5):
            star(c,c.w//2+(j-2)*10,2*mid-5,True)
        line(1,'문포트에서 왕관까지, 여덟 구장을 정복했습니다.',JADE)
        line(3,totals)
        line(4,f'시즌 총 비거리 {s.meters:,}m    {levels}')
        line(6,'N 새 시즌 시작 · 첫 승리부터 새 진행 저장',GOLD)
    elif g.state=='train':
        line(-8,'구장 정복   /   성장 선택',GOLD)
        line(-4,totals)
        line(-2,f'구장 별 {s.park_stars}/30   ·   한 능력에 +{s.reward}단계   /   시즌 끝까지 유지',JADE)
        line(0,'1   장타    단계마다 비거리 +3m')
        line(1,'2   정밀    타구 각도 편차 5.5% 감소')
        line(2,'3   선구    타이밍 폭 +4.5% · 코스 최대 0.08초 일찍')
        line(4,levels,FOG)
        line(6,'숫자키로 선택  /  다음 구장  '+s.park[0],GOLD)
    elif g.state=='summary':
        line(-8,('승리!' if g.won else '목표 미달')+'   /   '+g.report,GOLD)
        line(-4,totals)
        line(-2,f"이번 경기   안타 {g.stats['hit']}   홈런 {g.hr}   별 {len(g.stars)}   최장 {g.longest}m",JADE)
        if not g.won:
            line(1,'현재 경기부터 다시 도전합니다. 이전 승리는 유지됩니다.')
            line(3,'방향은 J 좌 / K 중 / L 우 · 홈런 실패 직후 Z 다시 치기')
            line(6,'SPACE 재경기',GOLD)
        elif s.index==TOTAL:
            line(2,'마지막 추격 성공! 왕관 구장의 불이 켜집니다.',JADE)
            line(6,'SPACE 우승식',GOLD)
        else:
            line(0,f'구장 별 {s.park_stars}/30' + ('    26개부터 성장 +2' if s.index<=42 else ''),FOG)
            line(1,f'다음  {s.park[0]}  {s.index%6+1}차전')
            line(3,'  '.join(f'{LABEL[k]} {n}' for k,n in s.goals),JADE)
            line(6,f'SPACE 성장 +{s.reward} 선택' if s.reward else 'SPACE 작전 확인',GOLD)
    else:
        name,fence,carry,_,_,_ = s.park
        line(-8,f'{s.index+1:02}/{TOTAL}    {name}  {s.index%6+1}차전    /    {MIX[s.index%6]} 배합',GOLD)
        line(-4,f'중앙 {fence}m    바람 {carry:+}m  {s.wind:+}도 (우측 +)    {levels}',FOG)
        line(-2,'목표    '+'   +   '.join(f'{LABEL[k]} {n}' for k,n in s.goals),JADE)
        hints = dict(score='안타 1점 + 홈런 1점 + 표적 1점 · 목표 이상 추격',
                     outside='코스 반대쪽으로 안타 · 가운데 공은 중앙으로',
                     switch='매 투구 바뀌는 표적 방향으로 안타',
                     power='정타 두 번 뒤 파워 스윙으로 홈런',
                     star='다른 투수에게 홈런을 칠 때마다 별 하나',
                     run='연속 안타 · 홈런도 안타에 포함',far='140m 이상 안타',
                     solid='정타로 안타',sum='안타 비거리 합계',
                     left='좌측 안타',right='우측 안타',center='중앙 안타',
                     mark='표적 방향으로 안타')
        for j,(k,n) in enumerate(s.goals):
            line(j,hints.get(k,LABEL[k]+' 횟수'))
        if s.chase(0):
            line(2,f'상대 {s.chase(0)} 출발 → 최종 {s.chase(10)} · 두 공마다 득점',GOLD)
        line(3,'방향키 조준  /  J 좌  K 중  L 우  ·  좌우 스윙은 -5m')
        line(4,'매 공 중앙 시작  /  표적은 상단 표시  /  Z 한 번 다시 치기',FOG)
        line(6,f'SPACE 경기 시작    6승 시 성장 +1  (구장 별 {s.park_stars}/26 달성 시 +2)'
             if s.index<42 else 'SPACE 경기 시작    결승 6승 시 우승',GOLD)
