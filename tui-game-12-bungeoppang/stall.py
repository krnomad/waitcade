"""Winter stall. All times are in game seconds. No terminal dependencies."""
import random
from dataclasses import dataclass

DURATION = 48
GOAL = 32
FILL = ("팥", "슈크림")
PRICE = (800, 1000)
COST = (250, 350)
DAYS = ("퇴근길", "학원 끝", "첫눈 특수", "눈꽃 축제")
SHOP = (
    ("무쇠 틀", 6400, "4번 틀 추가"),
    ("온도 조절기", 5000, "타기까지 1.6초 추가"),
    ("보온함", 4200, "신선 9초 / 폐기 15초"),
)
# Arrival, maximum waiting time. The final train of customers leaves
# the griddle free for the festival. Simultaneous orders stay in FIFO order.
TIMES = ((0, 6, 11, 13, 19, 25, 27, 33, 39),
         (0, 4, 6, 11, 15, 16, 22, 26, 28, 34, 38),
         (0, 4, 9, 10, 16, 20, 21, 26, 31, 32, 38),
         (0, 3, 7, 10, 14, 16, 21, 24, 34))


@dataclass
class Order:
    at: int
    end: int
    flavor: int
    qty: int
    face: int
    group: bool = False
    given: int = 0
    good: bool = True
    other: int = 0  # remaining cakes of the opposite flavor

    @property
    def need(self):
        return self.qty-self.given


def schedule(day, rng):
    orders = []
    for i, at in enumerate(TIMES[day-1]):
        group = day == 4 and at == 34
        flavor = int(rng.random() < (0, .72, .45, .5)[day-1])
        qty = rng.choice(((1, 1, 2, 2), (1, 1, 1, 2), (2, 2, 3), (1, 2, 2))[day-1])
        if i == 0:
            flavor, qty = (1 if day == 2 else 0), 1
        if group:
            flavor, qty = 0, 8
        wait = 14 if group or (day == 1 and i == 0) else 9 + (qty >= 2)
        if day == 3 and i in (3, 6, 9):
            wait = 6
        orders.append(Order(at, min(at+wait, DURATION), flavor, qty,
                            (i + day*3) % 7, group))
    return orders


@dataclass
class Ledger:
    cost: int = 0
    sales: int = 0
    tips: int = 0
    waste: int = 0
    baked: int = 0
    sold: int = 0
    crisp: int = 0
    quick: int = 0
    poor: int = 0
    stale: int = 0
    served: int = 0
    missed: int = 0
    fans: int = 0
    spent: int = 0

    @property
    def profit(self):
        return self.sales + self.tips - self.cost - self.waste*100


@dataclass
class Cake:
    flavor: int
    since: float
    first: bool
    side: int = 0
    quality: int = 2       # 2 crisp, 1 normal, 0 underdone


