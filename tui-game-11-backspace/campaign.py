"""A fixed-size network of broken buffers. No command interpreter."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from engine import Game, COOLDOWN, MAX_HP, distance

# Each line is a route through six 12x8 blocks, read across then down.
# The third field is the required link order (empty means free routing).
DISTRICTS = (
    ('접속부', '같은 글자는 한 고리에 모두', (
        ('시동', 's....p', ''), ('갈림길', 'ph.s.p', ''),
        ('왕복선', 'hvpp.h', ''), ('분배기', 'phvhdp', ''),
        ('전송 준비', 'dvhpvd', 'ABCFED'))),
    ('방화벽', '양끝 점멸 · ▓ 벽은 우회하거나 Tab으로 넘기', (
        ('격벽', 'wpwhvw', ''), ('막힌 통로', 'dwkwkh', ''),
        ('세로 버스', 'kvwkwv', ''), ('교차로', 'wkdkdw', ''),
        ('바늘귀', 'kkwwkk', 'AECDBF'))),
    ('보관소', '추적 이동 · + 원본은 고리 밖이나 선 위에', (
        ('읽기 전용', 'gphgwg', ''), ('여백', 'gkgdgg', 'CBADEF'),
        ('오목한 선', 'ugwgku', ''), ('쌍둥이', 'ugugug', ''),
        ('복제 금지', 'kuuguk', 'BDEACF'))),
    ('압축기', '작은 고리만 승인 · 내부 16칸 이하', (
        ('압축', 'hhpgvd', ''), ('엇갈림', 'gwdkvg', 'FEDCBA'),
        ('신호 분리', 'ukggku', ''), ('밀집 회로', 'udugwu', 'ACBEDF'),
        ('최소 권한', 'gukugu', 'DAEBCF'))),
    ('오류 격리실', '! 발광선에서 이탈 · Space로 방어', (
        ('행 검사', 'bghkwb', ''), ('열 검사', 'kbubgd', ''),
        ('교대 주사', 'bubugb', 'BCAEDF'), ('삼중 잠금', 'trbgut', ''),
        ('격리', 'btrurb', 'FBCDAE'))),
    ('루트 코어', '! 두 축 경보 · 마지막 링크까지 복구', (
        ('반전', 'rtubbg', ''), ('대각 전송', 'btrutb', 'AFBECD'),
        ('좁은 대역', 'ugkdgu', ''), ('거울 오류', 'rbrbrb', 'DBFAEC'),
        ('최종 정화', 'trburt', 'ADFCEB'))),
)
ROUTES = [(i, name, layout, order) for i, (_, _, stages) in enumerate(DISTRICTS)
          for name, layout, order in stages]
# Paired relays must close on the same tick, even across the central aisle.
PAIRS = {3:'AD', 7:'BE', 8:'CF', 13:'AD', 21:'BE', 23:'CF', 25:'BE', 29:'AD'}
REWARDS = (
    ('Space 보호 +2초', '피격 후 무적 +2초'),
    ('Tab 대기 절반', 'BS 대기 절반'),
    ('링크마다 체력 회복', 'Enter 대기 절반'),
    ('경보 예고 +1초', 'Space 대기 절반'),
    ('추격자 감속', '링크 복구 후 3초 무적'),
)

# Patrol endpoints, impassable cells and immutable originals.
TILES = {
    's': ([(5,3,5,3)], [], []),
    'p': ([(3,3,3,3),(7,3,7,3)], [], []),
    'h': ([(3,3,7,3)], [], []),
    'v': ([(5,2,5,5)], [], []),
    'd': ([(3,2,3,4),(7,3,7,5)], [], []),
    'w': ([(3,3,7,3)], [(5,2),(5,4)], []),
    'k': ([(4,2,4,5),(7,3,7,4)], [(3,3),(8,4)], []),
    'g': ([(3,2,6,2),(7,2,7,4)], [], [(5,4)]),
    'u': ([(3,2,3,5),(7,2,7,5)], [], [(5,4)]),
    'b': ([(3,3,8,3),(5,5,7,5)], [(6,2)], [(3,5)]),
    't': ([(3,2,3,5),(5,2,6,2),(8,2,8,5)], [], [(5,4),(6,4)]),
    'r': ([(3,2,7,2),(3,5,7,5),(8,3,8,4)], [(5,1)], [(4,3)]),
}


def save_path():
    return Path(os.getenv('BACKSPACE_SAVE', str(Path.home()/'.backspace-network-v1.json')))


def load():
    try:
        data = json.loads(save_path().read_text(encoding='utf8'))
        stage, choices, pending = data['stage'], data['choices'], data['pending']
        if not (type(stage) is int and 0 <= stage <= len(ROUTES)
                and type(pending) is bool and (not pending or stage in range(5,30,5))
                and isinstance(choices,str) and set(choices) <= set('12')
                and len(choices) == min(5,stage//5)-pending
                and all(type(data[k]) is int and 0 <= data[k] < 10**14
                        for k in ('elapsed','score'))):
            raise ValueError
        return Campaign(stage, choices, pending, data['elapsed'], data['score'])
    except FileNotFoundError:
        return Campaign()
    except (OSError, KeyError, TypeError, ValueError):
        return None


class Campaign(Game):
    def __init__(self, stage=0, choices='', pending=False, elapsed=0, score=0):
        super().__init__(seed=stage)
        self.stage, self.choices = stage, choices
        self.elapsed, self.score = elapsed, score
        self.origin = elapsed, score
        self.saved = True
        self.wave = 7
        self.unlocked = list(COOLDOWN)
        self.enemies.clear()
        self.links, self.walls, self.keep = {}, set(), set()
        self.exit = (36,16) if stage%2 == 0 else (1,1)
        self.beam = set()
        self.warning = 0
        if stage == len(ROUTES):
            self.change('won')
            return
        self.region, self.title, layout, self.order = ROUTES[stage]
        self.pair = PAIRS.get(stage,'')
        self.limit = 16 if self.region == 3 or stage == 27 else 0
        self.path = [(1,1) if stage%2 == 0 else (36,16)]
        for i, kind in enumerate(layout):
            if kind == '.':
                continue
            label = chr(65+i)
            def cell(x,y):
                if (stage+i)%2:
                    x = 11-x
                if (stage//2+i)%2:
                    y = 7-y
                return (1+i%3*12+x, 1+i//3*8+y)
            tracks, blocks, originals = TILES[kind]
            self.walls.update(cell(*p) for p in blocks)
            self.keep.update(cell(*p) for p in originals)
            self.links[label] = []
            for x,y,u,v in tracks:
                points = [cell(a,b) for a in range(x,u+1) for b in range(y,v+1)]
                self.links[label].append([points,0,1])
        if not stage:
            self.path = [(5,3)]
        self.change('reward' if pending else 'play')
        self.next_spawn = 105
        self.next_beam = 150

    def retry(self):
        saved = self.saved
        self.__init__(self.stage,self.choices,False,*self.origin)
        self.saved = saved

    def checkpoint(self):
        path = save_path()
        data = dict(stage=self.stage, choices=self.choices, pending=self.mode=='reward',
                    elapsed=self.elapsed, score=self.score)
        temp = None
        try:
            with NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
                temp = Path(f.name)
                json.dump(data,f)
            temp.replace(path)
            self.saved = True
        except OSError:
            self.saved = False
            if temp:
                temp.unlink(missing_ok=True)

    def perk(self, index, choice):
        return self.choices[index:index+1] == str(choice)

    def valid(self, p, width=1):
        return super().valid(p,width) and p not in self.walls

    def press(self, key):
        if self.mode == 'reward':
            if key in ('1','2'):
                self.choices += key
                self.change('play')
                self.checkpoint()
            return
        if self.mode == 'play' and not self.paused:
            if key == 'clear':
                self.note('마지막 구간 탈출 후 Ctrl+L')
                return
            if key == 'cut' and not self.rewind:
                self.path = [self.pos]
                self.keys.clear()
                return
        purge = self.mode == 'full' and key == 'clear' and not self.paused
        super().press(key)
        if purge:
            self.stage = len(ROUTES)
            self.checkpoint()

    def use(self,key):
        super().use(key)
        if key == 'space' and self.perk(0,1):
            self.ward = self.pos, self.tick+144
        index, choice = {'tab':(1,1),'bs':(1,2),'enter':(2,2),'space':(3,2)}[key]
        if self.perk(index,choice):
            self.cd[key] //= 2

    def eligible(self, area):
        if self.keep & area or self.limit and len(area)>self.limit:
            return []
        complete = [label for label, tracks in self.links.items()
                if (not self.order or label in self.required)
                and all(points[i] in area for points,i,_ in tracks)]

        if self.pair and not set(self.pair).issubset(complete):
            return [k for k in complete if k not in self.pair]
        return complete

    @property
    def required(self):
        if self.order and self.order[0] in self.pair:
            return self.pair
        return self.order[:1]

    def targets(self, area):
        return self.eligible(area) + super().targets(area)

    def close_loop(self, loop, area, targets):
        labels = [t for t in targets if isinstance(t,str)]
        mobs = [t for t in targets if not isinstance(t,str)]
        if mobs or not labels:
            super().close_loop(loop,area,mobs)
        if self.keep & area:
            self.hp -= 1
            self.hurt = 14
            self.note('원본 손상 -1 · +는 선 위 또는 밖에 두세요')
            if not self.hp:
                self.change('lost')
        elif labels:
            for label in labels:
                del self.links[label]
            if self.pair and self.pair[0] in labels:
                self.pair = ''
            self.order = self.order[len(labels):]
            self.score += 500*len(labels)
            heal = len(labels) if self.perk(2,1) else int(len(self.links)%3 == 0)
            self.hp = min(MAX_HP, self.hp + heal)
            self.grace = max(self.grace,90 if self.perk(4,2) else 24)
            if not mobs:
                self.fx('loop',18,(loop,area,len(labels)))
            self.note(''.join(labels)+' 연결 +'+str(500*len(labels))+'  /  '+(
                '다음 '+(self.order[:1] or ''.join(self.links)) if self.links else '>> 출구로'))
        elif self.limit and len(area)>self.limit:
            self.note(f'내부 {len(area)}칸 · {self.limit}칸 이하로 줄이세요')
        elif not mobs:
            self.note('같은 글자를 모두 안쪽에'+(' · 순서 '+self.order if self.order else ''))

    def advance(self,e):
        super().advance(e)
        e.wait += 10 if self.perk(4,1) else 5

    def scan(self):
        if self.age == self.next_beam:
            self.warning = 75 if self.perk(3,1) else 45
            x,y = self.pos
            axis = self.stage%5
            if self.region == 5 or axis != 1 and (axis != 2 or self.age//30%2):
                self.beam.update((i,y) for i in range(self.w))
            if self.region == 5 or axis >= 3 or not self.beam:
                self.beam.update((x,i) for i in range(self.h))
            self.next_beam += 150+10*len(self.links) if self.region==5 else 210
        if self.warning:
            self.warning -= 1
            if not self.warning:
                if self.pos in self.beam and not self.grace and not self.safe(self.pos):
                    self.hp -= 1
                    self.grace, self.hurt = (109 if self.perk(0,2) else 49),14
                    self.note('주사선 피격 -1')
                    if not self.hp:
                        self.change('lost')
                self.beam.clear()

    def resolve(self):
        if self.mode != 'play':
            return
        if not self.links and self.pos == self.exit:
            if self.stage+1 == len(ROUTES):
                self.change('full')
            else:
                nxt = self.stage+1
                self.__init__(nxt,self.choices,nxt%5==0,self.elapsed,self.score)
                self.checkpoint()
            return
        for tracks in self.links.values():
            for track in tracks:
                points,i,d = track
                period = (25,42,22,19,20,13+len(self.links))[self.region]
                if len(points)==1 or self.age%period or self.safe(points[i]):
                    continue
                if self.region == 1:
                    track[1] = len(points)-1-i
                elif self.region == 2:
                    track[1] = min(range(max(0,i-1),min(len(points),i+2)),
                                   key=lambda n: distance(points[n],self.pos))
                else:
                    if not 0 <= i+d < len(points):
                        d *= -1
                    track[1:] = i+d,d
        if self.region >= 4 and self.links:
            self.scan()
        elif not self.links:
            self.beam.clear()
            self.warning = 0
        if self.mode != 'play' or self.stage == 0:
            return
        if self.age >= self.next_spawn and len(self.enemies)<(1 if self.region<2 else 2):
            self.spawn(('@','###','NULL','@','NULL','@')[self.region]
                       if not self.enemies else '@')
            self.next_spawn = self.age+150
        hp = self.hp
        self.enemies_step()
        if hp > self.hp and self.perk(0,2):
            self.grace += 60
