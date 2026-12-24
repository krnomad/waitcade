"""Stall, receipt and closing scene."""
from math import ceil, sin
from pixels import (Canvas, INK, TEXT, MINT, GOLD, RED, WINE, BOARD, BLUE, FLAVORS,
                    IRON, BATTER, TOAST, CRISP, BURNT, mix, fish, person, alley, width)
from winter import daily_goal, PLANS, label as order_label, ITEMS, DISTRICTS, WEATHER, CLIENTS, SKY, EFFECT
from stall import DAYS, FILL, GOAL, SHOP

WOOD = 0x472739
GREEN = 0x15524b


def header(c, g):
    c.band(0, WINE)
    c.band(1, BOARD)
    c.text(2,0,"* 눈꽃 붕어빵 *",GOLD,WINE)
    if g.winter:
        c.mid(0,f"{g.day}/20일  {g.district}  {WEATHER[g.weather]}",TEXT,WINE)
        right = g.target
    else:
        c.mid(0,f"{g.day}일 / 4   {DAYS[g.day-1]}",TEXT,WINE)
        right = f"단골 {g.fans}/{GOAL}명"
    c.text(c.w-width(right)-2,0,right,MINT,WINE)
    sec = ceil(g.duration-g.t)
    c.text(2,1,f"마감 {sec:02}초",RED if sec <= 8 else TEXT,BOARD)
    c.mid(1,f"판매 {g.book.sold}개   잔액 {g.cash:,}원",GOLD,BOARD)
    label = "자동 시연 중" if g.demo else f"최고 {g.best:,}점"
    if g.winter:
        label = f"누적 단골 {g.fans}명"
    c.text(c.w-width(label)-2,1,label,BLUE,BOARD)


def customers(c,g,r):
    w, t = c.w, g.clock
    alley(c,2*r,t,g.fans,g.weather==3 if g.winter else g.day >= 3)
    c.band(r,BOARD,2)
    waiting = [o.face for o in g.queue]
    reacts = [f for f,(_,until) in g.faces.items() if until > g.t and f not in waiting]
    slots = max(3,len(waiting))
    span = (w-12)//slots
    for i in range(slots):
        x = 1+span*i+span//2
        if i >= len(waiting):
            if reacts:
                face = reacts.pop()
                person(c,x,2*r,face,t,g.faces[face][0])
                c.mid(r,"고마워요!" if g.faces[face][0]>0 else "아쉬워요",BLUE,BOARD,x)
            elif i == len(waiting) and g.future:
                o = g.future[0]
                c.mid(r,"다음 손님",BLUE,BOARD,x)
                c.mid(r+1,f"{ceil(o.at-g.t)}초 뒤",TEXT,BOARD,x)
            continue
        o = g.queue[i]
        left = ceil(o.end-g.t)
        mood, until = g.faces.get(o.face,(0,0))
        if until <= g.t:
            mood = -1 if left <= 3 else 0
        if o.group:
            for k in (-1,1):
                person(c,x+k*8,2*r,(o.face+k)%7,t,tiny=True)
        person(c,x,2*r,o.face,t,mood)
        label = ("축제단 " if o.group else "")+FILL[o.flavor]+f" {o.need}개"
        if g.winter:
            label = order_label(o)
        c.mid(r,label,FLAVORS[o.flavor],BOARD,x)
        n = min(9,span-7)
        fill = ceil(n*(o.end-g.t)/(o.end-o.at))
        c.mid(r+1,"="*fill+"."*(n-fill)+f" {left:2}초",RED if left <= 3 else MINT,BOARD,x)
    # Kraft bag at the end of the counter
    x, y = w-7,2*r-8
    if g.flight and .38 < g.t-g.flight[1] < .83:
        # A little bounce and a glimpse of pastry as it slips behind the rim.
        y -= int(g.t-g.flight[1]<.70)
        fish(c,x,y-1,8,5,TOAST,rim=False)
    c.box(x-4,y,9,8,0xd88942)
    c.box(x-4,y+1,7,7,0xffcc7f)
    c.box(x-4,y,9,1,0xffe2a2)
    c.box(x-3,y-1,7,1,0x813733)
    c.stamp(x-3,y+3,(".rr.r","rrrrr",".rr.r"),{"r":0xb54727})
    c.mid(r,"보온함" if 2 in g.gear else "봉투",GOLD,BOARD,x)
    c.mid(r+1,f"{len(g.stock)}개",TEXT,BOARD,x)


