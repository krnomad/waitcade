"""The live shop floor doubles as the placement cursor."""
from art import (Board, BLACK, INK, NAVY, WHITE, SOFT, DIM, CYAN, GREEN,
                 PURPLE, PINK, GOLD, RED, TEAL, VIOLET, EDGE, width, sky,
                 desk, lobby, walker, confetti, ramen, trophy)
from season import STAGES, DEMAND, PLANS
from club import BOOK, CLOSE, DAYS, WAVES, seconds, seat_name, seat_range


def strip(c,row,parts,bg=NAVY):
    c.box(0,row*2,c.w,2,bg)
    gap = (c.w-sum(width(s) for s,_ in parts))//(len(parts)+1)
    x = (c.w-sum(width(s) for s,_ in parts)-gap*(len(parts)-1))//2
    for s,col in parts:
        c.text(x,row,s,col,bg)
        x += width(s)+gap


def header(c,g,h,demo):
    sky(c,2*h,g.age,g.booked)
    if g.season:
        c.text(1,0,f' {g.day}/20일  {DEMAND[g.weekday]} ',CYAN,INK)
        name,n,target = g.goal
        if g.contract:
            name = '계약 '+name
        goal = f' {name} {n}/{target}  +{g.reward:,}원 '
        c.text(c.w-width(goal)-1,0,goal,GOLD if n>=target else WHITE,INK)
        phase = {'play':f'마감까지 {seconds(g.closing-g.t):02d}초','shop':'마감 투자',
                 'result':'최종 결산','retry':'대회 무산'}[g.mode]
        c.text(1,h-1,f' {phase}  팬 {g.fans} ',GOLD,INK)
        stage = f' {g.week+1}주차 · {STAGES[g.week]} ' + ('B열 임대 ' if g.loan else '')
        c.text(c.w-width(stage)-1,h-1,stage,PINK,INK)
        return
    left = f' {g.day}일 / 4  {DAYS[g.day-1]} '
    if demo:
        left = f' DEMO   {g.day}일 / 4 '
    c.text(1,0,left,CYAN,INK)
    phase = {'play':f"마감까지 {seconds(CLOSE-g.t):02d}초", 'shop':'영업 마감', 'result':'최종 결산'}
    c.text(1,h-1,' '+phase[g.mode]+' ',GOLD,INK)
    goal = '★ 대회 성공' if g.booked else '목표  4일차 대회'
    c.text(c.w-width(goal)-3,0,' '+goal+' ',PINK,INK)
    req = 'A·B 각 3연석' if g.capacity>=7 else 'B열 증설 필요'
    c.text(c.w-width(req)-3,h-1,' '+req+' ',WHITE,INK)


