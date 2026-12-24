"""Continuous island crossings. A fork changes the next arc, never the pilot."""
from math import sin, pi, isfinite
from flight import Flight, Ring

# Name, skyline, release rhythm, elevation profile, moving rail period in rings.
ISLES = (
    ('귤빛 포구', 0, (29,31,30,27), 2, 0),
    ('솔개 능선', 1, (23,26,34,36,30), 8, 0),
    ('부유 석문', 2, (32,27,35,25), 5, 3),
    ('숨결 정원', 4, (26,34,24,31,36), 10, 0),
    ('서풍 수로', 0, (35,29,23,26,33,37), 6, 4),
    ('달빛 대숲', 1, (24,36,23,35,27), 9, 2),
    ('유리 절벽', 2, (37,35,29,22,24), 13, 3),
    ('번개 해협', 3, (22,32,37,24,34), 7, 2),
    ('태풍의 눈', 3, (36,22,35,26,31,24), 11, 2),
    ('새벽 왕관', 4, (23,34,26,36,30,38), 12, 3),
)
LEGS = 7
TOTAL = len(ISLES)*LEGS
SPAN = 715
MISSIONS = (
    ('정확한 해제',20), ('높은 각도 32도 이상',12), ('이동 고리 정확히',10),
    ('상승 구간 정확히',12), ('역풍 구간 정확히',15), ('근접 인장',6),
    ('별길 진입',3), ('순풍 구간 정확히',18), ('역풍 속 근접 인장',4),
    ('별길 이동 고리 정확히',6),
)
FIELDS = ('x','y','vx','vy','t','peak','combo','best_combo','perfect','bonus','seals','progress','badges')


