"""별밤 PC방. One simulation tick is 100 ms. All prices are integer won."""
from dataclasses import dataclass
from random import Random

CLOSE = 520
CUP = 800
BOOK = 390
PRICES = {"단골": 1200, "친구": 1800, "고사양": 3200, "대회": 3000}
DAYS = ("첫 영업", "방과 후 리그", "신작 출시", "동네 대회")
# Arrival, number of people (0 = enthusiast if premium is available),
# play time, patience. The last slot has enough time for the full final.
WAVES = (
    [(0,1,14,12),(3,1,16,9),(6,3,14,7),(12,1,11,8),(16,2,11,9),
     (21,1,11,8),(24,3,12,9),(29,1,10,8),(33,2,11,8),(38,1,9,8),
     (41,2,9,7),(45,1,7,6)],
    [(0,2,12,9),(2,1,12,8),(5,3,13,8),(9,0,10,8),(12,2,13,9),
     (16,3,13,8),(19,1,10,8),(22,2,12,8),(25,0,12,8),(28,3,12,8),
     (32,1,10,9),(35,2,11,8),(39,3,10,8),(43,1,9,8),(46,1,6,5)],
    [(0,0,11,9),(2,1,11,8),(5,0,10,8),(8,2,12,9),(11,3,12,8),
     (14,0,10,8),(17,1,12,8),(20,0,12,8),(23,2,11,8),(26,0,10,8),
     (29,3,12,8),(32,1,11,8),(35,0,11,8),(38,2,11,8),(41,1,9,8),
     (44,0,8,7),(47,1,5,4)],
    [(0,3,12,10),(2,0,11,9),(5,2,12,9),(9,1,12,8),(12,3,14,8),
     (15,0,11,8),(18,2,13,8),(21,1,11,8),(24,3,13,8),(27,0,12,8),
     (30,2,18,8),(33,1,16,8),(36,3,14,8),(39,6,13,7)]
)


