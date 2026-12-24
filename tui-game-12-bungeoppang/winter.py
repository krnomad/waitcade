"""Twenty trading days. Each day's orders depend only on the run seed and day."""
from dataclasses import asdict
import json
import random
from stall import Game, Order, Ledger, Cake, SHOP

DISTRICTS = ("강변 정류장", "학교 앞", "스케이트장", "겨울 시장")
CLIENTS = ("버스 기사", "합창부", "빙상부", "상인회")
WEATHER = ("맑음", "한파", "강풍", "함박눈")
EFFECT = ("기본 화력", "신선 -1초", "타기 0.5초 빨라짐", "손님 대기 +2초")
# Days within each district change the mix and the rush pattern.
SKY = (0,0,3,1,0, 3,1,2,0,3, 1,2,3,1,2, 3,2,1,2,3)
ITEMS = SHOP + (
    ("통팥 비법", 36000, "신선한 팥 +150원"),
    ("우유 크림", 44000, "신선한 슈 +180원"),
    ("동판 코팅", 63000, "바삭 구간 0.4초 연장"),
    ("예약 포장", 57000, "예약 한 개당 +400원"),
    ("화력 증설", 92000, "면당 0.25초 단축"),
    ("방풍막", 72000, "한파와 강풍 차단"),
    ("급행 봉투", 99000, "빠른 판매 +300원"),
    ("눈꽃 설탕", 124000, "바삭한 빵 +250원"),
)
UNLOCK = (2,2,2,3,5,6,8,10,11,14,16)
PLANS = ("기본", "바삭 팁 +250원 / 타기 -0.5초", "대기 +2초 / 급행 팁 없음")
TASKS = ("단골", "바삭", "급행", "판매", "예약")


def daily_goal(day):
    return 3+(day-1)//5+(day%5 == 0)


def counts(o):
    pair = (o.need-o.other, o.other)
    return pair[::-1] if o.flavor else pair


def label(o):
    a,b = counts(o)
    return ("예약 " if o.group else "") + (f"팥{a} 슈{b}" if a and b else
                                         f"팥 {a}개" if a else f"슈 {b}개")