def tickets(c,g,y,h):
    for j in range(3):
        x = j*c.w//3
        w = (j+1)*c.w//3-x-1
        index = j+max(0,g.choice-2)
        chosen = index==g.choice and bool(g.queue)
        bg = TEAL if chosen else NAVY
        c.box(x,2*y,w,h*2,bg)
        if index>=len(g.queue):
            c.mid(x+w//2,y+(h-1)//2, '· 대기 없음 ·' if j==0 else '· · ·',DIM)
            continue
        p = g.queue[index]
        patience = seconds(min(p.deadline,g.closing)-g.t)
        stay = seconds(min(p.stay,g.closing-g.t))
        label = ('▶ ' if chosen else '  ') + f'{index+1}  {p.kind} {p.count}인'
        c.text(x+1,y,label,GOLD if p.kind=='대회' else WHITE)
        c.text(x+3,y+1,f'인내 {patience:2}초  이용 {stay:2}초',RED if patience<=3 else CYAN)
        if h>=3:
            full = min(w-6,19)
            length = max(1,round(full*(min(p.deadline,g.closing)-g.t)/p.limit))
            c.box(x+3,2*y+4,full,1,EDGE)
            c.box(x+3,2*y+4,length,1,RED if patience<=3 else GREEN)
        if w>=35 and h>=4:
            for k in range(min(p.count,2)):
                walker(c,x+w-4-6*k,2*(y+h)-1,(p.style+k)%6,g.age)


def forecast(g):
    if g.season:
        q = next((p for p in g.queue+g.future if p.kind=='대회'),None)
        if q:
            eta = f'{seconds(q.at-g.t)}초 뒤' if q.at>g.t else '지금!'
            need = 'A·B 각 3연석' if q.count==6 else '한 줄 3연석'
            return f'예약 {eta} · {need}',GOLD
        if g.required:
            return ('★ 개최 성공' if g.booked else '예약 실패 · 마감 후 R'),PINK
        return f'{PLANS[g.plan].split()[0]} · 예약 성공 {g.matches}팀',PURPLE
    if g.booked:
        return '★ 결승 진행 중  ·  별밤 PC방에 오신 것을 환영합니다',GOLD
    if g.day==4:
        if g.t>=BOOK:
            return ('대회팀 대기 중!  A·B 각 3연석 → Space' if any(
                p.kind=='대회' for p in g.queue) else '대회 예약 실패  ·  마감까지 영업 가능'),RED
        return f'대회 6인  {seconds(BOOK-g.t)}초 뒤  |  A·B 각 3연석 비우기',GOLD
    team = next((q for q in g.future if q.count>1),None)
    if team:
        return f'다음 단체  {team.count}인  {seconds(team.at-g.t)}초 뒤  ·  이용 {team.stay//10}초',PURPLE
    return '오늘 단체 입장 종료',SOFT


def floor(c,g,y,rows):
    t = g.t if not g.wait_start else g.age
    ids = g.preview
    busy = g.occupied
    for line in range(2):
        first = y+line*rows//2
        label = y+(line+1)*rows//2-1
        h = (label-first)*2
        if line and g.capacity==4:
            lobby(c,first*2,h,t,g.queue,g.auto)
            c.mid(c.w//2,label,"B열 증설 46,000원" if g.season else "- B열 예정지  ·  증설 19,000원 -",SOFT)
            continue
        for col in range(4):
            i = line*4+col
            x = col*c.w//4
            w = (col+1)*c.w//4-x
            if i>=g.capacity:
                c.box(x,first*2,w,h,NAVY)
                c.mid(x+w//2,first+1,'라면 AUTO' if g.auto else '라면 BAR',PINK)
                for k in (-5,0,5):
                    ramen(c,x+w//2+k,2*label-1,t+k)
                c.mid(x+w//2,label,"+ B4 증설",DIM)
                continue
            v = busy.get(i)
            pc = i in g.premium
            desk(c,x,first*2,w-1,h,i,v,pc,i in ids,t,g.booked)
            name = seat_name(i)+('★' if pc else ' ')
            bg = BLACK
            if v:
                left = seconds(v.end-g.t)
                mark = ('!' if left<=3 else '●')+f'{left:02}초'
                order = v.hungry(g.t) and i==v.seats[0]
                if order:
                    mark += ' S' if c.w<96 else ' 라면 S'
                fg = RED if left<=3 else GOLD if order else CYAN
            elif i in ids:
                mark,fg,bg = '▶ 배치',BLACK,GREEN
            else:
                mark,fg = '○ 빈자리',GOLD if pc else SOFT
            c.mid(x+w//2,label,f' {name} {mark} ',fg,bg)
    if g.booked:
        confetti(c,y*2,rows*2,t)


def play(c,g,head):
    b = g.bill
    strip(c,head,[(f'이용료 {b.fees:,}',CYAN),(f'간식 {b.food:,}',PINK),
                  (f'보유 {g.cash:,}원',GOLD),(f'빈자리 {g.capacity-len(g.occupied)}/{g.capacity}',WHITE),
                  ('라면 AUTO' if g.auto else f'S 라면 {len(g.orders)}',GREEN)])
    nxt = g.future[0] if g.future else None
    info = f'입장 예고  {nxt.kind} {nxt.count}인 / {seconds(nxt.at-g.t)}초' if nxt else '신규 입장 종료'
    strip(c,head+1,[forecast(g),(info,SOFT)],BLACK)
    ticket_h = min(4,2+(c.h-24)//5)
    y = c.h-4-ticket_h
    floor(c,g,head+2,y-head-2)
    tickets(c,g,y,ticket_h)
    p = g.selected
    if g.season and g.wait_start:
        msg = 'Space 첫 손님 착석 · 영업 시작   |   금요일 예약은 모두 필수'
    elif g.wait_start:
        msg = 'Space 한 번으로 첫 손님 착석  +1,200원  ·  지금은 시간 정지'
    elif g.booked and not g.season and not g.preview:
        msg = '★ 별밤배 개막  ·  양 팀 6명 착석!  전 좌석 생중계 ★'
    elif g.preview:
        msg = f'{p.kind} {p.count}인   →   {seat_range(g.preview)}   +{g.fee(p,g.preview):,}원   [Space] 착석'
    elif p:
        msg = ('★ 고사양석 필요' if p.kind=='고사양' else 'A·B 각 3연석 필요' if p.count==6
               else f'{p.count}연석 필요' if p.count>1 else '만석')+('  ·  ↑↓ 다른 손님 먼저 받기' if len(g.queue)>1 else '  ·  퇴실 대기 중')
    else:
        msg = '대기 손님 없음  ·  '+('라면 자동 배달 중' if g.auto else '라면 주문은 S')
    c.mid(c.w//2,c.h-4,msg,GOLD if p else CYAN)
    tip = '○ 빈자리   ● 이용 중   ! 퇴실 임박   ★ 고사양'
    if g.wait_start:
        tip = '다음 3인 팀을 위해 1인 손님은 잠시 기다리게 해 보세요'
    if g.season and g.wait_start:
        tip = '예약 시간 전 연석을 남기세요 · 일반 목표는 보너스'
    if not g.season and g.day==4 and 250<=g.t<BOOK and not g.preview:
        tip = '지금 받으면 대회 때까지 앉아 있을 수 있어요'
    if g.season and g.week==3 and g.wait_start:
        tip = 'B 10초마다 한 번 · 착석 중인 최대 팀 인원 × 2만큼 팬 증가'
    if g.note and g.age<g.until:
        tip = g.note
    risk = g.at_risk()
    if risk:
        other = '↑↓ 대기 선택' if risk in g.queue else '←→ 자리 변경 또는 보류'
        tip = f'! 여기에 받으면 {risk.kind} {risk.count}인 연석 부족  ·  {other}'
    c.mid(c.w//2,c.h-3,tip, RED if risk else GREEN if tip==g.note else SOFT)
    strip(c,c.h-2,[('←→ 연석 선택',CYAN),('↑↓ 대기 선택',WHITE),('Space/Enter 배치',GREEN),('S 라면 배달',PINK)])
    if g.season:
        if g.week==3:
            live = '중계 완료' if g.t//100 in g.broadcasts else f'B 최대팀 중계 팬 +{g.audience}'
            c.mid(c.w//2,c.h-1,f'P 정지  Q 저장 종료  대기 {len(g.queue)}팀  |  {live} · 갱신 {seconds(100-g.t%100)}초',GOLD)
            return
        c.mid(c.w//2,c.h-1,f'P 정지   Q 저장 종료   |   대기 {len(g.queue)}팀   주방 '+('특제' if g.kitchen else '기본')+('   안내 직원' if g.staff else ''),SOFT)
        return
    if g.wait_start:
        c.mid(c.w//2,c.h-1,'L 장편 20일 시작   C 시즌 이어하기   Space 나흘 경영   Q 종료',GOLD)
        return
    c.mid(c.w//2,c.h-1,'P 일시정지    Q 종료   |   기다리면 보류 · 인내 0초에 이탈',SOFT)


def summary(c,g,h,best):
    result = g.mode=='result'
    w = c.w
    l,r = w//4, w*3//4
    top = h+1
    ratio = 2 if c.h>=33 else 1
    bottom = top+7*ratio+1
    for x in (1,w//2+1):
        c.box(x,top*2,w//2-2,(bottom-top)*2,NAVY)
        c.box(x,top*2,w//2-2,2,VIOLET if x>1 else TEAL)
    c.mid(l,top, '4일간 영업 합계' if result else f'{g.day}일차 정산',WHITE)
    bills = g.history if result else [g.bill]
    def total(key):
        return sum(getattr(b,key) for b in bills)
    for j,(name,val,col) in enumerate([
        ('이용료',total('fees'),CYAN),('간식',total('food'),PINK),
        ('전기료',-total('power'),SOFT),('관리비',-total('rent'),SOFT),
        ('순이익',total('profit'),GREEN),('보유금',g.cash,GOLD)]):
        row = top+(j+1)*ratio
        c.text(4,row,name,col)
        s = f'{val:,}원'
        c.text(w//2-5-width(s),row,s,col)
    c.mid(l,bottom-1,f"방문 {total('people')}명   이탈 {total('lost')}명",SOFT)
    if result:
        c.mid(r,top,'★ 대회 개최 성공 ★' if g.booked else '대회 개최 실패',GOLD if g.booked else RED)
        for j,b in enumerate(bills):
            c.mid(r,top+(j+1)*ratio,f'{j+1}일차   {b.profit:>8,}원',WHITE)
        c.mid(r,top+5*ratio,'최고 순이익',PURPLE)
        c.mid(r,top+6*ratio,f'{best:,}원',GOLD)
        c.mid(r,bottom-1,f'누적 투자 {g.spent:,}원',SOFT)
        reason = ('6인 결승을 생중계한 우리 동네 인기 매장!' if g.booked else
                  '다음에는 B열 3석을 증설하세요' if g.capacity<7 else '4일차 마감 13초 전, 두 줄에 3석씩 남겨 두세요')
        c.mid(w//2,bottom+1,reason,CYAN)
        if c.h-bottom>8:
            lobby(c,(bottom+2)*2,(c.h-bottom-5)*2,g.age,[],g.auto)
            if g.booked:
                trophy(c,(bottom+2)*2,(c.h-bottom-5)*2,g.age)
        strip(c,c.h-2,[('R 다시 도전',GREEN),('P 일시정지',WHITE),('Q 종료',SOFT)])
        c.mid(w//2,c.h-1,g.note or '최고 기록은 투자비 차감 전 누적 순이익 기준',SOFT)
        return
    c.mid(r,top,'마감 투자   ·   시간 제한 없음',WHITE)
    items = g.upgrades()
    for j,(name,cost,desc,_) in enumerate(items):
        row = top+(j+1)*ratio
        chosen = j==g.choice
        bg = TEAL if chosen else NAVY
        c.box(w//2+1,2*row,w//2-2,2,bg)
        c.text(w//2+2,row,('▶ ' if chosen else '  ')+name,WHITE if chosen else SOFT)
        s = f'{cost:,}원' if cost else 'GO'
        c.text(w-width(s)-3,row,s,GREEN if cost<=g.cash else RED)
    c.mid(r,top+5*ratio,items[g.choice][2],GOLD)
    c.mid(r,top+6*ratio,f'총 {g.capacity}석   ★ {len(g.premium)}석   라면 '+('자동' if g.auto else '수동'),CYAN)
    c.mid(r,bottom-1,'여러 번 구매 가능',SOFT)
    wave = WAVES[g.day]
    group = sum(n in (2,3) for _,n,*_ in wave)
    pc = sum(n==0 for _,n,*_ in wave)
    c.mid(w//2,bottom+1,f'내일  {DAYS[g.day]}   |   친구 {group}팀  ·  고사양 수요 {pc}명',PURPLE)
    c.mid(w//2,bottom+2,'4일차 대회  ·  마감 13초 전 A·B 각 3연석 필요',GOLD)
    if c.h-bottom>9:
        lobby(c,(bottom+3)*2,(c.h-bottom-7)*2,g.age,[],g.auto)
    tip = '고사양 PC가 없으면 해당 손님은 단골로 바뀝니다'
    if g.day==3 and g.capacity==4:
        tip = '마지막 기회!  B열이 없으면 대회가 무산됩니다'
    if g.note and g.age<g.until:
        tip = g.note
    c.mid(w//2,c.h-3,tip,WHITE)
    strip(c,c.h-2,[('↑↓ 선택',CYAN),('Space/Enter 구매 또는 영업',GREEN),('P 일시정지',WHITE),('Q 종료',SOFT)])
    c.mid(w//2,c.h-1,'다음 날 영업을 선택하면 남은 돈은 이월됩니다',SOFT)


def draw(g,w,h,best=0,demo=False):
    c = Board(w,h)
    head = min(6,3+(h-24)//3)
    header(c,g,head,demo)
    if g.mode=='play':
        play(c,g,head)
    elif g.season:
        season_summary(c,g,head)
    else:
        summary(c,g,head,best)
    if demo:
        c.labels = {k:v for k,v in c.labels.items() if k[1]<h-2}
        c.box(0,(h-2)*2,w,4,NAVY)
        c.mid(w//2,h-2,'자동 시연   ·   P 일시정지    Q 종료',GREEN)
        c.mid(w//2,h-1,'실제 영업과 같은 가격과 배치 규칙  ·  기록 미반영',SOFT)
    if g.paused:
        y = h//2-3
        c.labels = {k:v for k,v in c.labels.items() if not y<=k[1]<y+7}
        c.box(0,2*y,w,14,NAVY)
        c.mid(w//2,y+1,'·  일시정지  ·',GOLD)
        c.mid(w//2,y+3,'금요일 모든 예약 착석 · Q 저장 종료' if g.season else '목표  4일차 마감 13초 전  A·B 각 3연석에 대회팀 배치',CYAN)
        c.mid(w//2,y+5,'P 계속하기     Q 종료',WHITE)
    if getattr(g,'save_error',False):
        c.mid(w//2,h-1,' 저장 실패 · Q 재시도 후 실패 시 저장 없이 종료 ',RED,INK)
    return c


def season_summary(c,g,h):
    x = c.w//2
    if g.mode=='retry':
        c.mid(x,h+2,f'{STAGES[g.week]} 예약 {g.matches}/{g.required}팀 착석',RED)
        c.mid(x,h+5,'연석 부족 경고가 뜨면 ←→로 옮기거나 배치를 미루세요.',WHITE)
        c.mid(x,h+7,'6인은 A·B 각 3연석, 3인은 한 줄 3연석이 필요합니다.',CYAN)
        c.mid(x,h+10,'R 오늘 개점부터 재도전 · 이전 날 투자와 잔액 유지',GOLD)
        c.mid(x,c.h-2,'Q 저장 종료',SOFT)
        return
    if g.mode=='result':
        c.mid(x,h+1,'★ 별밤 PC방 · 지역 리그 결승 개최 성공 ★',GOLD)
        c.mid(x,h+3,f'동네 교류전부터 결승까지 4개 대회 완주  ·  목표 {g.stars}/20일',CYAN)
        c.mid(x,h+5,f'누적 순익 {g.total:,}원  ·  보상 {g.bonus:,}원  ·  투자 {g.spent:,}원',WHITE)
        c.mid(x,h+7,f'방문 {sum(b.people for b in g.history)}명   응원 팬 {g.fans}명   잔액 {g.cash:,}원',PINK)
        c.mid(x,h+8,f'결승 잔액 2만원당 응원 팬 +10 · 총 +{g.final_fans}명 포함',SOFT)
        trophy(c,(h+9)*2,(c.h-h-12)*2,g.age)
        c.mid(x,c.h-2,'R 첫 화면    Q 저장 종료',GREEN)
        return
    b = g.bill
    c.mid(x,h+1,f'오늘 {b.people}명 · 이탈 {b.lost}명 · 순익 {b.profit:,}원 · 목표 보상 {g.award:,}원',WHITE)
    c.mid(x,h+2,f'보유 {g.cash:,}원   총 {g.capacity}석   ★ {len(g.premium)}석   팬 {g.fans}',CYAN)
    items = g.upgrades()
    for i,(name,cost,_,_) in enumerate(items):
        row = h+4+i
        chosen = i==g.choice
        c.box(x-25,row*2,50,2,TEAL if chosen else NAVY)
        c.text(x-22,row,('▶ ' if chosen else '  ')+name,WHITE)
        c.text(x+7,row,f'{cost:>9,}원' if cost else '       GO',GREEN if cost<=g.cash else RED)
    c.mid(x,h+11,items[g.choice][2],GOLD)
    w,d = divmod(g.day,5)
    forecast_text = ('단골 중심','친구 연석 중심','★ 없으면 단골로 방문','전원 주문',
                     ('45초 3인','45초 6인','17초 3인 + 45초 6인','17초·45초 각 6인')[w])[d]
    c.mid(x,h+13,f'내일 {g.day+1}일 · {DEMAND[d]} · {forecast_text}',PURPLE)
    c.mid(x,h+14,f'{STAGES[w]}까지 {5-d}일 · 6인전 B열 없으면 하루 9,000원 임대',SOFT)
    if g.offer:
        extra = (5,2,2,3)[g.day%5]
        status = '계약 취소' if g.pending else '계약 신청'
        c.mid(x,h+15,f'F {status} · 내일 목표 +{extra} · 비용 15,000원 / 성공 보상 40,000원',GOLD)
    if c.h>=32:
        lobby(c,(h+16)*2,(c.h-h-20)*2,g.age,[],g.auto)
    c.mid(x,c.h-3,g.note if g.note and g.age<g.until else '금요일만 필수 · 평일 예약 성공 시 팬 +5',PINK)
    c.mid(x,c.h-2,'↑↓ 선택    Space/Enter 구매 또는 영업    P 정지    Q 저장 종료',GREEN)
    plan = '←→ 내일 요금  '+PLANS[g.plan] if g.day>=5 else '첫 대회 후 요금제 선택 가능 · 여러 번 구매 가능'
    c.mid(x,c.h-1,plan,CYAN)
