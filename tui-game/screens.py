"""Game screens and input transitions."""
from waitcade_i18n import tr
from math import ceil, cos, sin
from art import (Canvas, BLUE, COLORS, GOLD, INK, MINT, PANEL, PINK, SOFT, WHITE,
                 boat, fish, landscape, logo, mix, star, width)
from ocean import DURATION, SPECIES, Trip

from voyage import Voyage, Watch, SEAS, LAYERS, ORDERS, GEAR, EFFECT, matches, target

MIN_W, MIN_H = 72, 24


def keys(c, row, pairs):
    total = sum(width(key)+width(label)+3 for key, label in pairs)+3*(len(pairs)-1)
    x = (c.w-total)//2
    for key, label in pairs:
        c.text(x, row, ' '+key+' ', INK, MINT)
        x += width(key)+3
        c.text(x, row, label, WHITE, INK)
        x += width(label)+3


def footer(c, pairs):
    c.rect(0, c.h-4, c.w, 4, INK)
    keys(c, c.h//2-1, pairs)


def panel(c, w, rows):
    x, row = (c.w-w)//2, (c.h//2-rows)//2
    c.rect(x+1, row*2+1, w, rows*2, INK)
    c.rect(x, row*2, w, rows*2, PANEL)
    c.rect(x, row*2, w, 1, BLUE)
    c.rect(x, row*2, w//4, 1, MINT)
    return x, row


def menu(c, t, book):
    w, h = c.w, c.h
    sea = h//2-5
    landscape(c, 0, sea, t, title=True)
    logo(c, (sea-13)//2, t)
    y = sea-4+round(.6*sin(2*t))
    boat(c, w//2+9, y, t)
    c.rect(w//2+9, y+1, 1, 8, WHITE)
    c.dot(w//2+9, y+9, PINK)
    row = (sea+8)//2
    for i in range(6):
        lane = i//2
        reverse = lane == 1
        phase = (0.16, 0.25, 0.09)[lane] + (i%2)*.56
        x = int((phase*(w+14)+t*(3+lane))%(w+14))-7
        if reverse:
            x = w-x
        v = sea+9+int((h-sea-17)*lane/2)+round(sin(i+t*1.6))
        fish(c, x, v, (0, 3, 4, 8, 5, 1)[i], t, reverse)
    c.rect(w//2-17, row*2, 34, 16, INK)
    c.rect(w//2-16, row*2-1, 32, 18, INK)
    action = tr('결말') if book.stage == 20 else tr('계속') if book.stage or book.losses else tr('시작')
    c.center(row+1, tr(' E   달빛 원정 {0}  {1}/20 ', action, book.stage), INK, GOLD)
    c.center(row+3, tr('  SPACE   60초 도전  '), INK, mix(MINT, WHITE, .28+.25*sin(3*t)))
    c.center(row+5, tr(' F   느긋한 낚시 '), WHITE, PANEL)
    c.center(row+7, tr('최고 {0:,}   도감 {1} / 9', book.best, book.found), SOFT, INK)
    footer(c, [("B", tr('물고기 도감')), ("Q", tr('종료'))])


def play(c, g, t):
    w, h = c.w, c.h
    sea = int(h*.32)
    dawn = 0 if g.calm else min(1, max(0, (18-g.remaining)/4))
    watch = isinstance(g, Watch)
    landscape(c, 4, sea, t, dawn, region=g.region if watch else 0)
    origin = sea+3
    scale = (h-6-origin)/30
    x = round(g.x*(w-1)/100)
    y = sea-4+round(.6*sin(t*2))
    tip = origin+round(g.line*scale)
    if not g.motion:
        for v in range(origin+3, h-6, 4):
            c.dot(x, v, 0x548CA4)
    for f in g.school:
        fx = round(f.x*(w-1)/100)
        fy = origin+round(f.depth*scale+.66*sin(t*2+f.kind+f.x*.09))
        fish(c, fx, fy, f.kind, t, f.speed < 0, hidden=watch and f.kind//3 < g.layer)
        if watch and g.hunt and f.kind == 8:
            for i in range(8):
                star(c, fx+round(8*cos(t*3+i*.785)), fy+round(3*sin(t*3+i*.785)), GOLD)
        if watch and matches(g.token, f.kind) and f.kind//3 >= g.layer:
            star(c, fx, fy-3, GOLD, True)
    boat(c, x, y, t, bool(g.hooked))
    c.rect(x, y+1, 1, tip-y, WHITE)
    if g.hooked:
        fish(c, x, tip, g.hooked.kind, t, g.hooked.speed < 0)
    else:
        c.dot(x, tip, PINK)
        c.dot(x-1, tip+1, GOLD)
        c.dot(x-2, tip, WHITE)
    if g.burst:
        when, bx, k = g.burst
        age = g.elapsed-when
        if age < .72:
            for i in range(13):
                px = round(bx*(w-1)/100+sin(i*8)*age*22)
                py = round(sea+2-(16+12*cos(i*7))*age+30*age**2)
                if py >= 4:
                    star(c, px, py, (WHITE, GOLD, COLORS[k][1])[i%3], age<.2 and i%3==0)
    c.rect(0, 0, w, 4, INK)
    c.text(2, 0, tr('{0:,} 점', g.score), GOLD, INK)
    label = tr('{0} 마리', sum(g.haul))
    c.text(w-2-width(label), 0, label, WHITE, INK)
    if g.calm:
        c.center(0, tr('느긋한 낚시'), MINT, INK)
    else:
        clock = ceil(g.remaining)
        c.center(0, f"{clock//60}:{clock%60:02}"+(tr('  보너스 x2') if g.fever else ""),
                 PINK if g.fever else WHITE, INK)
    if g.streak:
        c.text(2, 1, tr('연속 {0}  x{1}', g.streak, min(g.streak, 5)), MINT, INK)
    if g.calm:
        c.text(w-12, 1, tr('도감 {0}/9', g.book.found), SOFT, INK)
    if g.notice_time > 0:
        c.center(1, g.notice, GOLD if g.streak else SOFT, INK)
    elif not g.casts:
        c.center(1, tr('물고기를 조준하고 SPACE'), SOFT, INK)
    if not g.calm:
        c.rect(0, 4, w, 1, BLUE)
        c.rect(0, 4, round(w*g.remaining/DURATION), 1, PINK if g.fever else MINT)
    if watch:
        c.rect(0, h-6, w, 6, INK)
        label = f"{g.index+1}/20  {SEAS[g.region][0]}   {target(g.token)}  {g.progress}/{g.needed}"
        if g.hunt:
            label = tr('20/20  월식 해구   최종 황금용어  {0}/1', g.legend)
        label += tr('   진주 +{0}', g.reward) if g.won else ""
        label += tr('   조업 중') if g.active else tr('   감는 중') if g.motion < 0 else tr('   시계 멈춤')
        c.center(h//2-3, label, GOLD if g.won else WHITE, INK)
        extra = tr('대체 {0}/5', g.credit) if g.credit and not g.won else GEAR[g.route.gear]
        if g.index == 19 and not g.hunt:
            extra = tr('주문 후 마지막 15초에 황금용어 사냥')
        c.center(h//2-2, tr('↑ ↓  {0}부터 낚기    {1}', LAYERS[g.layer], extra), MINT, INK)
        keys(c, h//2-1, [("← →",tr('이동')),("SPACE",tr('감기') if g.motion==1 else tr('낚시')),("B",tr('도감')),("P",tr('정지'))])
        return
    footer(c, [("← →", tr('이동')), ("SPACE", tr('감기') if g.motion==1 else tr('낚시')),
               ("B", tr('도감')), ("P", tr('일시정지'))])


def pause(c, trip):
    calm = trip.calm
    _, r = panel(c, 46, 11)
    c.center(r+2, tr('잠시 쉬는 중'), GOLD)
    c.center(r+4, tr('줄을 내리고 물고기에 닿으면 성공!'))
    c.center(r+5, tr('줄이 내려갈 때도 움직일 수 있어요.'), SOFT)
    hint = tr('시간제한 없이 도감을 채워 보세요.') if calm else tr('연속 성공은 최대 5배, 마지막 15초는 2배')
    if isinstance(trip, Watch):
        hint = tr('메뉴로 가면 이번 조업 처음부터 재개해요')
    c.center(r+6, hint, MINT)
    keys(c, r+8, [("P", tr('계속')), ("M", tr('메뉴') if isinstance(trip, Watch) else tr('결과 보기'))])
    footer(c, [("B", tr('도감')), ("Q", tr('종료'))])


def guide(c, book, selected, t):
    x, r = panel(c, 64, 20)
    c.text(x+4, r+2, tr('물고기 도감'), MINT)
    if book.found == len(SPECIES):
        c.center(r+2, tr('도감 완성!'), GOLD)
    c.text(x+53, r+2, f"{book.found} / 9", GOLD)
    k = selected
    for i, species in enumerate(SPECIES):
        y = r+4+i+2*(i//3)
        seen = book.counts[i]
        color = COLORS[i][2] if seen else SOFT
        if i == k:
            c.rect(x+3, y*2, 21, 2, BLUE)
        c.text(x+4, y, ("> " if i==k else "  ")+f"0{i+1} ", color)
        c.text(x+9, y, species.name if seen else "???", WHITE if seen else SOFT)
    c.rect(x+26, (r+4)*2, 1, 26, BLUE)
    seen = book.counts[k]
    c.center(r+4, (tr('수면'), tr('중층'), tr('심해'))[k//3]+"  /  "+(tr('희귀') if k%3==2 else tr('일반')),
             GOLD if k%3==2 else SOFT, offset=13)
    fish(c, c.w//2+13, 2*(r+9), k, t, hidden=not seen, scale=2)
    c.center(r+13, SPECIES[k].name if seen else tr('아직 만나지 못했어요'), WHITE, offset=13)
    c.center(r+15, tr('{0}점    누적 {1}마리', SPECIES[k].points, seen), MINT, offset=13)
    c.center(r+18, SPECIES[k].note if seen else tr('그림자와 같은 물고기를 찾아보세요.'), SOFT)
    footer(c, [("↑ ↓", tr('선택')), ("B", tr('돌아가기'))])


def results(c, g, t):
    x, r = panel(c, 62, 20)
    c.center(r+1, tr('나의 달빛 낚시'), MINT)
    c.center(r+3, tr('{0:,} 점', g.score)+("   NEW BEST!" if g.record else ""), GOLD)
    caught = sum(g.haul)
    c.center(r+5, tr('성공 {0} / {1}     최장 연속 {2}     새 어종 {3}', caught, g.casts, g.longest, len(g.new)), WHITE)
    for k, n in enumerate(g.haul):
        u = x+11+(k%3)*20
        y = r+8+k//3*4
        fish(c, u, 2*y, k, t, hidden=not n)
        label = f"{SPECIES[k].name} {n}" if n else "-"
        c.text(u-width(label)//2, y+2, label, GOLD if k in g.new else SOFT)
    footer(c, [("SPACE", tr('한 번 더')), ("B", tr('도감')), ("M", tr('메뉴')), ("Q", tr('종료'))])


def chart(c, route, t):
    g = Watch(route)
    x, r = panel(c, 66, 20)
    c.center(r+1, tr('달빛 원정   {0} / 20    진주 {1}    {2:,}점', g.index + 1, route.pearls, route.total), GOLD)
    for i, (name, *_) in enumerate(SEAS):
        col = x+8+12*i
        c.text(col-width(name)//2, r+3, name, MINT if i == g.region else SOFT)
        for j in range(4):
            n = i*4+j
            c.rect(col-4+j*3, (r+4)*2, 2, 1, GOLD if n < g.index else MINT if n == g.index else BLUE)
    c.center(r+6, SEAS[g.region][0]+"   /   "+g.name+"    "+SEAS[g.region][1], MINT)
    sequence = " → ".join(SPECIES[ord(k)-97].name if k.isalpha() else target(k) for k in g.pattern)
    c.center(r+8, f"{sequence}   × {g.goal}", WHITE)
    kinds = [k for k in range(9) if matches(g.token, k)]
    for i,k in enumerate(kinds[:3]):
        fish(c, c.w//2+16*i-8*(min(3,len(kinds))-1), 2*(r+10), k, t)
    hint = tr('금빛 별을 노리세요 · 다른 물고기 5마리도 한 칸 인정')
    if g.pattern == "*":
        hint = tr('← → 로 배를 조준하고 SPACE로 낚아요 · 닿으면 자동 감기')
    elif g.pattern == "+":
        hint = tr('빈 바늘 없이 이어 잡기 · 성공한 최장 기록은 유지')
    elif g.index == 19:
        hint = tr('주문 완료 후 마지막 15초에 황금용어를 한 번 더 낚아요')
    c.center(r+12, hint, SOFT)
    c.center(r+13, tr('조준과 낚시로 60초 채우기 · ↑ ↓ 로 얕은 층 건너뛰기'))
    c.center(r+15, f"←   {GEAR[route.gear]}   →    {EFFECT[route.gear]}", GOLD)
    bonus = tr('재도전 보정 적용') if route.losses else tr('진주 10 / 20개에 바늘 강화')
    c.center(r+17, tr('보상 진주 1~3개   ·   {0}', bonus), MINT)
    footer(c, [("SPACE",tr('출항')), ("← →",tr('장비')), ("B",tr('도감')), ("M",tr('메뉴'))])


def report(c, g, route, t):
    _, r = panel(c, 64, 18)
    end = route.stage == 20
    title = tr('보름달에 돌아온 황금 비늘') if end else tr('주문 완료') if g.won else tr('미달 · 같은 조업에 다시 도전하세요')
    c.center(r+2, title, GOLD)
    fish(c, c.w//2, 2*(r+5), 8 if end else max(range(9), key=g.haul.__getitem__), t,
         hidden=not end and not sum(g.haul), scale=2)
    if end:
        c.center(r+8, tr('다섯 바다에 등불이 켜지고 고양이 선장은 귀항합니다.'))
        c.center(r+10, tr('20 / 20 완주    {0:,}점    진주 {1}개', route.total, route.pearls), MINT)
        c.center(r+12, tr('도감 {0}/9    원정 누적 어획 {1}마리', route.found, sum(route.catches)), SOFT)
        c.center(r+15, tr('새 원정을 시작해도 도감은 유지됩니다'), SOFT)
        footer(c, [("N",tr('새 원정')), ("B",tr('도감')), ("M",tr('메뉴')), ("Q",tr('종료'))])
        return
    result = tr('{0}  {1}/{2}   어획 {3}   최장 연속 {4}', g.name, g.progress, g.needed, sum(g.haul), g.longest)
    if g.hunt and not g.won:
        result = tr('마지막 15초에 황금용어를 잡아야 귀항할 수 있어요')
    c.center(r+8, result)
    c.center(r+10, tr('{0:,}점   진주 +{1}', g.score, g.reward) if g.won else tr('다음 시도에 바늘 판정 확대 · 주문 수 완화'), MINT)
    c.center(r+12, tr('다음 조업   {0}  /  {1}', SEAS[route.stage // 4][0], ORDERS[route.stage][0]), GOLD)
    c.center(r+15, tr('완료 {0}/20    진주 {1}개    누적 {2:,}점', route.stage, route.pearls, route.total), SOFT)
    footer(c, [("SPACE",tr('다음') if g.won else tr('재도전')), ("B",tr('도감')), ("M",tr('메뉴'))])


class Game:
    def __init__(self, book):
        self.book = book
        self.route = Voyage(book)
        self.mode = "menu"
        self.previous = "menu"
        self.trip = None
        self.selected = 0
        self.t = 0
        self.quit = False

    def key(self, key):
        if key == 'q':
            if self.trip:
                self.trip.finish()
            self.quit = True
        elif self.mode == "guide":
            if key in ('b', 'esc', 'space'):
                self.mode = self.previous
            elif key in ('left', 'right', 'up', 'down'):
                self.selected = (self.selected + (1 if key in ('right','down') else -1))%9
        elif key == 'b':
            self.previous, self.mode = self.mode, "guide"
        elif self.mode == "menu" and key == "e":
            self.mode = "report" if self.route.stage == 20 else "chart"
        elif self.mode in ("chart", "report"):
            v = self.route
            if key in ("esc", "m"):
                self.mode = "menu"
            elif self.mode == "chart":
                if key in ("left", "right"):
                    v.gear = (v.gear + (1 if key == "right" else -1)) % len(GEAR)
                elif key == "space":
                    self.trip = Watch(v)
                    v.save()
                    self.mode = "play"
            elif v.stage == 20:
                if key == "n":
                    v.stage = v.total = v.pearls = v.losses = 0
                    v.save()
                    self.mode = "chart"
            elif key == "space":
                self.mode = "chart"
        elif self.mode == "menu" and key in ("space", "f"):
            self.trip = Trip(self.book, calm=key=="f")
            self.mode = "play"
        elif self.mode == "play":
            if key in ("left", "right"):
                self.trip.move(1 if key=="right" else -1)
            elif key == "space":
                self.trip.cast()
            elif key in ("up", "down") and isinstance(self.trip, Watch):
                self.trip.change_layer(1 if key == "down" else -1)
            elif key in ("esc", "p"):
                self.mode = "pause"
        elif self.mode == "pause":
            if key in ("esc", "p", "space"):
                self.mode = "play"
            elif key == "m":
                self.trip.finish()
                self.mode = "menu" if isinstance(self.trip, Watch) else "results"
        elif self.mode == "results":
            if key in ("esc", "m"):
                self.mode = "menu"
            elif key == "space":
                self.trip = Trip(self.book, calm=self.trip.calm)
                self.mode = "play"

    def update(self, dt):
        self.t += dt
        if self.mode == "play":
            self.trip.update(dt)
            if self.trip.done:
                if isinstance(self.trip, Watch):
                    self.route.settle(self.trip)
                    self.mode = "report"
                else:
                    self.mode = "results"

    def draw(self, w, rows):
        c = Canvas(w, rows)
        if self.mode == "menu":
            menu(c, self.t, self.route)
        elif self.mode in ("play", "pause"):
            play(c, self.trip, self.trip.elapsed)
            if self.mode == "pause":
                c.labels.clear()
                pause(c, self.trip)
        else:
            landscape(c, 0, c.h//3, self.t)
            if self.mode == "guide":
                guide(c, self.route, self.selected, self.t)
            elif self.mode == "chart":
                chart(c, self.route, self.t)
            elif self.mode == "report":
                report(c, self.trip, self.route, self.t)
            else:
                results(c, self.trip, self.t)
        if self.book.error or self.route.error:
            c.rect(0, (rows-2)*2, w, 2, INK)
            c.labels = {pos: val for pos, val in c.labels.items() if pos[1] != rows-2}
            c.center(rows-2, tr('저장 실패 · 이번 실행에서만 기록됩니다'), PINK, INK)
        return c