class Winter(Game):
    winter = True
    duration = 60

    def __init__(self, seed=None, best=0):
        self.plan = 0
        self.stamps = 0
        super().__init__(seed if seed is not None else random.randrange(2**48), False, best)
        self.mode = "open"

    @property
    def week(self):
        return (self.day-1)//5

    @property
    def district(self):
        return "시장 대축제" if self.day == 20 else DISTRICTS[self.week]

    @property
    def weather(self):
        return SKY[self.day-1]

    @property
    def quota(self):
        return daily_goal(self.day)

    @property
    def target(self):
        return f"단골 {self.book.fans}/{self.quota}" + (" + 예약 필수" if self.day==20 else "")

    @property
    def task(self):
        b = self.book
        j = (self.day-1)%5
        return TASKS[j], (b.fans,b.crisp,b.quick,b.sold,int(self.festival))[j], (
            9+self.week,10+2*self.week,4+self.week,20+3*self.week,1)[j]

    @property
    def won(self):
        return self.day == 20 and self.festival and self.book.fans >= self.quota

    @property
    def shelf(self):
        fresh, expire = super().shelf
        return fresh-int(self.weather==1 and 8 not in self.gear), expire

    def limits(self, cake):
        if cake.first:
            return super().limits(cake)
        cut = .25 if 7 in self.gear else 0
        wind = .5 if self.weather==2 and 8 not in self.gear else 0
        return (1.55-cut,1.85-cut,2.65-cut+.4*(5 in self.gear),
                3.65+1.6*(1 in self.gear)-wind-.5*(self.plan==1))

    def orders(self):
        rng = random.Random(self.seed*31+self.day)
        w = self.week
        self.festival = False
        # Leave a dedicated stretch for the reservation, then reopen the line.
        at = 39 if self.day==20 else (36,24,33,18)[w] + (self.day%3)*3
        size = 10 if self.day==20 else 3+w+int(self.day%5==0)
        self.booking = Order(at, min(60,at+11+w*2), 0, size, 6, True,
                             other=size//2 if w else 0)
        if self.day == 20:
            self.booking.end = 60
        orders = [Order(**asdict(self.booking))]
        for i,t in enumerate(range(0,55,3)):
            if at-3 <= t < at+(12 if self.day==20 else 3+3*(w>=2)):
                continue
            f = int(self.day>1 and rng.random() < (.25,.77,.45,.5)[w])
            qty = rng.choice(((1,1,2),(1,2,2),(2,2,3),(1,2,3))[w])
            wait = (10,8,9,8)[w]+2*(self.weather==3)
            if not i:
                qty = 1
            elif w==1 and i%4==2:
                t -= 1
                wait = 6
            elif w==3 and i%3==1:
                wait = 6
                qty = 2
            mixed = int(w>=2 and qty>1 and (i+self.day)%(3 if w==2 else 2)==0)
            wait += 2*(self.plan==2)
            orders.append(Order(t,min(t+wait,60),f,qty,(i+self.day)%6,other=mixed))
        return sorted(orders,key=lambda o:o.at)

    def opening(self):
        self.say("팥 하나! [1] 붓기 > *에 [1] 뒤집기 > *에 [1] 꺼내기" if self.day==1
                 else self.district+"  "+WEATHER[self.weather]+"  "+self.effect)

    @property
    def effect(self):
        return "방풍막 가동" if 8 in self.gear and self.weather in (1,2) else EFFECT[self.weather]

    def bonus(self, order, cake, quick, star, bad):
        if bad:
            return 0
        return (250*(star and self.plan==1)-100*(quick and self.plan==2)
                +(150,180)[cake.flavor]*(3+cake.flavor in self.gear)
                +400*(order.group and 6 in self.gear)
                +300*(quick and self.plan!=2 and 9 in self.gear)+250*(star and 10 in self.gear))

    def delivered(self):
        self.festival = True
        return "시장 대축제 열 개 완판!" if self.day==20 else CLIENTS[self.week]+" 예약 완료!"

    def settle(self):
        if self.book.fans < self.quota or (self.day==20 and not self.festival):
            self.mode = "retry"
            return
        _, actual, goal = self.task
        if actual >= goal:
            self.stamps += 1
            self.book.tips += 3000
        self.mode = "result" if self.day==20 else "shop"
        self.say("투자는 하루 한 번, SPACE로 저축 가능" if self.offers else "내일 주문에 대비하세요")

    @property
    def offers(self):
        available = [i for i,d in enumerate(UNLOCK) if self.day+1>=d and i not in self.gear]
        return available[:2]+available[2:][-2:]

    def key(self,key):
        if key in ("p","q") or self.paused:
            super().key(key)
        elif self.mode=="retry":
            if key in ("r"," "):
                self.books.pop()
                self.start_day()
        elif self.mode=="shop":
            if key==" ":
                self.start_day()
            elif self.day>=5 and key in "asd":
                self.plan = "asd".index(key)
            elif key in "1234" and int(key)<=len(self.offers) and not self.book.spent:
                i = self.offers[int(key)-1]
                name,price,_ = ITEMS[i]
                if self.cash>=price:
                    self.book.spent = price
                    self.gear.add(i)
                    self.say(name+" 구입 완료!")
                else:
                    self.say("잔액 부족! SPACE로 저축", -1)
        elif self.mode=="open":
            super().key(key)


def save(g,path):
    data = dict(version=1,plan=g.plan,seed=g.seed,mode=g.mode,t=g.t,gear=sorted(g.gear),
                books=[asdict(b) for b in g.books], stamps=g.stamps,
                flavor=g.flavor,festival=g.festival,
                queue=[asdict(o) for o in g.queue], future=[asdict(o) for o in g.future],
                stock=[asdict(c) for c in g.stock],pans=[asdict(c) if c else None for c in g.pans])
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data),encoding="utf8")
    tmp.replace(path)


def restore(path,best=0):
    d = json.loads(path.read_text(encoding="utf8"))
    if d["version"]!=1 or not 1<=len(d["books"])<=20 or d["mode"] not in ("shop","open","retry","result"):
        raise ValueError("지원하지 않는 저장")
    g = Winter(d["seed"],best)
    g.books = [Ledger(**b) for b in d["books"]]
    g.book = g.books[-1]
    g.gear = set(d["gear"])
    g.plan = d["plan"]
    g.orders()
    g.mode,g.t,g.stamps,g.flavor,g.festival = (d[k] for k in ("mode","t","stamps","flavor","festival"))
    g.clock = g.t
    g.future = [Order(**o) for o in d["future"]]
    g.queue = [Order(**o) for o in d["queue"]]
    g.stock = [Cake(**c) for c in d["stock"]]
    g.pans = [Cake(**c) if c else None for c in d["pans"]]
    g.say("이어하기  /  "+g.district)
    g.paused = g.mode=="open"
    return g