class Game:
    winter = False
    duration = DURATION

    def __init__(self, seed=None, demo=False, best=0):
        self.seed, self.demo, self.best = seed, demo, best
        self.rng = random.Random(seed)
        self.clock = 0.
        self.paused = self.quit = self.record = self.save_failed = False
        self.books = []
        self.gear = set()
        self.festival = False
        self.start_day()
        if not demo:
            self.mode = "ready"

    @property
    def day(self):
        return len(self.books)

    @property
    def fans(self):
        return sum(b.fans for b in self.books)

    @property
    def cash(self):
        return sum(b.profit-b.spent for b in self.books)

    @property
    def won(self):
        return self.fans >= GOAL and self.festival

    @property
    def score(self):
        return max(0, sum(b.profit for b in self.books)+self.fans*500+10000*self.won)

    @property
    def shelf(self):
        return (9, 15) if 2 in self.gear else (4, 8)

    def start_day(self):
        self.mode = "open"
        self.t = self.rest = 0.
        self.book = Ledger()
        self.books.append(self.book)
        self.future = self.orders()
        self.queue = []
        self.faces = {}     # face -> (reaction, expiry)
        self.stock = []
        self.pans = [None]*(3+(0 in self.gear))
        self.flavor = self.future[0].flavor
        self.flight = None
        self.next_key = .45
        self.arrive()
        self.opening()

    def orders(self):
        return schedule(self.day, self.rng)

    def opening(self):
        self.say(("첫 손님은 팥 하나!  같은 숫자를 세 번 눌러요",
                  "새 메뉴 슈크림 개시!  F로 속을 바꿔요",
                  "첫눈엔 두세 개씩!  다음 주문을 미리 구워요",
                  "남은 14초에 축제단 팥 8개!  모두 잘 익혀 주세요")[self.day-1])

    def say(self, msg, mood=1):
        self.toast = msg, mood, self.clock+2.65

    def arrive(self):
        while self.future and self.future[0].at <= self.t:
            order = self.future.pop(0)
            self.queue.append(order)
            if order.group:
                self.say("예약 도착! 신선한 빵만 받아요" if self.winter else "축제단 도착!  팥 8개 전부 노릇하게!")
            self.assign()

    def limits(self, cake):
        # Ready, perfect start, perfect end, burnt.
        if cake.first:
            return .65, .85, 2.25, 5.
        return 1.55, 1.85, 2.65, 3.65+1.6*(1 in self.gear)

    def stage(self, cake):
        age = self.t-cake.since
        ready, low, high, burn = self.limits(cake)
        if age >= burn:
            return "burn"
        if age < ready:
            return "raw"
        if low <= age <= high:
            return "star"
        return "late" if age >= burn-.65 else "ok"

    def press(self, i):
        cake = self.pans[i]
        if cake is None:
            first = self.day == 1 and not self.book.baked
            self.pans[i] = Cake(self.flavor, self.t, first)
            self.book.baked += 1
            self.book.cost += COST[self.flavor]
            return
        state = self.stage(cake)
        if state == "burn":
            self.pans[i] = None
            self.book.waste += 1
            if self.queue:
                self.faces[self.queue[0].face] = (-1, self.t+1.35)
            self.say("까맣게 탔어요!  폐기 -100원", -1)
            return
        if self.t-cake.since < (.65 if cake.first else .32):
            return
        cake.quality = min(cake.quality, 2 if state == "star" else int(state != "raw"))
        cake.since = self.t
        if not cake.side:
            cake.side = 1
            if not cake.quality:
                self.say("너무 일찍 뒤집었어요!  설익음은 헐값에 팔려요", -1)
            return
        self.pans[i] = None
        self.stock.append(cake)
        self.flight = (i, self.t, cake.flavor)
        self.say(FILL[cake.flavor]+" 한 개 보온 중")
        self.assign()

    def assign(self):
        for order in self.queue[:]:
            for cake in self.stock[:]:
                f = cake.flavor
                if not (order.other if f != order.flavor else order.need-order.other):
                    continue
                self.stock.remove(cake)
                stale = self.t-cake.since >= self.shelf[0]
                poor = not cake.quality
                star = cake.quality == 2 and not stale
                if (poor or stale) and order.group:
                    self.book.waste += 1
                    self.say("예약은 갓 익힌 빵만!  다시 구워요" if self.winter else "축제단은 갓 익힌 빵만!  다시 구워요", -1)
                    self.faces[order.face] = (-1, self.t+1.35)
                    continue
                price = 100 if poor else PRICE[f]//2 if stale else PRICE[f]
                quick = not poor and not stale and self.t-order.at <= 1.5
                tip = 300*star + 100*quick
                tip += self.bonus(order, cake, quick, star, poor or stale)
                order.other -= int(f != order.flavor)
                order.given += 1
                order.good &= not (poor or stale)
                b = self.book
                b.sold += 1
                b.sales += price
                b.tips += tip
                b.crisp += star
                b.quick += quick
                b.poor += poor
                b.stale += stale
                tag = "설익음..." if poor else "식었어요" if stale else "바삭!" if star else "노릇!"
                mood = -1 if poor else 0 if stale else 2 if star else 1
                if tip:
                    tag += f" 팁 {tip}원"
                msg = f"{FILL[f]} {tag}  +{price+tip:,}원"
                if not order.need:
                    self.queue.remove(order)
                    b.served += 1
                    if order.good:
                        b.fans += 1
                        msg += "   단골 +1"
                        if order.group:
                            msg = self.delivered()
                    else:
                        msg += "   단골 실패"
                        mood = -1
                self.faces[order.face] = (mood, self.t+1.35)
                self.say(msg, mood)
                if not order.need:
                    break

    def bonus(self, order, cake, quick, star, bad):
        return 0

    def delivered(self):
        self.festival = True
        return "축제단 팥 8개 완판!  단체 주문 성공"

    def close(self):
        b = self.book
        b.waste += len(self.stock)+sum(c is not None for c in self.pans)
        self.stock.clear()
        self.pans = [None]*len(self.pans)
        self.rest = 0
        self.settle()

    def settle(self):
        self.mode = "shop" if self.day < 4 else "result"
        self.say("하루 한 가지 투자 가능  /  구입 즉시 적용")
        if self.mode == "result" and not self.demo and self.score > self.best:
            self.best = self.score
            self.record = True

    def key(self, key):
        if key == "q":
            self.quit = True
        elif key == "p":
            self.paused = not self.paused
        elif self.paused:
            return
        elif self.demo:
            if key == " ":
                self.__init__(self.seed, False, self.best)
        elif self.mode == "result":
            if key in (" ", "r"):
                self.__init__(self.seed, False, self.best)
        elif self.mode == "shop":
            if key == " ":
                self.start_day()
            elif key in "123":
                self.buy(int(key)-1)
        elif self.mode == "ready" and key == "v":
            self.__init__(self.seed, True, self.best)
        elif key == "f" and self.day > 1:
            self.flavor ^= 1
        elif key in "1234" and int(key) <= len(self.pans):
            self.mode = "open"
            self.press(int(key)-1)

    def buy(self, i):
        name, price, _ = SHOP[i]
        if i in self.gear or self.book.spent:
            self.say("이미 투자했어요.  SPACE로 다음 날 영업", -1)
        elif self.cash < price:
            self.say("잔액 부족!  저축하려면 SPACE", -1)
        else:
            self.gear.add(i)
            self.book.spent = price
            self.say(name+" 구입 완료!  SPACE로 다음 날 영업", 2)

    def step(self, dt):
        if self.paused:
            return
        # Visit arrivals and shelf deadlines in order even during fast playback.
        while dt > .25:
            self.step(.25)
            dt -= .25
        self.clock += dt
        if self.mode != "open":
            self.rest += dt
            if self.demo:
                if self.mode == "shop":
                    if self.rest >= 1 and not self.book.spent:
                        self.invest()
                    if self.rest >= 3:
                        self.start_day()
                elif self.rest >= 5:
                    self.__init__(self.seed, True, self.best)
            return
        self.t = min(self.duration, self.t+dt)
        for o in self.queue[:]:
            if self.t >= o.end:
                self.queue.remove(o)
                self.book.missed += 1
                self.faces[o.face] = (-1, self.t+1.3)
                flavor = "" if self.winter else FILL[o.flavor]+" "
                self.say(f"기다리다 떠났어요...  {flavor}{o.need}개 부족", -1)
        while self.stock and self.t-self.stock[0].since >= self.shelf[1]:
            self.stock.pop(0)
            self.book.waste += 1
            self.say("식은 빵 폐기  -100원", -1)
        self.arrive()
        if self.t >= self.duration:
            self.close()
        elif self.demo and self.t >= self.next_key:
            self.pilot()
            self.next_key = self.t+.14

    def invest(self):
        for i in (0, 2, 1):
            if i not in self.gear and self.cash >= SHOP[i][1]:
                self.buy(i)
                break

    def pilot(self, ahead=4.5, target=2.03):
        """One input at most. Reads only the queue and the displayed next order."""
        demand = self.queue[:]
        if self.future and self.future[0].at-self.t <= ahead:
            demand.append(self.future[0])
        for i, cake in enumerate(self.pans):
            if cake and (self.stage(cake) == "burn" or
                         self.t-cake.since >= (1.12 if cake.first else target)):
                self.press(i)
                return
        if None not in self.pans:
            return
        supply = [c.flavor for c in self.pans if c and self.stage(c) != "burn"]
        supply.extend(c.flavor for c in self.stock)
        for o in demand:
            if self.t+target*2 >= o.end:
                continue
            for _ in range(o.need):
                if o.flavor in supply:
                    supply.remove(o.flavor)
                elif self.flavor != o.flavor:
                    self.flavor ^= 1
                    return
                else:
                    self.press(self.pans.index(None))
                    return
