"""Six fixtures per ballpark. Only settled fixtures enter the checkpoint."""
from dataclasses import dataclass, replace, asdict
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import random


# Centre fence, carry, crosswind in degrees, home target, evening tint.
PARKS = (
    ('문포트 예선', 116, 5, 0, 0, 0xfc8650),
    ('해협 원정', 119, 3, 6, 1, 0x1bbad0),
    ('솔숲 고원', 130, 9,-4,-1, 0x32b983),
    ('달빛 돔', 124, 0, 0, 0, 0x8664eb),
    ('돌풍 해안', 120,-3, 8, 1, 0x326ac8),
    ('적벽 라이벌', 127, 2,-7,-1, 0xed414c),
    ('별빛 준결승', 129,-2, 5, 0, 0x5247be),
    ('왕관 결승', 132, 0,-6, 1, 0xf7bb35),
)
TOTAL = len(PARKS)*6
# Each fixture has a primary objective and, later, a second requirement.
SCHEDULE = (
    'hit3 hr1 run2 sum650 star2 score9',
    'right3 hit6 mark3 run3 right4+hr1 score11',
    'sum850 left3 far2 hr3 mark4 sum950+far2',
    'run3 center4 solid4 switch3 star3 score13+run3',
    'mark4 switch4 outside3 sum900 run4 mark4+star2',
    'score13 left4+hr1 power1 score14+mark2 outside4 score14+run3',
    'far2+hit6 center4+solid3 switch4+hr2 power1+star3 mark4+sum850 score15+far2',
    'outside4+run3 switch4+solid4 far3+star3 power1+mark3 score16+run4 score20+switch5',
)
FIXTURES = [s.split('+') for row in SCHEDULE for s in row.split()]
LABEL = dict(hit='안타', hr='홈런', run='최대연속', sum='누적m', star='별',
             score='추격점', right='밀어치기', left='당겨치기', mark='표적',
             far='140m', center='중앙', solid='정타', switch='이동표적',
             outside='반대쪽', power='파워홈런')
SIDES = ('좌','중','우')
MIX = ('기본', '높은 공', '낮은 공', '완급', '모서리', '역순')
RIVALS = ('루나','해랑','솔','은하','태풍','적호','혜성','적호')


