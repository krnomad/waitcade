"""Title, in-flight instruments, results, and a playable highlight reel."""
from waitcade_i18n import tr
from math import sin
import random

from guardians import DRAGON, ROSTER

from battle import Battle, LIVES, HEALTH, SPECIALS, PULSE_WINDOW
from effects import world
from journey import Pilgrimage, field_signal
from moon_ui import Journey
from pixels import Canvas, ICE, GOLD, RED, MIST, INK, NIGHT, PEARL, LILAC, width, mix

MIN_W, MIN_H = 72, 24
MAX_W, MAX_H = 160, 52
LETTERS = {
    'E': (31, 16, 16, 30, 16, 16, 31),
    'C': (15, 16, 16, 16, 16, 16, 15),
    'L': (16, 16, 16, 16, 16, 16, 31),
    'I': (7, 2, 2, 2, 2, 2, 7),
    'P': (30, 17, 17, 30, 16, 16, 16),
    'S': (15, 16, 16, 14, 1, 1, 30),
}


def title(c, g):
    t = g.t
    scale = 2 if c.w >= 112 and c.h >= 72 else 1
    y = c.h-12-7*scale
    c.rect(0, c.h-9, c.w, 9, INK)
    for layer in (1, 0):
        x = (c.w-45*scale)//2
        for letter in "ECLIPSE":
            cols = 3 if letter == "I" else 5
            for j, bits in enumerate(LETTERS[letter]):
                for i in range(cols):
                    if (bits >> (cols-1-i)) & 1:
                        u, v = x+i*scale, y+j*scale
                        color = mix(PEARL, 0xFF702F, (j/6)**1.7)
                        if (u+v-int(t*42))%(c.w+40) < 3:
                            color = 0xFFFFFF
                        if layer:
                            c.rect(u-1, v-1, scale+2, scale+3, INK)
                        else:
                            c.rect(u, v, scale, scale, color)
            x += (cols+2)*scale
    row = c.h//2-4
    c.center(row, f"<   {g.boss.name}   /   {g.boss.title}   >", g.boss.accent)
    c.center(row+1, tr('좌우로 보스 선택    /    ')+g.boss.lesson, MIST)
    c.center(row+2, tr(' J  수호신 여정 시작 / 이어하기 '), GOLD)
    c.center(row+3, tr(' SPACE  출격    B  랜덤 연전    V  데모    H  조작법    Q  종료 '),
             INK, mix(ICE, PEARL, .21+.19*sin(t*3)))


def signal(g):
    if isinstance(g, Pilgrimage):
        if g.field and g.action != "flight":
            return field_signal(g), ICE if not g.hazard else GOLD
        if g.bonus and g.action == "rest":
            return tr('금빛 방   다음 공격 생략'), GOLD
        if g.action in ("rest","recover") and not g.impact:
            return tr('{0}   불꽃을 반사해 봉인 해방', g.boss.name), PEARL
        if g.impact:
            return tr('봉인 균열!   남은 반사 ')+str(g.hp), GOLD
    if g.hurt:
        return tr('피격!  잠시 무적'), RED
    if g.counter:
        return tr('반사 성공!'), ICE
    if g.impact:
        return tr('명중!  {0} 체력 -1', g.boss.name), GOLD
    if g.near_fire and not (g.guard or g.recharge or g.dash):
        return tr('지금 SPACE !'), GOLD
    if g.action in ('rain','feathers'):
        if not g.hazard:
            return tr('깃털비   통로 안에 대기'), ICE
        way = tr('오른쪽') if g.target[0] > g.x else tr('왼쪽')
        return tr('깃털비   {0} 초록길로', way), ICE
    if g.action in ('claws','slash'):
        return (tr('발톱   위아래로 돌진 X') if g.hazard else tr('발톱   안전 지대')), LILAC
    if g.action in ('pulse','wave'):
        if g.invulnerable and g.timer <= PULSE_WINDOW:
            return tr('파동   통과 중'), ICE
        return (tr('파동   지금 X !') if g.timer <= PULSE_WINDOW else tr('파동   X 신호 대기')), ICE
    if g.action in ('storm', 'strike'):
        return (tr('낙뢰   좌우로 피하세요') if g.hazard else tr('낙뢰   안전 지대')), LILAC
    if g.action in ('breath', 'burn'):
        return (tr('열풍   위아래로 피하세요') if g.hazard else tr('열풍   안전 지대')), RED
    if g.guard:
        return tr('반사막 전개'), ICE
    if g.shot and g.recharge and not g.shot.reflected:
        return tr('반사막 충전 중   피하세요'), RED
    if g.shot and g.shot.reflected:
        return tr('반격 중'), ICE
    if g.action in ('fire','flight'):
        return tr('화염   가까이 오면 SPACE'), GOLD
    if g.phase == 3:
        return (tr('개기월식   최종 결전') if g.boss is DRAGON else g.boss.name+tr(' 각성   최종 결전')), RED
    return tr('화염을 반사해 달을 지켜라'), PEARL


