"""달의 조각. Each bar ends with one reflected pearl. A miss retries that shot."""
from waitcade_i18n import tr
from dataclasses import dataclass
from math import hypot
import json
import os
from pathlib import Path
import tempfile

from battle import Battle, PULSE_WINDOW
from guardians import ROSTER

# Guardian per bar, then four seals. Lowercase uses classic attacks.
# s lightning, b breath, r feathers, c claws, p pulse
# H horizontal rain, D diagonal, O ring, K cross, V split, T moving rain,
# A sanctuary, C feather/claw, F star furnace, Z eclipse, R returning tide, E corona.
CHAPTERS = (
    (tr('구름의 문'), tr('금빛 모서리가 뜨면 SPACE로 불을 되돌려요.'), "0000",
     (".s.b.sb", "bs.s.bs.sbs", "sb.bs.sb.bsb", "sb.sbs.bbs.sb")),
    (tr('붉은 베틀'), tr('세로 깃털비와 가로 비단길을 번갈아 건너세요.'), "1111",
     ("r.Hr.rH.Hbr", "rb.Hrb.rHr.brH", "Dr.HDr.rbD.DHr", "HDr.rD.brD.DrH")),
    (tr('별 사냥'), tr('발톱은 세로로, 고리는 중심에서 한 걸음 더 멀리.'), "2222",
     ("cO.Os.cOs.scO", "cO.OsO.sOc.Ocs", "Kc.cOK.sKc.OKs", "OK.KOs.cKO.KcK")),
    (tr('해저 종루'), tr('파동은 지금 X에 돌진! 섬이 보이면 안에 숨어도 돼요.'), "3333",
     ("ps.sp.pOs.Ops", "Asp.pA.sAp.ApO", "Op.AsA.pOA.sAp", "pK.KAp.ApK.OKp")),
    (tr('갈라진 벼락'), tr('갈림길의 작은 금빛 방에 들면 다음 공격 하나가 사라져요.'), "0202",
     ("Vs.cVO.bVK.KOc", "KbV.VcK.sVK.cOV", "bVK.OcV.KVs.KVO", "VbK.cVO.VbK.VKc")),
    (tr('바람의 강'), tr('강물은 민트선 안에서 안내 방향으로 조금씩 따라가세요.'), "1313",
     ("Tr.ApT.DTr.ATp", "THD.TAp.rTD.pAT", "DTb.OsT.THD.ApO", "HTr.TpA.rDH.ATp")),
    (tr('날개의 덫'), tr('깃털과 발톱 사이로! 민트색 빈틈은 두 공격 모두 안전해요.'), "2121",
     ("Cc.rCH.KcC.DCr", "OCV.TCH.KOC.HDC", "VcK.TCD.CKs.CTr", "KCO.DCT.OVK.TCD")),
    (tr('쌍성의 불'), tr('용광로 안에서 멈춰 불을 받아내세요. 벗어나면 화상!'), "3012",
     ("ApF.bKF.rDF.cOF", "pTF.KVbF.HTD.OCcF", "TpO.VsKF.rCF.COKF", "OAF.KVF.TDC.VCKF")),
    (tr('역류하는 밤'), tr('역류는 바깥 고리로 돌진한 뒤 신호에 맞춰 중앙으로!'), "3210",
     ("RpK.CVOK.DRH.KVsF", "pOR.KCVR.HTF.VbK", "RpF.VOcC.rRD.KVF", "RpA.CRVF.DTC.VKRF")),
    (tr('개기월식'), tr('검은 달의 십자와 파동이 겹칩니다. 민트 사분면 또는 지금 X!'), "1230",
     ("TCH.OVCK.AZF.KZbF", "DTF.KOVC.TZp.VZKF", "HCT.CKZF.ZTp.KVZF", "TDCF.CVRZ.ZApF.ZKEF")),
)
BASIC = dict(s="storm", b="breath", r="rain", c="claws", p="pulse")
FIELDS = dict(H=tr('비단길'), D=tr('사선'), O=tr('달고리'), K=tr('십자뢰'), V=tr('갈림길'),
              T=tr('강물'), A=tr('파도섬'), C=tr('깃털발톱'), F=tr('용광로'), Z=tr('월식파'), E=tr('금환식'), R=tr('역류'))
