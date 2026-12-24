"""Eight schools. Each score has an opening and a second, wounded stance."""
from pathlib import Path
import json
import os
import tempfile

from duel import Duel, Form, LIFE, clamp

# A score is read left to right. Lowercase letters describe a single contact.
# + closes distance, - retreats, ! changes the attacker's side, ~ feints.
CHAPTERS = (
    ('죽림', '청죽문', '불탄 도장에서 주운 반쪽 칼집. 대숲 끝에 같은 문양이 보인다.', (
        ('길잡이 솔', '발도', 'p p h', 'h p pp'),
        ('비연', '쌍엽', 'pp p h', 'p pp hp'),
        ('매듭 진', '갈대', 'h hp pp', 'ph h pp'),
        ('파초', '소나기', 'pp hp p', 'ppp h ph'),
        ('문주 은죽', '낙엽', 'h pp ph hp', 'hpp pp ppp ph'))),
    ('잔교', '명경류', '칼집의 주인은 강을 건넜다. 물에 비친 칼날은 소리가 없다.', (
        ('나루 한', '헛칼', '~p h pp', 'p ~hp ph'),
        ('물안개', '잔상', 'ph ~pp hp', '~h pp ~ph'),
        ('사공 운', '역류', 'hp ~h ppp', '~pp h ~hpp'),
        ('비늘 린', '이중상', 'p~p hp pp', 'h~p ~ph pp~p'),
        ('경주 유리', '수월', '~pp ph~p hp ~h', 'p~hp ~hpp pp~h h~p'))),
    ('홍문', '적기단', '다리 건너 봉화가 오른다. 붉은 깃발 사이로 돌파하라.', (
        ('전령', '질주', 'x pp xp', 'xp h px'),
        ('홍조', '활강', 'px ~p xh', 'pxp ph ~xp'),
        ('철기', '쇄도', 'xh hpx pp', 'hx ~xh xpp'),
        ('화살비', '유성', 'xpp p~p hx', 'pxp x~h ppx'),
        ('기장 단휘', '적뢰', 'xp phx ~pp xhp', 'xphp p~xp hpx pxh'))),
    ('설령', '한설파', '눈 위에 두 줄의 발자국. 좁은 능선에서는 한 발이 승부를 가른다.', (
        ('척후 설', '파고들기', '+p +hp pp', '+pp h +xp'),
        ('백로', '긴 부리', '-h pp -ph', '-hp -xp px'),
        ('벼랑 진', '절벽', '+pp -h +px', '-pp +xh -p~p'),
        ('눈사태', '붕설', '-xp +ph ~hp', '+pxp -hpp +~xp'),
        ('검주 빙하', '해빙', '+h -xpp +p~p -hp', '-pxh +hpp -~xp +phx'))),
    ('범종', '금강원', '종루에 갇힌 대장장이가 외친다. 칼등으로 방패의 틈을 쳐라.', (
        ('종지기', '철벽', 'b pp bp', 'bp hb pb'),
        ('석불', '합장', 'pb ~bp hh', 'pbp bh ~pb'),
        ('타종 명', '반향', '+bp -ph bxp', 'hb~p +pb xbp'),
        ('무쇠', '금쇄', 'xbp bhp p~b', 'bpx -pbp +xbh'),
        ('원주 금오', '파종', '+bp ~hb pbx xbp', 'bphp -xbp +p~bp bxh'))),
    ('등시', '쌍영단', '대장장이가 가리킨 등불 거리. 서로 등을 지키는 자객들이다.', (
        ('남과 북', '협공', '!p pp !h', 'p!p !pp h!p'),
        ('초승 형제', '교차', '!ph p!p !xp', 'p!hp x!p !p~p'),
        ('홍백 자매', '엇박', 'b!p !hp p!b', 'p!bp !xb h!ph'),
        ('쌍호', '매복', '+p!p -!hp !px', 'x!pp +b!p -p!x'),
        ('일월 쌍주', '식월', '!p~p b!hp -x!p p!b', 'p!xp +b!ph !hp!p ~p!bp'))),
    ('화성', '회진회', '불길 속에 사라진 줄 알았던 사문의 깃발. 봉인을 끊어라.', (
        ('잿빛 파수', '봉인', 'g pp gp', 'gp hg pg'),
        ('재의 춤', '불티', 'pgp ~gh xgp', '+gbp -xg p~gp'),
        ('쌍염', '도깨비불', '!gp g!p b!g', 'p!gp +g!b -x!gp'),
        ('화로 장인', '담금질', '+gbp -phg xb~p', 'bpgp +xgb -g~hp'),
        ('성주 적련', '업화', 'pgx +bgp ~xgp -hgb', 'gxbp -p~gb +hgpx bpgp'))),
    ('일출', '무명문', '칼집의 다른 반쪽을 든 스승. 여덟 문파의 검을 하나로 잇는다.', (
        ('새벽 안개', '거울 숲', '~hp p~gp +phx', '-h~bp +xpgp p~hgp'),
        ('수문 쌍검', '문지방', 'g!hp !pxp -b!g', '+p!gb x!ph !bg!p'),
        ('검은 매', '낙하', '-xhp +gbx p~bh', 'xpgp +hbxp -g~ph'),
        ('마지막 제자', '귀환', '+bp~h -pgx gphp', '~bgxp +pxgb -hpgp'),
        ('검성 무명', '무극', 'pph ~pxp +bpg -xhp', '+gxbp -p~hgp bxpg +hpgx'))),
)