def hud(c, g, demo, round_no=0):
    w, r = c.w, c.h//2-2
    c.rect(0, 0, w, 4, INK)
    c.rect(0, r*2, w, 4, INK)
    if isinstance(g, Pilgrimage):
        cp = g.cp
        c.text(1,0,tr('{0}장 {1}   봉인 {2}/4   {3}', cp.chapter + 1, g.name, cp.seal % 4 + 1, g.boss.name),g.boss.accent)
        c.text(w-15,0,tr('생명 {0}/{1}', g.life, cp.maximum),PEARL)
        c.text(1,1,tr('남은 반사 {0}회', g.hp),GOLD)
        c.text(19,1,g.forecast,ICE)
        c.text(w-20,1,tr('해방 {0}/40', cp.seal),MIST)
    else:
        c.text(1, 0, ' DEMO ' if demo else ' ECLIPSE ', INK, GOLD if demo else ICE)
        c.text(12, 0, f'PHASE 0{g.phase}', RED if g.phase == 3 else PEARL)
        if round_no:
            c.text(23, 0, tr('연전 {0}/{1}', round_no, len(ROSTER)), GOLD)
        c.text(1, 1, f'{g.boss.name} {g.hp}/{HEALTH}', g.boss.accent)
        span = (w-35)//HEALTH
        for i in range(HEALTH):
            x = 12+i*span
            c.rect(x, 2, span-1, 2, 0x392447)
            if i < g.hp:
                c.rect(x, 2, span-1, 1, 0xFF8755)
                c.rect(x, 3, span-1, 1, 0xD92B50)
        c.text(w-29, 0, tr('생명 {0}', g.life), PEARL)
        for i in range(LIVES):
            x = w-20+i*4
            shade = RED if i < g.life else 0x442543
            c.dot(x, 0, shade)
            c.dot(x+2, 0, shade)
            c.rect(x, 1, 3, 1, shade)
            c.dot(x+1, 2, shade)
        if round_no:
            c.text(32,0,tr(' J 여정 '),INK,GOLD)
    hint, color = signal(g)
    c.center(r, ' '+hint+' ', INK, color)
    if g.action in ('fire', 'breath', 'storm', 'mark') or g.action in SPECIALS:
        n = round((1-g.timer/g.duration)*(w//2-16))
        c.rect(w//2-15-n, r*2, n, 1, color)
        c.rect(w//2+15, r*2, n, 1, color)
    if demo:
        c.center(r+1, tr('자동 데모      SPACE  직접 플레이      M  메뉴      Q  종료'), MIST)
    else:
        c.text(1, r+1, tr('방향키/WASD 비행'), MIST)
        c.text(20, r+1, tr('SPACE 반사 ')+(tr('준비') if not g.recharge else f'{g.recharge:.1f}s'),
               MIST if g.recharge else ICE)
        c.text(39, r+1, tr('X 돌진 ')+(tr('준비') if not g.cool else f'{g.cool:.1f}s'),
               MIST if g.cool else ICE)
        c.text(w-16, r+1, tr('P 정지  Q 종료'), MIST)


def panel(c, height, accent):
    x = c.w//2-30
    y = (c.h//2-height)//2
    c.rect(x+1, 2*y+1, 60, height*2, INK)
    c.rect(x, 2*y, 60, height*2, NIGHT)
    c.rect(x, 2*y, 60, 1, 0x5A487C)
    c.rect(x+19, 2*y, 22, 1, accent)
    return y


def guide(c, pause, boss, rush):
    row = panel(c, 16, GOLD)
    c.center(row+2, tr('P A U S E    /    일시정지') if pause else tr('비 행   안 내'), GOLD, NIGHT)
    c.center(row+4, tr('방향키 또는 WASD로 오른쪽 하늘을 누비세요.'), PEARL, NIGHT)
    c.center(row+5, tr('방향을 고르고 X를 누르면 빠르게 돌진해요.'), PEARL, NIGHT)
    c.center(row+7, tr('주황 불덩이가 가까워져 금색 표시가 뜨면'), GOLD, NIGHT)
    c.center(row+8, tr('SPACE 한 번!  푸른 반사막이 불을 되돌려요.'), ICE, NIGHT)
    c.center(row+9, boss.name+'   '+boss.lesson, boss.accent, NIGHT)
    c.center(row+10, tr('연전은 승리마다 생명 +2. R은 첫 전투부터 다시 시작.') if rush else
             tr('불덩이만 반사할 수 있어요. 여섯 번 맞히면 승리!'), MIST, NIGHT)
    c.center(row+12, tr('  P  계속     R  재시작  ') if pause else tr('  SPACE  출격  '), INK, ICE)
    c.center(row+14, tr('M  메뉴      Q  종료'), MIST, NIGHT)


def results(c, g, demo):
    won = g.result == 'won'
    color = GOLD if won else RED
    r = panel(c, 11, color)
    c.center(r+2, tr('승리   /   달이 돌아왔다') if won else tr('패배   /   빛이 사라졌다'), color, NIGHT)
    c.center(r+4, tr('반사 {0}회     회피 {1}회     남은 생명 {2}', g.returns, g.dodges, g.life), PEARL, NIGHT)
    c.center(r+6, tr('하늘을 되찾았습니다.') if won else tr('금색 표시가 켜질 때 SPACE를 한 번 누르세요.'), MIST, NIGHT)
    c.center(r+8, tr(' SPACE  직접 플레이   M  메뉴   Q  종료 ') if demo else
             tr(' SPACE  다시 도전   M  메뉴   Q  종료 '), INK, ICE)


def relay_results(c, game):
    g = game.battle
    r = panel(c, 13, g.boss.accent)
    cleared = game.round_no - int(g.result != 'won')
    more = g.result == 'won' and cleared < len(game.order)
    title_text = tr('승리') if more else (tr('전원 격파!') if g.result == 'won' else tr('패배'))
    c.center(r+2, tr('랜덤 연전    /    {0}    {1} / {2}', title_text, cleared, len(game.order)), GOLD, NIGHT)
    c.center(r+4, ' > '.join(b.name for b in game.order), MIST, NIGHT)
    c.center(r+5, tr('{0}전   반사 {1}회    회피 {2}회    생명 {3}', g.boss.name, g.returns, g.dodges, g.life), PEARL, NIGHT)
    if more:
        boss = game.order[cleared]
        c.center(r+7, tr('다음 상대   {0}    /    생명 {1} > {2}', boss.name, g.life, min(LIVES, g.life + 2)), ICE, NIGHT)
        c.center(r+8, boss.lesson, boss.accent, NIGHT)
        keys = tr(' SPACE  다음 전투    M  메뉴    Q  종료 ')
    else:
        c.center(r+7, tr('네 수호신을 꺾고 달을 되찾았습니다.') if g.result == 'won' else
                 g.boss.lesson, g.boss.accent, NIGHT)
        keys = tr(' SPACE  같은 순서 재도전    B  새 연전    M  메뉴 ')
    c.center(r+10, keys, INK, ICE)


class Game:
    def __init__(self, demo=False, seed=None):
        self.quit = False
        self.rng = random.Random(seed)
        self.selected = 0
        self.last_opener = None
        self.start("demo" if demo else "title")

    def start(self, mode, order=(), round_no=0, life=LIVES):
        self.journey = None
        self.mode = mode
        self.order, self.round_no = order, round_no
        self.battle = Battle(order[round_no-1] if order else ROSTER[self.selected], life)
        self.reel = 0
        self.demo = mode == 'demo'

    def rush(self):
        order = list(ROSTER)
        self.rng.shuffle(order)
        if order[0] == self.last_opener:
            j = self.rng.randrange(1, len(order))
            order[0], order[j] = order[j], order[0]
        self.last_opener = order[0]
        self.start('play', tuple(order), 1)

    def key(self, key):
        if key == 'q':
            self.quit = True
        elif key == 'm':
            self.start('title')
        elif self.journey:
            self.journey.key(key)
            self.battle = self.journey.battle
        elif key == 'j' and not self.demo:
            self.journey = Journey()
            self.battle = self.journey.battle
            self.mode = 'journey'
        elif key == 'b' and self.mode in ('title','help','results'):
            self.rush()
        elif self.mode in ('title', 'help'):
            if key == 'space':
                self.start('play')
            elif key == 'v':
                self.start('demo')
            elif key in ('left','right') and self.mode == 'title':
                self.selected = (self.selected+(1 if key == 'right' else -1))%len(ROSTER)
                self.start('title')
            elif key in ('h', 'esc'):
                self.mode = 'help' if self.mode == 'title' else 'title'
        elif self.demo:
            if key == 'space':
                self.start('play')
            elif key == 'esc':
                self.start('title')
        elif (key == 'space' and self.mode == 'results' and self.order
              and self.battle.result == 'won' and self.round_no < len(self.order)):
            self.start('play', self.order, self.round_no+1, min(LIVES,self.battle.life+2))
        elif key == 'r' or (self.mode == 'results' and key == 'space'):
            self.start('play', self.order, 1 if self.order else 0)
        elif self.mode in ('play', 'pause') and key in ('p', 'esc'):
            self.mode = 'pause' if self.mode == 'play' else 'play'
        elif self.mode == 'play':
            self.battle.key(key)

    def update(self, dt):
        g = self.battle
        if self.journey:
            self.journey.update(dt)
            self.battle = self.journey.battle
        elif self.mode == 'title':
            g.t += dt*.65
        elif self.mode == 'play':
            g.update(dt)
            if g.result and g.end >= 1.25:
                self.mode = 'results'
        elif self.demo:
            # Cut repeated attacks, still simulating all collisions.
            speed = 1 if g.scene or g.result else 1.52
            g.update(dt*speed, True)
            if self.reel == 0 and g.hp == 5 and not g.impact:
                while g.phase == 1 and not g.result:
                    g.update(.025, True)
                self.reel = 1
            if self.reel == 1 and (g.action == 'recover' or
                                   (g.boss is not DRAGON and g.hp == 3 and not g.impact)):
                while g.serial < 4 and not g.scene and not g.result:
                    g.update(.025, True)
                self.reel = 2
            if g.result and g.end > 2.85:
                self.selected = (self.selected+1)%len(ROSTER)
                self.start('demo')

    def draw(self, w, rows):
        c = Canvas(w, rows)
        g = self.battle
        menu = self.mode in ('title','help')
        world(c, g, menu)
        if self.journey:
            if self.journey.mode == 'play':
                hud(c,g,False)
            else:
                self.journey.draw(c,panel)
        elif self.mode == 'title':
            title(c, g)
        elif self.mode in ('pause','help'):
            guide(c, self.mode == 'pause', g.boss, bool(self.order))
        elif self.mode == 'results' and self.order:
            relay_results(c, self)
        elif self.mode == 'results' or (self.demo and g.end > 1.25):
            results(c, g, self.demo)
        elif not (g.scene or g.result):
            hud(c, g, self.demo, self.round_no)
        return c