def forecast(c,g,r):
    c.band(r,WOOD)
    c.text(1,r,("[F] " if g.day>1 else "속  ")+FILL[g.flavor],FLAVORS[g.flavor],WOOD)
    nextup = "주문 끝"
    if g.future:
        o = g.future[0]
        nextup = f"{ceil(o.at-g.t)}초 후 "+("축제단 " if o.group else "")+FILL[o.flavor]+f" {o.qty}개"
    if g.winter and g.future:
        nextup = f"{ceil(o.at-g.t)}초 후 "+order_label(o)
    c.text(15,r,nextup,GOLD,WOOD)
    stock = "보온  팥 %d  슈 %d"%tuple(sum(k.flavor==f for k in g.stock) for f in (0,1))
    stale = False
    if g.stock:
        age = g.t-g.stock[0].since
        stale = age >= g.shelf[0]
        stock += ("  폐기 " if stale else "  신선 ")+f"{ceil(g.shelf[stale]-age)}초"
    c.text(c.w-1-width(stock),r,stock,RED if stale else TEXT,WOOD)


def grill(c, g, r, footer):
    n = len(g.pans)
    top, bottom = 2*r, 2*(footer-2)
    height = bottom-top
    c.box(0,top,c.w,height,0x301c2a)
    c.band(footer-2,BOARD,2)
    for i,cake in enumerate(g.pans):
        a,b = i*c.w//n,(i+1)*c.w//n
        span = b-a
        x,y = (a+b)//2, (top+bottom)//2
        c.box(a+1,top+1,span-2,height-2,0x63708b)
        c.box(a+2,top+2,span-4,height-4,0x252638)
        c.box(a+3,top+2,span-6,height-5,0x34374a)
        for j in (a+2,b-3):
            c.dot(j,top+1,0xb2bed2)
            c.dot(j,bottom-2,0x9baac0)
        size = min(span-3, int((height-1)*1.9),36)
        tall = min(height-2, round(size*.55))
        state = g.stage(cake) if cake else "empty"
        age = g.t-cake.since if cake else 0
        if cake:
            for dx in range(-size//2+3,size//2-1):
                c.box(x+dx,bottom-2,1,1,0xff873a if sin(g.clock*12+dx*5)>.2 else 0xd23b27)
            c.glow(x,bottom-3,size//2,0xff561a,.4)
            ready, low, high, burn = g.limits(cake)
            if state == "raw":
                colors = tuple(mix(p,q,age/ready*.85) for p,q in zip(BATTER,TOAST))
            else:
                colors = {"burn":BURNT,"ok":TOAST,"star":CRISP,"late":TOAST}[state]
        else:
            colors = IRON
        flip = cake and cake.side
        turn = flip and age < .26
        fish(c,x,y,size,max(2,int(tall*abs(age/.13-1))) if turn else tall,colors,bool(flip))
        if cake:
            # Filling peeking through the seam, little dollop during pouring.
            f = cake.flavor
            col = (0x98253d,0xfff59b)[f]
            if state != "burn" and not turn:
                if not flip and age < .66:
                    c.box(x-3,y-1,7,2,col)
                    c.box(x-2,y-2,5,4,col)
                    c.box(x-1,y-2,2,1,FLAVORS[f])
                else:
                    c.box(x-2,y+tall//3,4,1,col)
            smoke = state == "burn"
            if smoke or age >= .72:
                for k in (-1,1):
                    for j in range(5 if smoke else 4):
                        u = (g.clock*1.7+j*.23+k*.1)%1
                        px = x+k*(size//4)+round(1.3*sin(u*5+g.clock*3+k))
                        py = top+int((1-u)*height*.33)
                        col = 0x110f22 if smoke else 0xfffaff
                        c.box(px,py,2 if smoke else 1,1,mix(c.pix[py][px],col,1-u*.8))
        action = "꺼내기" if flip else "뒤집기"
        tag = {"empty":"붓기","raw":"뒷면..." if flip else "앞면...","star":"*"+action,
               "ok":">"+action,"late":"!"+action,"burn":"X 폐기"}[state]
        color = dict(empty=BLUE,raw=TEXT,star=GOLD,ok=MINT,late=RED,burn=RED)[state]
        c.mid(footer-2,f"[{i+1}] "+tag,color,BOARD,x)
        if not cake:
            c.mid(footer-1,FILL[g.flavor]+" 대기",FLAVORS[g.flavor],BOARD,x)
        else:
            flavor = FILL[cake.flavor]
            length = min(13,span-10)
            meter = ["-" if j*burn/length < ready else "=" for j in range(length)]
            for j in range(length):
                if low <= (j+.5)*burn/length <= high:
                    meter[j] = "*"
            meter[min(length-1,int(age/burn*length))] = "|"
            c.mid(footer-1,flavor+" "+("설익음" if not cake.quality else "".join(meter)),
                  FLAVORS[cake.flavor],BOARD,x)
    if g.flight:
        i, time, f = g.flight
        u = (g.t-time)/.55
        if 0 <= u < 1:
            x = round(c.w*(i+.5)/n*(1-u)+(c.w-7)*u)
            y = round((top+height//2)*(1-u)+(top-12)*u-10*sin(u*3.14))
            fish(c,x,y,9,5,TOAST,rim=False)
            c.dot(x,y,FLAVORS[f])


def counter(c,g):
    extra = c.h-24
    orders = 9+extra//2
    foot = c.h-3-int(extra>=6)
    customers(c,g,orders)
    header(c,g)
    forecast(c,g,orders+2)
    grill(c,g,orders+3,foot)
    msg, mood, until = g.toast
    if g.mode == "ready":
        msg = "첫 손님 팥 1개   [1]로 시작  >  *가 뜨면 [1] 뒤집고  >  다시 *에 [1] 꺼내기"
    elif g.winter:
        if g.clock > until:
            msg = g.effect+"   /   신선 "+str(g.shelf[0])+"초   /   * 양면 바삭 팁"
    elif g.clock > until:
        msg = ("단골 32명 + 축제단 팥 8개 성공이 목표" if g.day < 4 else
               "축제단 주문 성공!" if g.festival else "마감 14초 전 축제단 도착!  팥 8개 준비")
        if g.day == 4 and g.t >= 34 and not g.festival:
            msg = "축제단은 갓 익힌 팥만 받아요!  남은 수량을 확인하세요"
        elif g.day < 4:
            hints = ("단골 32명 + 축제단 팥 8개 성공이 목표",
                     "양면 모두 *에 누르면 바삭!   도착 1.5초 안에 팔면 팁 +100원",
                     "설익거나 식은 빵이 한 개라도 있으면 단골이 되지 않아요",
                     "보온 "+str(g.shelf[0])+"초 후 반값   "+str(g.shelf[1])+"초 후 폐기   마감 때 남아도 폐기")
            msg = hints[int(g.t//6)%len(hints)]
    c.band(foot,WOOD)
    c.mid(foot,msg,RED if mood<0 and g.clock<until else GOLD,WOOD)
    if g.winter:
        task,got,goal = g.task
        booking = (f"{ceil(g.booking.at-g.t)}초 뒤 "+order_label(g.booking) if g.t<g.booking.at else
                   "예약 성공" if g.festival else "예약 진행 중" if any(o.group for o in g.queue) else "예약 종료")
        c.mid(c.h-2,f"{CLIENTS[g.week]} 의뢰 {task} {got}/{goal} (+3000원)   |   {booking}",MINT)
        if foot+3<c.h:
            c.mid(foot+1,f"{g.effect}    순이익 {g.book.profit:,}원    폐기 {g.book.waste}개    도장 {g.stamps}",BLUE)
        c.mid(c.h-1,"숫자 붓기 / 뒤집기 / 꺼내기    "+("F 속 전환" if g.day>1 else "내일 슈크림")+"    P 멈춤   Q 저장 종료")
        return
    if foot+3<c.h:
        gear = "  /  ".join(SHOP[i][0] for i in sorted(g.gear)) or "기본 틀 3개"
        c.mid(foot+1,gear+"     오늘 순이익 %s원    폐기 %d개"%(f"{g.book.profit:,}",g.book.waste),BLUE)
    if g.mode=="ready":
        c.mid(c.h-2,getattr(g,"notice","[W] 새 겨울 20일 (약 20분)    [C] 이어하기    [1~3] 4일 장사"),MINT)
    else:
        c.mid(c.h-2,"... 기다려요   > 적당   * 바삭 +300원   ! 곧 타요   X 폐기",MINT)
    controls = "숫자 붓기 / 뒤집기 / 꺼내기   "+("F 속 전환" if g.day>1 else "2일차 슈크림")
    if g.mode=="ready":
        controls = "1~3 틀 선택   V 자동 데모"
    if g.demo:
        controls = "자동 데모   SPACE 직접 하기"
    c.mid(c.h-1,controls+"    P 일시정지   Q 종료")


def receipt(c,g):
    final = g.mode=="result"
    r = max(7,c.h-19)
    alley(c,2*r,g.clock,g.fans,True)
    for i in range(min(g.fans,c.w//13)):
        person(c,8+13*i,2*r,i%7,g.clock,1,tiny=r<10)
    header(c,g)
    c.band(r,INK,19)
    c.band(r,WOOD)
    title = "눈꽃 축제  /  동네 명물 달성!" if g.won else "눈꽃 축제  /  목표 미달"
    c.mid(r,title if final else f"{g.day}일차 마감   /   {DAYS[g.day-1]} 정산",GOLD,WOOD)
    b = g.book
    c.mid(r+1,f"판매 {b.sold}개   바삭 {b.crisp}   설익음 {b.poor}   식음 {b.stale}   떠난 손님 {b.missed}   단골 +{b.fans}",BLUE)
    for j,(label,value) in enumerate((("빵 매출",b.sales),("팁",b.tips),
                                     ("재료비",-b.cost),(f"폐기 {b.waste}개",-100*b.waste),("순이익",b.profit))):
        y = r+j+2
        bg = BOARD if j==4 else INK
        c.band(y,bg)
        c.text(c.w//2-17,y,label,TEXT,bg)
        c.text(c.w//2+4,y,f"{value:+11,}원",RED if value<0 else MINT,bg)
    r = min(r,c.h-18)
    if final:
        c.mid(r+8,f"단골 {g.fans} / {GOAL}명    축제단 팥 8개  "+("성공" if g.festival else "실패"),GOLD)
        for i,book in enumerate(g.books):
            c.mid(r+9+i,f"{i+1}일   단골 +{book.fans:2}명    순이익 {book.profit:8,}원   투자 {book.spent:6,}원",BLUE)
        c.band(r+14,GREEN)
        c.mid(r+14,f"점수 {g.score:,}점    최고 {g.best:,}점"+("   신기록!" if g.record else ""),TEXT,GREEN)
        c.mid(min(r+16,c.h-2),"기록 파일 저장 실패" if g.save_failed else "누적 순이익 + 단골당 500점 + 동네 명물 10,000점",BLUE)
        controls = "SPACE / R 재도전"
    else:
        c.mid(r+8,f"내일은 {DAYS[g.day]}    /    하루 한 가지 투자    /    잔액 {g.cash:,}원",GOLD)
        for i,(name,cost,desc) in enumerate(SHOP):
            y = r+10+i
            status = "보유" if i in g.gear else f"{cost:,}원"
            fg = MINT if i in g.gear else BLUE if cost>g.cash or b.spent else TEXT
            c.text(c.w//2-28,y,f"[{i+1}] {name}",fg)
            c.text(c.w//2-9,y,status,fg)
            c.text(c.w//2+2,y,desc,fg)
        c.mid(r+14,g.toast[0],RED if g.toast[1]<0 else MINT)
        c.mid(min(r+16,c.h-2),("슈크림 주문 시작!  F로 속 바꾸기","짧은 대기 줄에 대비해 미리 굽기","마감 14초 전 축제단 팥 8개 준비")[g.day-1],GOLD)
        controls = "1~3 투자   SPACE 다음 날 / 저축"
    if g.demo:
        controls = "자동 데모    SPACE 직접 하기"
    c.mid(c.h-1,controls+"    P 일시정지    Q 종료")


def draw(g,w,h):
    c = Canvas(w,h)
    if g.winter and g.mode!="open":
        winter_receipt(c,g)
    elif g.mode in ("ready","open"):
        counter(c,g)
    else:
        receipt(c,g)
    if g.paused:
        y = h//2-3
        c.type = {k:v for k,v in c.type.items() if not y <= k[1]<y+7}
        c.band(y,BOARD,7)
        c.mid(y+1,"* 일시정지 *",GOLD,BOARD)
        c.mid(y+3,g.target+" / "+g.effect+" / "+PLANS[g.plan] if g.winter else "4일 안에 단골 32명 + 축제단 주문 성공",TEXT,BOARD)
        c.mid(y+5,"P 계속하기    Q 종료",MINT,BOARD)
    if g.winter and g.save_failed:
        c.band(1,WINE)
        c.mid(1,"겨울 저장 실패! 폴더 쓰기 권한을 확인하세요",TEXT,WINE)
    return c


def winter_receipt(c,g):
    r = c.h-17
    alley(c,2*r,g.clock,g.fans,True)
    for i in range(min(g.stamps+1,c.w//13)):
        person(c,7+13*i,2*r,i%7,g.clock,1,tiny=r<10)
    header(c,g)
    b = g.book
    task,got,goal = g.task
    award = "+3,000원 지급" if got>=goal and g.mode!="retry" else "보상 없음"
    c.band(r,WOOD)
    c.mid(r,f"{g.day}일 정산   /   {CLIENTS[g.week]} 의뢰 {task} {got}/{goal}   {award}   도장 {g.stamps}",GOLD,WOOD)
    c.mid(r+1,f"판매 {b.sold}   폐기 {b.waste}   이탈 {b.missed}   단골 +{b.fans}   예약 "+("성공" if g.festival else "실패"),BLUE)
    c.mid(r+2,f"매출 {b.sales:,} + 팁 {b.tips:,} - 재료·폐기 {b.cost+b.waste*100:,} = {b.profit:,}원")
    if g.mode=="retry":
        c.mid(r+5,"오늘 목표 미달  /  "+g.target,RED)
        c.mid(r+8,"오늘 손익을 되돌리고 같은 주문으로 다시 시작합니다.")
        c.mid(r+10,"다음 주문을 미리 구워요. 예약은 신선한 빵만 받아요.",GOLD)
        keys = "R 또는 SPACE 오늘 재도전"
    elif g.mode=="result":
        c.mid(r+4,"* 시장 대축제 완판! 겨울 골목의 명물 *",GOLD)
        for j,name in enumerate(DISTRICTS):
            week = g.books[j*5:j*5+5]
            c.mid(r+6+j,f"{name}   단골 {sum(x.fans for x in week)}명    순이익 {sum(x.profit for x in week):,}원",BLUE)
        c.mid(r+12,f"도장 {g.stamps}/20   판매 {sum(x.sold for x in g.books)}개   겨울 점수 {g.score:,}점",MINT)
        keys = "SPACE 시작 화면"
    else:
        next_day = g.day+1
        place = "시장 대축제" if next_day==20 else DISTRICTS[g.day//5]
        sky = SKY[g.day]
        effect = "방풍막 가동" if sky in (1,2) and 8 in g.gear else EFFECT[sky]
        c.mid(r+4,f"내일 {place}   {WEATHER[sky]} / {effect}   목표 단골 {daily_goal(next_day)}명",GOLD)
        hint = ("F로 팥과 슈크림 전환" if next_day==2 else
                "마지막 21초! 팥 5 + 슈 5 예약 필수" if next_day==20 else
                ("기사님 팥 예약", "합창부 혼합 예약 / 학원 급행 6초", "혼합 주문은 두 맛 모두 준비", "급행과 혼합 주문 동시 등장")[g.day//5])
        c.mid(r+5,hint,MINT)
        if not b.spent:
            for j,i in enumerate(g.offers):
                name,cost,desc = ITEMS[i]
                c.text(c.w//2-30,r+7+j,f"[{j+1}] {name}",TEXT)
                c.text(c.w//2-11,r+7+j,f"{cost:6,}원    {desc}",BLUE if cost>g.cash else GOLD)
        if not g.offers or b.spent:
            c.mid(r+8,"오늘 투자 완료" if b.spent else "판매 중인 품목 모두 보유",MINT)
        c.mid(r+11,g.toast[0],RED if g.toast[1]<0 else BLUE)
        if g.day>=5:
            c.mid(r+12,"내일 운영   [A] 기본   [S] 센 불   [D] 대기석",BLUE)
            c.mid(r+13,"선택 중  "+PLANS[g.plan],MINT)
        c.mid(r+14,"20일째 시장 대축제까지   /   매일 단골 목표 달성 + 마지막 예약 성공",GOLD)
        keys = ("숫자 투자   " if g.offers and not b.spent else "")+"SPACE 다음 날"
    c.mid(c.h-1,keys+"    P 멈춤    Q 저장 종료")