ARTS = (('호신', '생명 +1'), ('유수', '방어 시간 +0.12초'), ('잔심', '피격해도 집중 유지'),
        ('쾌검', '반격 시간 +0.25초'), ('경공', '보법 판정 폭 두 배'),
        ('흡기', '첫 일섬에 생명 1 회복'), ('심안', '집중 2로 결투 시작'))
TOTAL = len(CHAPTERS)*5
ACTIONS = {'p': ('가로베기','draw'), 'h': ('내려베기','high'), 'x': ('돌진','rush'),
           'b': ('방패','guard'), '!': ('협공','run'), '~': ('허초','low'), 'g': ('봉인','twin')}
TIPS = ('금빛에 SPACE, 마지막에 J. 발밑 점선으로 한 발 옮기면 집중 +1',
        '보라색 허초에는 검을 멈추고 다음 신호를 보세요',
        '붉은 돌진에는 X로 통과한 뒤 다음 신호를 보세요',
        '파란 발판은 필수입니다. 표시된 방향을 한 번씩 누르세요',
        '방패를 올리면 주황빛에 J로 깨고 다음 수에 대비하세요',
        '다른 검이 끼어들면 A 또는 D로 그쪽을 향하세요',
        '분홍 봉인은 집중 없이도 F로 끊을 수 있습니다',
        '발판과 첫 자세를 함께 읽고 연격의 마지막에 반격하세요')


def save_path():
    return Path(os.getenv('SHADOW_BLADE_HOME', str(Path.home()/'.shadow-blade')))/'journey-v1.json'


