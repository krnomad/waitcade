"""Twenty trading nights. A save is a seed and timed player inputs."""
import json
import os
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

from club import Club, Party, seat_name

STAGES = ('동네 교류전','지역 예선','준결승','지역 리그 결승')
DEMAND = ('월 단골의 날','화 듀오전','수 신작 체험','목 라면 축제','금 리그')
MIX = ((1,1,1,2,1,0),(2,1,2,2,1,3),(0,1,0,2,0,1),(1,2,1,3,1,1),(1,2,0,3,1,2))
PLANS = ('표준 요금','속성석 · 이용 -2초 / 1인 -300원','야간팩 · 이용 +2초 / 1인 +500원')
SAVE_DIR = Path(os.environ.get('PCBANG_SAVE_DIR',Path(__file__).parent))


class Season(Club):
    closing = 600
    season = True

    def __init__(self,seed):
        self.seed = seed
        self.plan = 0
        self.contract = self.pending = False
        self.staff = self.kitchen = False
        self.fans = self.bonus = self.stars = 0
        self.events = []
        self.path = None
        super().__init__(seed)

    def open(self):
        self.checkpoint = len(self.events)
        self.contract,self.pending = self.pending,False
        self.week, self.weekday = divmod(self.day,5)
        self.booked = self.loan = False
        self.matches = self.groups = self.vip = 0
        self.broadcasts = []
        if self.weekday==4 and self.week and self.capacity==4:
            self.loan = True
            self.capacity = 7
        super().open()
        self.wait_start = True
        if self.loan:
            self.bill.rent += 9000

    def schedule(self):
        rng = Random(self.seed+7919*self.day)
        d,w = self.weekday,self.week
        self.required = 0
        interval = (20,17,16,13)[w]
        for j,at in enumerate(range(0,586,interval)):
            n = MIX[d][(j+self.day)%6] if j else 1
            if self.day==1 and j<4:
                n = (1,1,2,1)[j]
            kind = '친구' if n>=2 else '고사양' if not n and self.premium else '단골'
            stay = rng.randint(6,9)+w+(2 if n>=2 else 0)
            stay += (0,-2,2)[self.plan]
            cups = int(d==3 or j==0 or rng.randrange(4)!=0)
            self.future.append(Party(at,kind,n or 1,stay*10,
                                     80-10*min(w,2)+30*self.staff,cups,rng.randrange(6)))
        bookings = []
        if d==4:
            bookings = [(45,6 if w else 3)]
            if w>=2:
                bookings.insert(0,(17,3 if w==2 else 6))
            self.required = len(bookings)
        elif w or d:
            bookings = [(27,3)]
            if w>=2:
                bookings = [(17,3),(41,3)]
        for at,n in bookings:
            self.future.append(Party(at*10,'대회',n,100,80-10*w+20*self.staff,0,3))
        self.future.sort(key=lambda p:p.at)

    @property
    def goal(self):
        if self.required:
            return STAGES[self.week],self.matches,self.required
        name,value,target = (('방문 인원',self.bill.people,12+5*self.week),
                ('친구 팀',self.groups,4+2*self.week),
                ('★ 손님',self.vip,3+2*self.week) if self.premium else
                ('방문 인원',self.bill.people,16+3*self.week),
                ('라면 배달',self.bill.food//self.cup,10+2*self.week))[self.weekday]
        return name,value,target+(5,2,2,3)[self.weekday]*self.contract

    @property
    def offer(self):
        return self.mode=='shop' and self.day>=10 and self.day%5!=4

    @property
    def cup(self):
        return 1400 if self.kitchen else 800

    @property
    def reward(self):
        return 25000 if self.required else 40000 if self.contract else 10000

    def fee(self,p,ids):
        extra = 0 if p.kind=='대회' else (0,-300,500)[self.plan]
        return super().fee(p,ids)+extra*p.count

    def serve(self):
        count = len(self.orders)
        super().serve()
        if count and self.kitchen:
            self.bill.food += count*600
            self.say(f'특제 라면 {count}개 +{count*self.cup:,}원',14)

    def admit(self):
        p = self.selected
        if not self.preview:
            return super().admit()
        super().admit()
        self.groups += p.kind=='친구'
        self.vip += p.kind=='고사양'
        if p.kind=='대회':
            self.matches += 1
            self.booked = self.matches==self.required
            self.say(f'예약 {p.count}인 성공!  +{self.fee(p,self.visits[-1].seats):,}원',28)

    def upgrades(self):
        items = []
        if self.capacity==4:
            items.append(('B열 3석',46000,'영구 증설 · 금요일 임대료 절약','row'))
        elif self.capacity==7:
            items.append(('B4 증설',52000,'양쪽 줄에서 3+1 배치 가능','row'))
        for i in (3,4,0,7,2,5,1,6):
            if i<self.capacity and i not in self.premium:
                items.append((seat_name(i)+' 고사양',48000+26000*len(self.premium),
                              '★ 손님 유치 · 매번 +500원',i))
                break
        if not self.staff:
            items.append(('안내 직원',64000,'일반 대기 +3초 · 예약 +2초','staff'))
        if not self.kitchen:
            items.append(('특제 주방',58000,'라면 한 컵 800 → 1,400원','kitchen'))
        if not self.auto:
            items.append(('배달 직원',82000,'모든 라면 주문 즉시 배달','auto'))
        return items+[('응원석 후원',20000,'팬 +15 · 여러 번 후원 가능','fan'),
                      ('다음 날 영업',0,'잔액 이월 · 매일 시작 전 자동 저장','next')]

    def buy(self):
        name,cost,_,key = self.upgrades()[self.choice]
        if key not in ('staff','kitchen','fan') or cost>self.cash:
            return super().buy()
        self.cash -= cost
        self.spent += cost
        if key=='fan':
            self.fans += 15
        else:
            setattr(self,key,True)
        self.choice = len(self.upgrades())-1
        self.say(name+' 완료')

    def tick(self):
        super().tick()
        if self.mode=='play' and self.required and not self.paused:
            remaining = sum(p.kind=='대회' for p in self.queue+self.future)
            if self.matches+remaining<self.required:
                self.mode = 'retry'

    def close(self):
        if self.loan:
            self.capacity = 4
        name,value,target = self.goal
        if self.required and value<target:
            self.mode = 'retry'
            return
        self.award = self.reward if value>=target else 0
        self.stars += bool(self.award)
        self.bonus += self.award
        self.cash += self.award
        self.fans += self.matches*5 + self.bill.people
        self.cash += self.bill.profit
        self.history.append(self.bill)
        self.mode = 'result' if self.day==20 else 'shop'
        if self.mode=='result':
            self.final_fans = max(0,self.cash//20000)*10
            self.fans += self.final_fans
        self.choice = len(self.upgrades())-1
        self.age = 0
        self.note = ''

    @property
    def audience(self):
        if self.week!=3 or self.mode!='play' or self.t//100 in self.broadcasts:
            return 0
        return max((v.party.count for v in self.visits),default=0)*2

    def key(self,k):
        if k=='p' or self.paused:
            return super().key(k)
        if self.mode=='retry':
            if k=='r':
                restored = replay(self.seed,self.events[:self.checkpoint],0)
                restored.path = self.path
                self.__dict__.update(vars(restored))
            return
        if k=='b' and self.audience:
            self.events.append((self.day,self.t,k))
            self.say(f'생중계! 응원 팬 +{self.audience}명',18)
            self.fans += self.audience
            self.broadcasts.append(self.t//100)
            return
        if k=='f' and self.offer:
            if self.pending or self.cash>=15000:
                self.events.append((self.day,self.t,k))
                self.pending = not self.pending
                cost = 15000 if self.pending else -15000
                self.cash -= cost
                self.spent += cost
            else:
                self.say('스폰서 계약금 15,000원 부족')
            return
        if self.mode in ('play','shop') and k in ('up','down','left','right','enter','s'):
            self.events.append((self.day,self.t,k))
            if self.mode=='shop' and self.day>=5 and k in ('left','right'):
                self.plan = (self.plan+(1 if k=='right' else -1))%3
            else:
                super().key(k)


def replay(seed,events,end):
    g = Season(seed)
    for day,t,k in events:
        if day!=g.day or not g.t<=t<=g.closing or g.wait_start and t:
            raise ValueError('invalid clock')
        for _ in range(t-g.t):
            g.tick()
        g.key(k)
    if not g.t<=end<=g.closing or g.wait_start and end:
        raise ValueError('invalid endpoint')
    for _ in range(end-g.t):
        g.tick()
    return g


def save(g):
    tmp = None
    try:
        with NamedTemporaryFile('w',dir=SAVE_DIR,delete=False) as f:
            tmp = Path(f.name)
            json.dump([1,g.seed,g.events,g.t],f)
        if g.path is None:
            g.path = tmp.with_name('.league-'+tmp.name+'.json')
        tmp.replace(g.path)
        return True
    except OSError:
        if tmp:
            tmp.unlink(missing_ok=True)
        return False


def resume():
    files = sorted(SAVE_DIR.glob('.league-*.json'),key=lambda p:p.stat().st_mtime_ns,reverse=True)
    if not files:
        raise ValueError('no save')
    version,seed,events,end = json.loads(files[0].read_text())
    if version!=1:
        raise ValueError('unknown version')
    g = replay(seed,events,end)
    g.path = files[0]
    g.paused = g.mode=='play' and not g.wait_start
    return g