@dataclass
class Season:
    index: int = 0
    homers: int = 0
    hits: int = 0
    meters: int = 0
    stars: int = 0
    park_stars: int = 0
    strength: int = 0
    control: int = 0
    vision: int = 0
    reward: int = 0
    seed: int = 0

    @property
    def park(self):
        return PARKS[min(self.index,TOTAL-1)//6]

    @property
    def wind(self):
        cross = self.park[3]
        if self.index >= 24 and self.index%6 in (1,3,5):
            return -cross
        return cross

    @property
    def goals(self):
        return [(s.rstrip('0123456789'), int(s[len(s.rstrip('0123456789')):]))
                for s in FIXTURES[self.index]]

    def chase(self, balls):
        # A rival starts ahead, then adds runs in bursts every two pitches.
        goal = dict(self.goals).get('score')
        if not goal:
            return ''
        rival = RIVALS[self.index//6]
        lead = (goal-1)//2
        runs = lead+(goal-1-lead)*(balls//2)//5
        return f'{rival} {runs}점'

    def target(self, pitch, number):
        for key,_ in self.goals:
            if key == 'switch':
                return (-1,1,0,1,-1,0)[(number+self.index//6)%6]
            if key == 'outside':
                return -pitch.x
            if key in ('left','right','center'):
                return dict(left=-1,right=1,center=0)[key]
        return self.park[4]

    def pitches(self, attempt):
        from derby import lineup
        rng = random.Random(self.seed + self.index*1000 + attempt)
        base = lineup(rng)
        pairs = [base[i:i+2] for i in range(0,10,2)]
        stage, mix = divmod(self.index,6)
        if stage:
            rng.shuffle(pairs)
            if stage >= 5:
                pairs.sort(key=lambda pair: pair[0].kind==4)
        for pair in pairs:
            if mix == 5 or (stage >= 3 and rng.random()<.4):
                pair.reverse()
            for p in pair:
                x,y,speed = p.x,p.y,p.speed
                if mix in (1,2):
                    y = (-1 if mix==1 else 1) if rng.random()<.75 else 0
                if mix==4 or stage>=4 and rng.random()<.55:
                    x,y = rng.choice((-1,1)),rng.choice((-1,1))
                if mix==3 or stage>=2:
                    speed += rng.randint(-10,12) + stage
                yield replace(p,x=x,y=y,speed=min(175,max(92,speed)),
                              scout=max(0,.45-.08*self.vision),
                              tolerance=1+.045*self.vision)

    def adjust(self, r, stance):
        if r.name not in ('홈런','안타'):
            return r
        angle = round(r.angle * (1-.055*self.control)) + self.wind + stance*20
        if abs(angle)>45:
            return replace(r,name='파울',angle=angle,distance=40,solid=False,
                           perfect=False,feedback='바람과 스윙 방향 확인')
        distance = r.distance+self.park[2]+3*self.strength-abs(stance)*5
        fence = self.park[1]-11*abs(angle)/45
        return replace(r,angle=angle,distance=distance,
                       name='홈런' if distance>=fence else '안타')

    def stats(self, history, pitches):
        values = dict.fromkeys(LABEL,0)
        streak = 0
        for i,r in enumerate(history):
            if r.name not in ('홈런','안타'):
                streak = 0
                continue
            streak += 1
            side = (r.angle>10)-(r.angle< -10)
            hr = r.name=='홈런'
            mark = side==self.target(pitches[i],i)
            values['hit'] += 1
            values['hr'] += hr
            values['run'] = max(streak,values['run'])
            values['sum'] += r.distance
            values['far'] += r.distance>=140
            values['solid'] += r.solid
            values['power'] += hr and r.power
            values[('left','center','right')[side+1]] += 1
            values['mark'] += mark
            values['score'] += 1+hr+mark
        values['switch'] = values['outside'] = values['mark']
        values['star'] = len({i//2 for i,r in enumerate(history) if r.name=='홈런'})
        return values

    def report(self, stats):
        return '  '.join(f'{LABEL[k]} {stats[k]}/{n}' for k,n in self.goals)

    def settle(self, stats):
        if any(stats[k]<n for k,n in self.goals):
            return False
        self.index += 1
        self.homers += stats['hr']
        self.hits += stats['hit']
        self.meters += stats['sum']
        self.stars += stats['star']
        self.park_stars += stats['star']
        if self.index%6==0 and self.index<TOTAL:
            self.reward = 1 + (self.park_stars>=26)
        return True

    def train(self,key):
        attr = ('strength','control','vision')[int(key)-1]
        setattr(self,attr,getattr(self,attr)+self.reward)
        self.reward = 0
        self.park_stars = 0


class Checkpoint:
    def __init__(self,path):
        self.path = path
        self.error = self.blocked = False
        self.season = Season(seed=random.randrange(10**9))
        if path:
            try:
                data = json.loads(path.read_text(encoding='utf8'))
                if not isinstance(data,dict) or data.keys()!=asdict(self.season).keys():
                    raise ValueError
                s = Season(**data)
                if (any(type(n)!=int or n<0 for n in asdict(s).values())
                    or s.index>TOTAL or s.reward>2
                    or (s.reward and (s.index%6 or not 0<s.index<TOTAL))
                    or max(s.strength,s.control,s.vision)>14):
                    raise ValueError
                self.season = s
            except FileNotFoundError:
                pass
            except (OSError,TypeError,ValueError):
                self.error = self.blocked = True

    def save(self):
        if not self.path or self.blocked:
            return
        tmp = None
        try:
            with NamedTemporaryFile('w',dir=self.path.parent,delete=False) as f:
                tmp = Path(f.name)
                json.dump(asdict(self.season),f)
            tmp.replace(self.path)
            self.error = False
        except OSError:
            self.error = True
            if tmp:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