def crossing(n, high):
    region, part = divmod(n,LEGS)
    _,sky,rhythm,height,rail = ISLES[region]
    count = 9 if high else 11
    phase = part*2+region
    for j in range(count):
        u = j/count
        wave = sin(pi*u)
        x = 25+n*SPAN+round(SPAN*u + wave*(3 if high else 6)*sin(j*2+phase))
        y = round(wave*(.65*height*sin(pi*u*(1+part%3)+phase) + (-8 if high else 3)))
        aim = rhythm[(j+phase)%len(rhythm)] if j else 28
        moving = bool(j and rail and (j+part)%rail==0)
        wind = lift = 0
        if j and region>=3:
            if region in (3,6,8,9) and (j+part)%3==1:
                lift = 10
            if region>=4 and (region!=5 or j%3==0):
                wind = 8 if (j//2+part)%2 else -6
        yield Ring(x,y,sky), aim, moving, (wind,lift)


class Expedition(Flight):
    expedition = True
    launch = 25+TOTAL*SPAN
    finish = launch+260

    def __init__(self, routes=''):
        super().__init__()
        self.routes = routes
        self.rings, self.aims, self.rails, self.weather = [],[],[],[]
        self.stars_at = {}
        self.gates = []
        self.seals = self.progress = self.badges = 0
        self.notice = ''
        self.until = 0.
        self.pending = None
        for n in range(TOTAL):
            self.gates.append(len(self.rings))
            self.build(n,routes[n:n+1]=='1')
        self.gates.append(len(self.rings))
        self.rings.append(Ring(self.launch,-9,4))
        self.aims.append(42)
        self.weather.append((0,0))
        self.rails.append(False)
        self.last = len(self.rings)-1
        self.i = self.gates[len(routes)]

    def build(self,n,high,end=None):
        start = self.gates[n]
        rows = list(crossing(n,high))
        for seq,column in zip((self.rings,self.aims,self.rails,self.weather),zip(*rows)):
            seq[start:end] = column
        if end is not None:
            shift = len(rows)-(end-start)
            self.stars_at = {i if i<start else i+shift:y for i,y in self.stars_at.items()
                             if i<start or i>=end}
            for i in range(n+1,TOTAL+1):
                self.gates[i] += shift
            self.last += shift
        for j in ((1,3,5,7) if high else (5,)):
            r,aim,_,_ = rows[j]
            self.stars_at[start+j] = r.y+round(34-aim*.61)

    @property
    def leg(self):
        return len(self.routes) if self.i==self.gates[len(self.routes)] else len(self.routes)-1

    @property
    def region(self):
        return min(len(ISLES)-1,self.leg//LEGS)

    @property
    def fork(self):
        return 0<self.i<self.last and self.i==self.gates[len(self.routes)]

    @property
    def alternate(self):
        span = crossing(self.leg,True)
        next(span)
        r,_,moving,_ = next(span)
        return self.rail_position(r,self.i+1) if moving else r

    @property
    def aim(self):
        aim = self.aims[self.i]
        if self.i==self.last or self.i==self.gates[len(self.routes)]:
            return aim
        # A descending rail or following gust needs a flatter exit.
        fall = self.rings[self.i+1].y-self.rings[self.i].y
        wind,lift = self.weather[self.i+1]
        return min(aim,round(36-max(0,fall)*.85-lift*.35-max(0,wind)*.3))

    @property
    def window(self):
        return 12-self.region//2

    @property
    def reach(self):
        if self.leg<len(self.routes) and self.routes[-1]=='1':
            return 32
        return 36 if self.region<3 else 34

    def rail_position(self,r,i):
        return Ring(r.x,r.y+3*sin(self.t*2.4+i),r.stage)

    def anchor(self,i):
        r = self.rings[i]
        if self.rails[i] and i>=self.i and not (i==self.i and self.mode=='swing'):
            return self.rail_position(r,i)
        return r

    @property
    def ring(self):
        return self.anchor(self.i)

    def currents(self):
        return self.weather[self.i] if self.mode=="air" and self.age<=.55 else (0,0)

    def before_release(self):
        n = len(self.routes)
        if self.i==self.last:
            return
        high = self.fork and 6<=self.delta<=16
        wind,lift = self.weather[self.i]
        accurate = abs(self.delta)<=self.window
        moving = self.rails[self.i]
        # Each island asks for a different optional feat.
        if (accurate, accurate and self.delta+self.aim>=32, moving and accurate,
            lift and accurate, wind<0 and accurate, False, high, wind>0 and accurate,
            False, moving and accurate and self.routes.endswith('1'))[self.region]:
            self.advance_mission()
        if self.i==self.gates[n]:
            self.routes += '1' if high else '0'
            if high:
                self.build(n,True,self.gates[n+1])

    def advance_mission(self):
        goal = MISSIONS[self.region][1]
        if self.progress<goal:
            self.progress += 1
            if self.progress==goal:
                self.badges += 1
                self.bonus += 5000
                self.notice,self.until = '섬 휘장 +5000',self.t+2

    def tap(self):
        if self.target:
            if self.i==self.gates[len(self.routes)]:
                if self.i:
                    reward = 750 + min(10,self.combo)*50
                    self.bonus += reward
                    self.notice,self.until = f'거점 +{reward}',self.t+1.5
                    if self.leg%LEGS==0 and self.leg!=TOTAL:
                        self.progress = 0
                self.pending = dict(routes=self.routes,stars=sorted(self.stars),
                                    **{k:getattr(self,k) for k in FIELDS})
            elif self.region>=5 and self.rails[self.i] and self.ring.x-self.x<=21:
                self.seals += 1
                self.bonus += 800
                self.notice,self.until = '인장 +800',self.t+1
                if self.region==5 or (self.region==8 and self.weather[self.i][0]<0):
                    self.advance_mission()
            caught = self.ring
            super().tap()
            self.rings[self.i] = caught
            return
        super().tap()

    def step(self):
        active = not self.over
        super().step()
        if active and self.mode=='won':
            self.bonus += self.prize

    @property
    def prize(self):
        return 5000 + self.badges*1000 + len(self.stars)*100 + self.seals*150 + min(self.combo,100)*50

    @classmethod
    def restore(cls,data):
        routes = data['routes']
        if not isinstance(routes,str) or len(routes)>TOTAL or set(routes)-set('01'):
            raise ValueError
        f = cls(routes)
        for k in FIELDS:
            v = data[k]
            if type(v) not in (int,float) or not isfinite(v) or abs(v)>1e9:
                raise ValueError
            if k in FIELDS[6:] and (type(v)!=int or v<0):
                raise ValueError
            setattr(f,k,v)
        if not f.target or any(type(i)!=int or i>=f.i or i not in f.stars_at for i in data['stars']):
            raise ValueError
        f.stars = set(data['stars'])
        Flight.tap(f)
        return f