def seconds(ticks):
    return max(0, (ticks+9)//10)


def seat_name(i):
    return "AB"[i//4] + str(i%4+1)


def seat_range(ids):
    if len(ids) == 6:
        return seat_range(ids[:3]) + " " + seat_range(ids[3:])
    return seat_name(ids[0]) + ("~"+str(ids[-1]%4+1) if len(ids)>1 else "")


@dataclass(frozen=True)
class Party:
    at: int
    kind: str
    count: int
    stay: int
    limit: int
    order: int
    style: int

    @property
    def deadline(self):
        return self.at+self.limit


@dataclass
class Visit:
    party: Party
    seats: tuple
    start: int
    end: int
    served: bool = False

    def hungry(self, t):
        return (not self.served and self.party.order and self.start+25 <= t < self.end)


@dataclass
class Ledger:
    fees: int = 0
    food: int = 0
    power: int = 0
    rent: int = 0
    people: int = 0
    lost: int = 0

    @property
    def profit(self):
        return self.fees + self.food - self.power - self.rent


class Club:
    closing = CLOSE
    season = False

    def __init__(self, seed=13):
        self.rng = Random(seed)
        self.day = 0
        self.history = []
        self.cash = self.spent = 0
        self.capacity = 4
        self.premium = []
        self.auto = self.booked = self.paused = False
        self.open()

    def open(self):
        self.day += 1
        self.mode = 'play'
        self.t = self.age = 0
        self.wait_start = self.day == 1
        self.visits = []
        self.queue = []
        self.choice = self.place = 0
        self.note = ''
        self.until = 0
        self.bill = Ledger(rent=2000+500*self.capacity)
        self.future = []
        self.schedule()
        self.arrive()

    def schedule(self):
        for j,(at,n,stay,patience) in enumerate(WAVES[self.day-1]):
            kind = ('대회' if n==6 else '친구' if n>=2 else
                    '고사양' if n==0 and self.premium else '단골')
            if self.day==1 and j < 3 or n==6:
                delta = 0
            else:
                delta = self.rng.choice([-1,0,1])
            cups = 0 if n==6 else (1 if j==0 else self.rng.choice([0,1,1]))
            self.future.append(Party(at*10,kind,n or 1,10*min(52-at,stay+delta),
                                     patience*10,cups,self.rng.randrange(6)))

    def arrive(self):
        while self.future and self.future[0].at <= self.t:
            p = self.future.pop(0)
            if p.kind == '대회':
                if p.count==6 and self.capacity < 7:
                    self.say('B열 미설치 · 대회 예약 무산', 120)
                    self.bill.lost += p.count
                    continue
                self.queue.insert(0,p)
                self.choice = self.place = 0
            else:
                self.queue.append(p)

    @property
    def selected(self):
        return self.queue[self.choice] if self.queue else None

    @property
    def occupied(self):
        return {i:v for v in self.visits for i in v.seats}

    def options(self,p,busy=None):
        if not p:
            return []
        if busy is None:
            busy = self.occupied
        n = min(3,p.count)
        def runs(row):
            return [tuple(range(i,i+n)) for i in range(row,min(row+4,self.capacity)-n+1)
                    if all(k not in busy for k in range(i,i+n))
                    and (p.kind != '고사양' or i in self.premium)]
        a,b = runs(0),runs(4)
        return [i+j for i in a for j in b] if p.count==6 else a+b

    @property
    def preview(self):
        opts = self.options(self.selected)
        return opts[self.place%len(opts)] if opts else ()

    def at_risk(self):
        """Would this choice alone block an announced team until it leaves?"""
        p,ids = self.selected,self.preview
        if not ids or p.kind=="대회":
            return None
        upcoming = next((q for q in self.future if q.count>1),None)
        for q in sorted(self.queue+self.future,key=lambda q: q.kind!='대회'):
            if q==p or q.count<2:
                continue
            if q.at>self.t and q!=upcoming and q.kind!='대회':
                continue
            due = min(q.at if self.season and q.kind=="대회" else q.deadline,self.closing)
            if self.t+p.stay < due:
                continue
            busy = {i for i,v in self.occupied.items() if v.end>=due}
            if self.options(q,busy) and not self.options(q,busy.union(ids)):
                return q
        return None

    def fee(self,p,ids):
        return PRICES[p.kind]*p.count + 500*sum(i in self.premium for i in ids)

    def say(self,msg,duration=24):
        self.note = msg
        self.until = self.age+duration

    def admit(self):
        p, ids = self.selected, self.preview
        if not ids:
            if p:
                self.say("빈 " + {"대회":"A·B열 각 3연석" if p.count==6 else "3연석", "고사양":"고사양석"}.get(
                    p.kind, f"{p.count}연석" if p.count>1 else "좌석") + " 필요 · ↑↓ 다른 손님 선택",14)
            return
        self.wait_start = False
        self.queue.pop(self.choice)
        self.choice = self.place = 0
        self.bill.fees += self.fee(p,ids)
        self.bill.power += 150*p.count + 100*sum(i in self.premium for i in ids)
        self.bill.people += p.count
        self.visits.append(Visit(p,ids,self.t,min(self.closing,self.t+p.stay)))
        self.say(f"{seat_range(ids)}  {p.kind} {p.count}인 착석  +{self.fee(p,ids):,}원")
        if p.count==6:
            self.booked = True
            self.say("★ 동네 대회 개막!   양 팀 6명 착석 · 예약 성공",150)

    @property
    def orders(self):
        return [v for v in self.visits if v.hungry(self.t)]

    def serve(self):
        orders = self.orders
        for v in orders:
            v.served = True
        if orders:
            self.bill.food += CUP*len(orders)
            if not self.auto:
                self.say(f"컵라면 {len(orders)}개 배달  +{CUP*len(orders):,}원",16)

    def upgrades(self):
        items = []
        if self.capacity == 4:
            items.append(('B열 3석 증설',19000,'대회 필수 · 총 7석', 'row'))
        elif self.capacity == 7:
            items.append(('B4 좌석 증설',7500,'총 8석 · B열 연석 선택 증가','row'))
        for i in (3,4,0,7):
            if i < self.capacity and i not in self.premium:
                items.append((seat_name(i)+' 고사양 PC',10500+5500*len(self.premium),'전용 손님 유치 · 착석마다 +500원', i))
                break
        if not self.auto:
            items.append(('라면 자동화',6200,'주문 즉시 배달 · 한 컵 800원','auto'))
        return items + [('다음 날 영업',0,'남은 돈은 이월됩니다','next')]

    def buy(self):
        name,cost,desc,key = self.upgrades()[self.choice]
        if key=='next':
            self.open()
            return
        if cost>self.cash:
            self.say(f"{cost-self.cash:,}원 부족 · 다른 투자나 다음 날 영업 선택")
            return
        self.cash -= cost
        self.spent += cost
        if key=='row':
            self.capacity = 7 if self.capacity==4 else 8
        elif key=='auto':
            self.auto = True
        else:
            self.premium.append(key)
        self.choice = len(self.upgrades())-1
        self.say(name+" 완료!   추가 투자 또는 다음 날 영업")

    def close(self):
        self.cash += self.bill.profit
        self.history.append(self.bill)
        self.mode = 'result' if self.day==4 else 'shop'
        self.choice = len(self.upgrades())-1
        self.age = 0
        self.note = ''

    @property
    def total(self):
        return sum(b.profit for b in self.history)

    def key(self,k):
        if k=='p':
            self.paused = not self.paused
        elif self.paused:
            return
        elif self.mode=='shop':
            if k in ('up','down'):
                self.choice = (self.choice+(1 if k=='down' else -1))%len(self.upgrades())
            elif k=='enter':
                self.buy()
        elif self.mode=='play':
            if k=='enter':
                self.admit()
            elif k=='s':
                self.serve()
            elif k in ('up','down') and self.queue:
                self.choice = (self.choice+(1 if k=='down' else -1))%len(self.queue)
                self.place = 0
            elif k in ('left','right') and self.preview:
                self.place = (self.place+(1 if k=='right' else -1))%len(self.options(self.selected))

    def tick(self):
        if self.paused:
            return
        self.age += 1
        if self.mode!='play' or self.wait_start:
            return
        self.t += 1
        selected, old = self.selected,self.preview
        self.visits = [v for v in self.visits if v.end>self.t]
        for p in self.queue[:]:
            if p.deadline<=self.t or self.t==self.closing:
                self.queue.remove(p)
                self.bill.lost += p.count
                self.say('대회 예약 만료' if p.count==6 else f'{p.kind} {p.count}인 대기 포기',14)
        if selected in self.queue:
            self.choice = self.queue.index(selected)
            self.place = self.options(selected).index(old) if old else 0
        else:
            self.choice = self.place = 0
        self.arrive()
        if self.auto:
            self.serve()
        if self.t==self.closing:
            self.close()
