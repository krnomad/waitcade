"""Keyboard navigation, racing HUD and menus."""
from dataclasses import replace
from math import ceil, sin

from art import (Canvas, BLUE, GOLD, INK, MINT, PANEL, PINK, SOFT, WHITE,
                 highway, logo, mix, width)
from race import LENGTHS, Race
from tour import END, MISSIONS, STAGES, TUNES, Progress, Tour, TourSave

MIN_W, MIN_H = 72, 24


def keys(c, row, pairs):
    total = sum(width(key)+width(label)+3 for key, label in pairs)+3*(len(pairs)-1)
    x = (c.w-total)//2
    for key, label in pairs:
        c.text(x, row, ' '+key+' ', INK, MINT)
        x += width(key)+3
        c.text(x, row, label, WHITE, INK)
        x += width(label)+3


def panel(c, rows):
    x, row = c.w//2-25, (c.h//2-rows)//2
    c.rect(x+1, row*2+1, 50, rows*2, INK)
    c.rect(x, row*2, 50, rows*2, PANEL)
    for i, color in enumerate((MINT, GOLD, PINK)):
        c.rect(x+17*i, row*2, 16 if i==2 else 17, 1, color)
    return row


def menu(c, t, records, save):
    logo(c, max(2, c.h//6-6))
    row = c.h//2-5
    c.rect(0, row*2, c.w, 10, INK)
    i = save.progress.index
    action = f"이어하기 {i//3+1}-{i%3+1}" if 0 < i < END else "시작  약 20분"
    c.center(row, f"  T   투어 챔피언십   /   {action}  ", INK, GOLD)
    c.center(row+2, "  SPACE   타임 레이스  ", INK, mix(MINT, WHITE, .2+.2*sin(4*t)), -13)
    c.center(row+2, "  F   자유 주행  ", WHITE, BLUE, 13)
    c.center(row+4, f"최고 점수  {records.best:,}      |      Q  종료", GOLD)


def hud(c, g, countdown):
    w, row = c.w, c.h//2-3
    c.rect(0, 0, w, 4, INK)
    tour = isinstance(g, Tour)
    if tour:
        p = g.progress
        c.text(1, 0, f" {g.region+1}/8-{g.stage+1} ", INK, MINT)
        c.text(9, 0, g.name)
        c.center(0, g.objective, GOLD if g.free or g.time > 8 else PINK)
        score = f"{p.rank}위 {p.points}점"
        c.text(w-width(score)-1, 0, score, MINT)
        c.text(1, 1, f"{ceil(g.left):4}m  {g.surface}  {TUNES[p.tune]}", SOFT)
        route = ("산길" if p.branch < 0 else "대로") if p.branch else "분기"
        c.text(w-16, 1, f"{route}  관문 {p.index+1:02}/{END}", SOFT)
        c.rect(23, 2, w-41, 1, BLUE)
        c.rect(23, 2, round((w-41)*g.distance/g.length), 1, PINK)
        if g.gates and g.gates[0][0]-g.distance < 310:
            pos, side = g.gates[0]
            direction = "왼쪽 <<<" if side < 0 else ">>> 오른쪽"
            c.center(2, f" {direction}  +4초  {ceil(pos-g.distance)}m ", INK, MINT)
    else:
        c.text(1, 0, f" {g.stage+1}/3 ", INK, MINT)
        c.text(8, 0, g.road)
        timer = "자유 주행" if g.free else f"TIME  {ceil(g.time):02d}"
        c.center(0, timer, GOLD if g.time > 8 else PINK)
        score = f"{g.score:,} 점"
        c.text(w-width(score)-2, 0, score, MINT)
        c.text(2, 1, f"남은 거리 {ceil(g.left):4} m", SOFT)
        c.rect(21, 2, w-34, 1, BLUE)
        c.rect(21, 2, round((w-34)*g.local/LENGTHS[g.stage]), 1, PINK)
        c.text(w-11, 1, f"추월 {g.passes:2}", SOFT)
    if countdown > 0:
        c.center(4, f"  READY   {ceil(countdown)}  ", INK, GOLD)
    elif tour and g.fork:
        c.center(3, " < 산길 +1 ", INK, GOLD if g.x < 0 else SOFT, -7)
        c.center(3, " 대로 추월 > ", INK, MINT if g.x >= 0 else SOFT, 7)
    elif g.fork:
        c.center(3, " < 붉은 협곡 ", INK if g.x < 0 else SOFT, GOLD if g.x < 0 else PANEL, -8)
        c.center(3, " 네온 항구 > ", INK if g.x >= 0 else SOFT, MINT if g.x >= 0 else PANEL, 8)
    elif g.offroad:
        c.center(3, "  도로 밖!  " + ("오른쪽으로 >  " if g.x < 0 else "< 왼쪽으로  "), WHITE, INK)
    elif g.message_time:
        c.center(3, f"  {g.message}  ", GOLD, INK)
    elif g.elapsed < 1.5:
        c.center(3, "  GO!  자동 가속  ", INK, MINT)
    elif abs(g.curve(80)) > .32:
        c.center(3, "  <<< 좌회전  " if g.curve(80)<0 else "  우회전 >>>  ", INK, GOLD)
    merging = min((car for car in g.cars if car.signal), key=lambda car: car.gap, default=None)
    if merging:
        c.text(1, 3, " 앞차 이동 " + ("<<< " if merging.signal < 0 else ">>> "), INK, GOLD)
    if g.skid:
        c.text(w-19, 3, " 기름! 미끄러짐 ", INK, PINK)
    elif g.slick:
        gap, lane = g.slick
        label = ("왼쪽", "중앙", "오른쪽")[lane+1]
        warning = f" 기름 {label} {ceil(gap):3}m "
        c.text(w-1-width(warning), 3, warning, INK, PINK)
    c.rect(0, row*2, w, 6, INK)
    c.text(2, row, f"{int(g.speed):3} km/h", MINT if g.boost else WHITE)
    length = w-44
    fill = round(g.speed/290*length)
    c.rect(13, 2*row, length, 2, BLUE)
    for x in range(0, fill, 3):
        c.rect(13+x, 2*row, min(2,fill-x), 2, MINT if x < length*.75 else PINK)
    c.text(w-28, row, "NITRO", GOLD)
    c.rect(w-21, 2*row, 11, 2, BLUE)
    c.rect(w-21, 2*row, round(11*(g.boost/2.4 if g.boost else g.nitro/100)), 2, GOLD)
    if g.skid or g.impact or g.offroad:
        status = "SLIP!" if g.skid else "LOCK"
    else:
        status = "BOOST" if g.boost else "READY" if g.nitro==100 else f"{g.nitro:3}%"
    c.text(w-7, row, status, GOLD)
    if tour:
        next_goal = MISSIONS[STAGES[g.region][4][g.stage+1]] if g.stage < 2 else (
            "시상식" if p.index == END-1 else "정비소")
        reward = f"직전 +{p.last}점" if p.index else "추월로 충전"
        hint = {"시":"민트 관문 +4초", "전":"금빛 루나보다 먼저 도착",
                "추":"목표 대수 추월 후 통과", "결":"루나를 앞서세요  점수 2배"}[g.goal]
        c.center(row+1, f"{reward}   |   {hint}   |   다음 {next_goal}", SOFT)
    keys(c, row+2, [("← →","조향"), ("↑","가속"), ("↓","제동"), ("SPACE","부스트"), ("P","정지")])


def pause(c, tour=False):
    r = panel(c, 15)
    c.center(r+2, "P A U S E   /   일시정지", GOLD)
    c.center(r+4, "방향키 또는 WASD로 운전하세요.")
    c.center(r+5, "가속을 놓으면 시속 190 km로 달려요.", SOFT)
    c.center(r+6, "추월하면 부스트가 충전돼요.", SOFT)
    c.center(r+7, "산길은 급커브, 대로는 교통량이 늘어요." if tour else "첫 관문에서 차의 위치로 경로를 골라요.", SOFT)
    c.center(r+8, "노란 방향지시등 쪽으로 앞차가 이동해요.", GOLD)
    c.center(r+9, "분홍색 경고에 나온 기름 차선을 피하세요.", PINK)
    c.center(r+11, "  P   계속 주행  ", INK, MINT)
    c.center(r+13, "R  구간 재시도    M  메뉴    Q  종료" if tour else "R  재시작     M  메뉴     Q  종료", WHITE)


def results(c, g, records, best):
    r = panel(c, 14)
    c.center(r+2, " F I N I S H  /  완주! " if g.won else " T I M E   U P  /  시간 종료 ", INK,
             MINT if g.won else PINK)
    c.center(r+4, f"{g.score:,} 점" + ("    NEW BEST!" if best else ""), GOLD)
    c.center(r+5, f"{g.distance/1000:.2f} km    {g.elapsed:.1f}초")
    c.center(r+6, f"추월 {g.passes}    충돌 {g.hits}    미끄러짐 {g.spills}")
    c.center(r+7, "노을 해안" + (f" > {g.route}" if g.route else "") +
             (" > 새벽 대교" if g.stage==2 else ""), SOFT)
    note = "자유 주행은 기록에 포함되지 않아요" if g.free else f"최고 점수  {records.best:,}"
    if records.error and not g.free:
        note = "기록 파일을 저장하지 못했어요"
    c.center(r+9, note, SOFT)
    c.center(r+11, " SPACE  다시 달리기     M  메뉴     Q  종료 ", INK, MINT)


def standings(c, p, row):
    for i, (name, score) in enumerate(p.table, 1):
        c.text(c.w//2-10, row+i, f"{i}위    {name}", MINT if name == "나" else SOFT)
        c.text(c.w//2+4, row+i, f"{score:3}점", GOLD)


def tour_panel(c, mode, g, save):
    p = save.progress
    r = panel(c, 19)
    if mode == 'retry':
        reason = "시간 초과" if g.time <= 0 else "추월 부족" if g.passes < g.target and g.goal in "추결" else "루나가 먼저 도착했어요"
        c.center(r+2, f" {g.name}  /  {reason} ", INK, PINK)
        c.center(r+4, g.objective, GOLD)
        c.center(r+6, "추월로 충전하고 직선에서 부스트를 쓰세요.")
        c.center(r+7, "민트색 관문 방향으로 치우쳐 달리면 +4초", SOFT)
        standings(c, p, r+8)
        c.center(r+15, f" SPACE  {g.region+1}-{g.stage+1} 구간 재시도 ", INK, MINT)
    elif mode == 'pit':
        name, _, lengths, _, goals, surface, _ = STAGES[p.index//3]
        c.center(r+1, f" {g.name} 완주  /  마지막 구간 +{p.last}점 ", INK, GOLD)
        standings(c, p, r+2)
        c.center(r+8, f"다음  {p.index//3+1}/8  {name}  {sum(lengths)/1000:.1f}km  {surface}", MINT)
        c.center(r+9, " > ".join(MISSIONS[k] for k in goals), SOFT)
        c.center(r+11, "다음 지역 정비 선택" + ("   결승 점수 2배" if p.index==END-3 else ""), GOLD)
        c.center(r+12, "1   접지   커브 밀림 28% 감소")
        c.center(r+13, "2   가속   가속력 45% 상승    ")
        c.center(r+14, "3   충전   추월 충전 +17%    ")
        c.center(r+15, "숫자 키로 선택하면 출발합니다", MINT)
    else:
        title = "투어 챔피언!" if p.rank == 1 else f"투어 완주  /  종합 {p.rank}위"
        c.center(r+2, f" {title} ", INK, GOLD)
        c.center(r+4, f"24개 관문   {int(p.seconds//60)}분 {p.seconds%60:04.1f}초")
        c.center(r+5, f"추월 {p.passes}대    충돌 {p.hits}회    결승 +{p.last}점", MINT)
        standings(c, p, r+7)
        c.center(r+14, "해안에서 대교까지, 해가 떠올랐습니다.", GOLD)
        c.center(r+15, "SUNSHIFT   /   FINISH", SOFT)
    c.center(r+17, "저장 실패  |  M 메뉴   Q 종료" if save.error else "M  메뉴     Q  종료", PINK if save.error else WHITE)


class Game:
    def __init__(self, records):
        self.records = records
        self.save = TourSave(records)
        self.quit = False
        self.mode = 'menu'
        self.t = 0.
        self.race = Race()

    def start(self, free):
        self.race = Race(free)
        self.mode = 'play'
        self.countdown = 2.
        self.t = 0.
        self.best = False

    def resume(self):
        p = self.save.progress
        if p.pit:
            self.race = Tour(replace(p, index=p.index-1))
            self.mode = 'pit'
            return
        self.race = Tour(p)
        self.mode = 'play'
        self.countdown = 2.
        self.t = 0.

    def key(self, key):
        if key == 'q':
            self.quit = True
        elif self.mode == 'menu':
            if key == 't':
                if self.save.progress.index == END:
                    self.save.progress = Progress()
                self.resume()
            elif key in ('space', 'f'):
                self.start(key == 'f')
        elif self.mode == 'play':
            if key in ('p', 'esc'):
                self.mode = 'pause'
            elif not self.countdown:
                self.race.key(key)
        elif key == 'm':
            self.mode = 'menu'
            self.t = 0.
            self.race = Race()
        elif self.mode == 'pause' and key in ('p', 'esc'):
            self.mode = 'play'
        elif self.mode == 'pit' and key in ('1','2','3'):
            self.save.save(replace(self.save.progress, tune=int(key)))
            self.resume()
        elif isinstance(self.race, Tour):
            if (self.mode, key) in (('pause','r'), ('retry','space')):
                self.resume()
        elif (self.mode == 'pause' and key == 'r') or (self.mode == 'results' and key == 'space'):
            self.start(self.race.free)

    def update(self, dt):
        if self.mode in ('menu','play'):
            self.t += dt
        if self.mode == 'play':
            wait = min(self.countdown, dt)
            self.countdown -= wait
            self.race.update(dt-wait)
            if self.race.done:
                if isinstance(self.race, Tour):
                    if not self.race.won:
                        self.mode = 'retry'
                        return
                    p = self.race.advance()
                    self.save.save(p)
                    if p.index == END:
                        self.mode = 'ending'
                    elif p.pit:
                        self.mode = 'pit'
                    else:
                        self.race = Tour(p)
                        self.race.tell(f"관문 +{p.last}점  /  {MISSIONS[self.race.goal]}", 2)
                    return
                self.mode = 'results'
                if not self.race.free:
                    self.best = self.race.score > self.records.best
                    self.records.record(self.race.score)

    def draw(self, w, h):
        c = Canvas(w, h)
        highway(c, self.race, self.t, self.mode == 'menu')
        if self.mode == 'menu':
            menu(c, self.t, self.records, self.save)
        elif self.mode == 'play':
            hud(c, self.race, self.countdown)
        elif self.mode == 'pause':
            pause(c, isinstance(self.race, Tour))
        elif self.mode in ('pit','retry','ending'):
            tour_panel(c, self.mode, self.race, self.save)
        else:
            results(c, self.race, self.records, self.best)
        if self.save.error and (self.mode == 'menu' or self.mode == 'play' and isinstance(self.race, Tour)):
            c.center(0 if self.mode == "menu" else 5, " 투어 저장 불가 ", WHITE, INK)
        return c