ATTACK_NAMES = dict(FIELDS, s=tr('낙뢰'), b=tr('열풍'), c=tr('발톱'), p=tr('파동'), r=tr('깃털비'))
GIFTS = {"빛": tr('반사막 +0.06초'), "바람": tr('돌진 충전 -0.09초'), "샘": tr('최대 생명 +1')}
CHOICES = (("빛","샘"), ("바람","빛"), ("샘","바람")) * 3


@dataclass(frozen=True)
class Checkpoint:
    seal: int = 0
    gifts: tuple = ()
    life: int = 6

    @property
    def chapter(self):
        return self.seal // 4

    @property
    def reward(self):
        return len(self.gifts) < self.chapter < len(CHAPTERS)

    @property
    def maximum(self):
        return 6 + self.gifts.count("샘")

    @property
    def done(self):
        return self.seal == len(CHAPTERS)*4

    def advance(self, life):
        return Checkpoint(self.seal+1, self.gifts, min(self.maximum, life+3))

    def choose(self, index):
        gift = CHOICES[self.chapter-1][index]
        return Checkpoint(self.seal, self.gifts+(gift,), self.maximum+int(gift == "샘"))


def location():
    return Path(os.environ.get("ECLIPSE_HOME", Path.home()/".eclipse-tui")) / "moon-v1.json"


def load():
    try:
        data = json.loads(location().read_text(encoding="utf8"))
    except FileNotFoundError:
        return Checkpoint()
    try:
        n, gifts, life = data
        if type(n) is int and type(life) is int and isinstance(gifts, list):
            cp = Checkpoint(n, tuple(gifts), life)
            count = min(cp.chapter, len(CHOICES))
            if (0 <= n <= 4*len(CHAPTERS) and 1 <= life <= cp.maximum
                    and (len(gifts) == count or
                         (not cp.done and n%4 == 0 and len(gifts) == count-1))
                    and all(g in pair for g, pair in zip(gifts, CHOICES))):
                return cp
    except (TypeError, ValueError):
        pass
    raise ValueError("invalid checkpoint")


def save(cp):
    dest = location()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(json.dumps([cp.seal, cp.gifts, cp.life]).encode())
            out.close()
            tmp.replace(dest)
        finally:
            tmp.unlink(missing_ok=True)