def load():
    try:
        data = json.loads(save_path().read_text(encoding='utf8'))
        n, art = data['next'], data['art']
        if (data['format']=='shadow-road-1' and type(n) is int and 0<=n<=TOTAL
                and type(art) is int and -1<=art<min(n//5,len(ARTS))):
            return n, art
    except FileNotFoundError:
        return 0, -1
    except (ValueError, KeyError, TypeError, OSError):
        pass
    return None


def save(n, art):
    path = save_path()
    current = load()
    if current is None or current[0]>n:
        return False
    tmp = None
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
            tmp = Path(f.name)
            json.dump(dict(format='shadow-road-1',next=n,art=art),f)
        tmp.replace(path)
        return True
    except OSError:
        return False
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


class Journey(Duel):
    boss_film_speed = 2.85
    cut_duration = .38

    def __init__(self,index,art=-1):
        self.index, self.art = index, art
        self.chapter, self.round = divmod(index,5)
        self.active = 0.
        super().__init__()

    def stage(self,n):
        self.place,self.school,self.story,fights = CHAPTERS[self.chapter]
        self.name,self.style,first,last = fights[self.round]
        self.scores = [first.split(),last.split()]
        self.level = 3 if self.round==4 else 2
        self.kind = 3 if self.round==4 else 1+(self.round+self.chapter)%2
        self.partner = 2 if self.kind==1 else 1
        self.maxlife = self.life = LIFE+(self.art==0)
        self.focus = 2 if self.art==6 else 0
        self.maxhp = self.hp = (7,12,15,16,20)[self.round]+min(3,self.chapter*2)
        self.serial = self.beat = self.phase = 0
        self.x,self.foe = 45.,82.
        self.pair = '!' in ''.join(self.scores[0]+self.scores[1])
        self.other = 15.
        self.prepare()

    def prepare(self):
        self.sheathed = self.early = False
        phase = int(self.hp*2 <= self.maxhp)
        if self.index==TOTAL-1 and self.hp<=7:
            phase = 2
        if phase!=self.phase:
            self.serial = 0
            self.phase = phase
        score = self.scores[phase] if phase<2 else ['~hbgxp','-xp~gbp','+ghpxb','bh~pgx']
        move = score[self.serial%len(score)]
        self.serial += 1
        self.required = move[0] in '+-'
        self.pattern = move[1:] if self.required else move
        self.beat = 0
        self.move = self.dash = 0.
        if self.pair:
            self.x = clamp(self.x,32,88)
            self.foe = self.x+self.side*27
            self.other = self.x-self.side*27
        if self.required:
            direction = self.side if move[0]=='+' else -self.side
        else:
            direction = 1 if self.x<60 else -1
        if not 11<=self.x+direction*9.54<=109:
            self.x = clamp(self.x,23,97)
        self.stepped = False
        self.mark = self.x+direction*9.54
        self.aim = self.x
        self.action = self.pattern[0]
        self.form = Form(self.style,1.,(1.,)*len(self.pattern),ACTIONS[self.action][1])
        wind = 1.16 if self.required else 1.05 if self.action=='h' else .78
        self.set_state('wind',wind+(.38 if self.serial==1 or self.index<2 else 0))

    @property
    def placed(self):
        return abs(self.mark-self.x)<(8 if self.art==4 else 4)

    @property
    def arrow(self):
        target = self.other if self.state=='turn' else self.mark
        return 'a' if target<self.x else 'd'

    def contact(self):
        self.action = self.pattern[self.beat]
        state = dict(p='flash',h='flash',x='rush',b='break',g='seal').get(self.action)
        span = max(.54,.84-.05*self.chapter-.025*self.round)+(.12 if self.art==1 else 0)
        if self.action=='~':
            state,span = 'fake',.48+.1*(self.serial%3)
        elif self.action=='!':
            state,span = 'turn',span+.19
        elif self.action=='x':
            self.aim = self.x
        self.set_state(state,span)

    @property
    def can_special(self):
        return super().can_special or (self.state=='chase' and self.focus==3 and not self.result)

    def damage(self,why):
        focus = self.focus
        super().damage(why)
        if self.art==2:
            self.focus = focus

    def key(self,k):
        if self.result:
            return
        if self.state=='chase':
            if k=='f' and self.can_special:
                super().key(k)
            elif k=='x':
                self.dir = self.side
                self.dash = .17
                self.burst(self.x,0,'water',16)
                self.set_state('open',.76+(.25 if self.art==3 else 0))
            return
        if self.state in ('open','cut','film','hurt','clear','miss'):
            return super().key(k)
        if self.state=='wind' and k in ('a','d'):
            self.stepped = True
            return super().key(k)
        if k not in ('a','d','space','j','x','f'):
            return
        if self.state=='turn':
            if k==self.arrow:
                self.foe,self.other = self.other,self.foe
                self.kind,self.partner = self.partner,self.kind
                self.advance()
            return
        if k in ('a','d'):
            return
        # Shield breaks and seal cuts use the same buttons as finishers.
        # Debounce defensive repeats separately so a fast follow-up is legal.
        button = ('defend', k)
        if self.t-self.last.get(button,-10)<.23:
            self.last[button] = self.t
            return
        self.last[button] = self.t
        if self.state in ('wind','link','fake'):
            self.early,self.lock = True,.48
            if self.state=='fake':
                self.damage('허초에는 검을 멈추세요')
            return
        if self.lock:
            return
        correct = {'flash':'space','rush':'x','break':'j','seal':'f'}.get(self.state)
        if k!=correct:
            self.damage('돌진은 X' if self.state=='rush' else '금빛은 SPACE' if self.state=='flash'
                        else '방패는 J' if self.state=='break' else '봉인은 F')
            return
        if k=='x':
            self.dir = self.side
            self.dash = .17
            self.dodges += 1
            self.burst(self.x,0,'water',16)
        else:
            self.meet()
            self.chain += 1
            self.best = max(self.chain,self.best)
            self.parries += 1
            self.burst(self.x+10*self.side,13,'gold' if k=='space' else 'cut',46)
        self.freeze = .115
        self.advance()

    def advance(self):
        self.beat += 1
        if self.beat==len(self.pattern):
            self.focus = min(3,self.focus+1)
            withdraw = self.action in 'hbg' or self.round==4 or (self.phase and self.serial%2)
            if self.chapter and self.action!='x' and withdraw:
                # Retreat into the larger half of the arena, leaving room for pursuit.
                self.retreat_from = self.foe
                self.foe = self.x+(49 if self.x<=60 else -49)
                self.set_state('chase',.94)
            else:
                self.set_state('open',.76+(.25 if self.art==3 else 0))
        else:
            self.set_state('link',.235 if self.pattern[self.beat]!='h' else .38)

    def step(self,dt):
        s = self.state
        if self.pair and s in ('link','open','chase','turn','flash','rush','fake','break','seal'):
            # Keep the waiting blade on the far side of the player after a dash.
            self.other = clamp(self.x-30*self.side,4,116)
        if s=='wind' and not self.result and self.stepped and not self.move and self.placed:
            self.expire(s)
            s = self.state
        if not self.result and s in ('flash','rush','turn','break','seal','open','chase'):
            self.active += dt
        before = self.hp
        super().step(dt)
        if s=='film' and self.hp<before and self.art==5 and self.specials==1:
            self.life = min(self.life+1,self.maxlife)

    def expire(self,s):
        if s=='chase':
            self.set_state('miss',.57)
            return
        if s not in ('wind','flash','rush','turn','break','seal','fake','link','clear'):
            return super().expire(s)
        if s=='wind':
            # Only a played step counts. Standing through a wind-up is free.
            if self.stepped:
                self.active += self.age
            self.move = 0
            if self.required and not self.placed:
                self.damage('파란 발판에 한 발 옮기세요')
                return
            if self.placed:
                self.focus = min(3,self.focus+1)
            self.contact()
        elif s=='link':
            self.contact()
        elif s=='fake':
            self.advance()
        elif s=='clear':
            self.result = 'won'
            self.finish = self.elapsed
        else:
            self.damage('너무 이른 입력' if self.early else ACTIONS[self.action][0]+' 대응이 늦었습니다')