class Pilgrimage(Battle):
    def __init__(self, cp):
        self.cp = cp
        self.name, self.lesson, order, scores = CHAPTERS[cp.chapter]
        self.order = [ROSTER[int(i)] for i in order]
        self.bars = scores[cp.seal%4].split(".")
        super().__init__(self.order[0], cp.life)
        self.hp = len(self.bars)
        self.phase = min(3, 1+cp.chapter//3)
        self.queue = self.bars[0]
        self.field = ""
        self.bonus = False
        self.active = 0.

    @property
    def forecast(self):
        if self.action in ("fire","flight") or self.field == "F":
            return tr('다음  ') + (self.order[5-self.hp].name if self.hp > 1 else tr('봉인 해방'))
        queue = self.queue[1:] if self.bonus else self.queue
        return tr('다음  ') + ATTACK_NAMES.get(queue[:1],tr('화염 반사'))

    def key(self, key):
        before = self.guard, self.cool
        super().key(key)
        if self.guard and not before[0]:
            self.guard += .06*self.cp.gifts.count("빛")
        if self.cool and not before[1]:
            if self.action == "mark" and self.field in ("A","Z") and self.timer <= PULSE_WINDOW:
                self.invulnerable = max(self.invulnerable, .46)
            self.cool -= .09*self.cp.gifts.count("바람")

    def attack(self):
        if self.bonus and self.queue:
            self.queue = self.queue[1:]
            self.bonus = False
        code, self.queue = self.queue[:1], self.queue[1:]
        self.serial += 1
        self.hit_this_attack = False
        self.action = BASIC.get(code, "mark" if code else "fire")
        self.duration = self.timer = (1.18, 1.03, .9)[self.phase-1]
        self.field = ""
        if self.action == "mark":
            self.returning = False
            self.field = code
            self.origin = self.target = self.x, self.y
            self.gap = 6
            self.sx = 1 if self.x < 84 else -1
            self.sy = 1 if self.y < 32 else -1
            self.duration = self.timer = 1.85 if code in "KCFZVE" else 1.52
        elif code:
            self.prepare_basic()

    def prepare_basic(self):
        self.aim = self.y
        self.lanes = [self.x+27*k for k in range(1-self.phase,self.phase)]
        self.target = self.x, self.y
        if self.action == "rain":
            self.target = self.x+(17 if self.x < 84 else -17), self.y
            self.gap = 10
        if self.action == "claws":
            self.gap = 7
        if self.action in ("claws","rain","pulse"):
            self.duration = self.timer = 1.4

    def offset(self, x, y):
        return (x-self.origin[0])*self.sx, (y-self.origin[1])*self.sy

    def zone(self, x, y):
        """0 danger, 1 safe, 2 shortcut. Shared by rendering and hit tests."""
        u, v = self.offset(x, y)
        f = self.field
        if f == "H":
            return abs(v-17) <= 9
        if f == "D":
            return abs(v+.65*u-17) <= 9
        if f == "R" and self.returning:
            return hypot(u,v) <= 10
        if f in ("O","R"):
            return 10 <= hypot(u,v) <= 25
        if f == "E":
            return 12 <= hypot(u,v) <= 28 and abs(u) > 6 and abs(v) > 6
        if f == "K":
            return abs(u) > 6 and abs(v) > 6
        if f == "V":
            if abs(u-18) <= 6 and abs(v-16) <= 6:
                return 2
            return abs(v-16) <= 9 and abs(u) <= 9
        if f == "T":
            center = 9 + (15*max(0, 1-self.timer/.8) if self.action == "surge" else 0)
            return abs(u-center) <= 9
        if f == "A":
            return hypot(u-17,v) <= 10
        if f == "C":
            return abs(u-17) <= 9 and not self.in_claws(x,y)
        if f == "F":
            return max(abs(u-16),abs(v-15)) <= 10
        if f == "Z":
            return u > 6 and v > 6
        raise ValueError(f)

    @property
    def hazard(self):
        if self.field:
            return not self.zone(self.x,self.y)
        return super().hazard

    @property
    def mouth(self):
        # Even at the left limit, leave room to see the gold parry cue.
        x, y = super().mouth
        if self.action in ("fire","surge"):
            x = min(self.x-15, x)
        return x, y

    def release(self):
        if self.action == "mark":
            self.action = "surge"
            self.timer = {"T": .8, "Z": .075, "A": .075, "F": .48}.get(self.field,.42)
        elif self.action == "surge" and self.field == "R" and not self.returning:
            self.returning = True
            self.action = "mark"
            self.duration = self.timer = .95
        elif self.action == "surge":
            if not self.hit_this_attack:
                self.dodges += 1
                self.bonus |= self.zone(self.x,self.y) == 2
            if self.field == "F":
                self.action = "fire"
                super().release()
            else:
                self.field = ""
                self.action, self.timer = "rest", .24
        else:
            previous = self.action
            super().release()
            if previous == "flight":
                self.field = ""

    def step(self, dt):
        returning = self.action == "flight" and (not self.shot or self.shot.reflected)
        if not self.result and self.action not in ("rest","recover") and not returning:
            self.active += dt
        super().step(dt)
        if self.result:
            return
        if (self.action == "surge" or (self.field == "F" and self.action == "flight"
                                      and self.shot and not self.shot.reflected)) and self.hazard:
            self.hit()

    def damage_boss(self):
        self.field = ""
        self.shot = None
        self.hp -= 1
        self.burst(*self.head, 52, 'gold')
        self.impact, self.freeze = .35, .09
        self.action, self.timer = 'rest', .42
        if not self.hp:
            self.result = "won"
        else:
            index = len(self.bars)-self.hp
            self.boss = self.order[index]
            self.queue = self.bars[index]


def field_signal(g):
    name = FIELDS[g.field]
    if g.field == "R" and g.returning:
        return tr('역류   중앙 복귀!') if g.hazard else tr('역류   중앙 안전')
    if g.field == "T":
        return name + (tr('   오른쪽으로 따라가기') if g.sx > 0 else tr('   왼쪽으로 따라가기'))
    if not g.hazard:
        if g.field == "F":
            return tr('용광로   멈춰서 반사 준비')
        if g.field == "V" and g.zone(g.x,g.y) == 2:
            return tr('금빛 방   다음 공격 생략')
        return name+tr('   안전 지대')
    if g.field in ("Z","A") and g.timer <= PULSE_WINDOW:
        return name+tr('   지금 X !')
    horizontal = tr('오른쪽') if g.sx > 0 else tr('왼쪽')
    vertical = tr('아래') if g.sy > 0 else tr('위')
    if g.field in ("H","D","V"):
        way = vertical
    elif g.field in ("K","F","Z","E"):
        way = horizontal+" + "+vertical
    else:
        way = horizontal
    return name+"   "+way+tr(' 민트길')
