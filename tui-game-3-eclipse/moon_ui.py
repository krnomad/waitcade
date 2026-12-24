"""Journey menus and checkpoint transitions."""
from waitcade_i18n import tr
from journey import CHAPTERS, GIFTS, CHOICES, Checkpoint, Pilgrimage, load, save
from pixels import ICE, GOLD, PEARL, RED, NIGHT, MIST, INK


class Journey:
    def __init__(self):
        self.error = ""
        self.report = ""
        try:
            self.cp = load()
        except (OSError, ValueError):
            self.error = tr('저장 읽기 실패 / 원본 보호 중, 임시 플레이')
            self.cp = Checkpoint()
        self.mode = "ending" if self.cp.done else "reward" if self.cp.reward else "ready"
        self.enter()

    def enter(self):
        cp = self.cp if not self.cp.done else Checkpoint(39,self.cp.gifts)
        self.battle = Pilgrimage(cp)
        if self.cp.done:
            self.battle.result = "won"
            self.battle.end = 1.5

    def checkpoint(self, cp):
        self.cp = cp
        if not self.error:
            try:
                save(cp)
            except OSError:
                self.error = tr('저장 실패 / 이번 실행에서만 진행')

    def key(self, key):
        if self.mode == "ending":
            if key == "n":
                self.mode = "new"
        elif self.mode == "new":
            if key == "space":
                self.report = ""
                self.checkpoint(Checkpoint())
                self.enter()
                self.mode = "ready"
            elif key == "esc":
                self.mode = "ending"
        elif self.mode == "reward":
            if key in ("1","2"):
                self.checkpoint(self.cp.choose(int(key)-1))
                self.report = tr('{0} 축복 획득   /   생명 모두 회복', tr(self.cp.gifts[-1]))
                self.enter()
                self.mode = "ready"
        elif key == "r" or (self.mode == "lost" and key == "space"):
            self.enter()
            self.mode = "play"
        elif self.mode == "ready" and key == "space":
            self.mode = "play"
        elif self.mode in ("pause","play") and key in ("p","esc"):
            self.mode = "pause" if self.mode == "play" else "play"
        elif self.mode == "play":
            self.battle.key(key)

    def update(self, dt):
        if self.mode != "play":
            return
        b = self.battle
        b.update(dt)
        if b.result == "lost":
            self.mode = "lost"
        elif b.result == "won":
            self.checkpoint(self.cp.advance(b.life))
            self.report = tr('봉인 해방!   회피 {0}회   생명 {1} > {2}', b.dodges, b.life, self.cp.life)
            if self.cp.done:
                b.end = 1.5
                self.mode = "ending"
            elif self.cp.reward:
                self.mode = "reward"
            else:
                self.mode = "ready"
                self.enter()

    def draw(self, c, panel):
        cp, b = self.cp, self.battle
        r = panel(c, 18, GOLD)

        def line(n, text, color=PEARL):
            c.center(r+n,text,color,NIGHT)

        line(1, tr('수호신 여정    /    봉인 해방  {0} / 40', cp.seal), GOLD)
        c.rect(c.w//2-20,2*r+5,40,1,0x493B66)
        c.rect(c.w//2-20,2*r+5,cp.seal,1,ICE)
        if self.mode == "ending":
            line(4,tr('개기월식의 끝    /    달의 귀환'),GOLD)
            line(6,tr('네 수호신이 별자리로 돌아갔다.'))
            line(8,tr('구름 너머, 첫 햇살이 붉은 목도리에 닿는다.'),ICE)
            line(11,tr('열 장의 여정을 모두 마쳤습니다.'))
            keys = tr('N 새 여정')
        elif self.mode == "new":
            line(6,tr('완주한 여정의 체크포인트를 처음으로 바꿀까요?'))
            keys = tr('SPACE 새로 시작    ESC 취소')
        elif self.mode == "reward":
            line(4, CHAPTERS[cp.chapter-1][0]+tr(' 해방   /   생명 모두 회복'), ICE)
            line(6,tr('다음 장   ')+CHAPTERS[cp.chapter][0])
            line(8,tr('여정이 끝날 때까지 남는 축복 하나를 고르세요.'))
            for i, gift in enumerate(CHOICES[cp.chapter-1]):
                line(10+i,f"{i+1}   {tr(gift)}   /   {GIFTS[gift]}",GOLD)
            keys = tr('1 또는 2 선택')
        else:
            state = {"lost":tr('실패'), "ready":tr('출발'), "pause":tr('일시정지')}[self.mode]
            line(4,tr('{0}장   {1}   /   봉인 {2}   /   {3}', cp.chapter + 1, b.name, cp.seal % 4 + 1, state),ICE)
            order = b.boss.title if len(set(b.order)) == 1 else " > ".join(x.name for x in b.order)
            line(6,order+tr('    불꽃 4회 반사'))
            line(8,b.lesson,GOLD)
            line(9,tr('방향키 이동    X 돌진    금색 신호에 SPACE 반사'),MIST)
            line(11,tr('시작 생명 {0}/{1}    봉인마다 +3    장 완료 시 축복', cp.life, cp.maximum) if cp.chapter < 9
                 else tr('시작 생명 {0}/{1}    마지막 봉인을 풀어 달을 되찾으세요', cp.life, cp.maximum))
            if self.mode == "lost":
                line(12,tr('같은 봉인의 첫 불꽃부터 다시 도전합니다.'),RED)
            elif self.mode == "pause":
                line(12,tr('M / Q 후 J로 이 봉인 처음부터 이어하기'),MIST)
            else:
                line(12,self.report or tr('M 또는 Q 후 J로 이 봉인부터 이어하기'),ICE)
            keys = {"lost":tr('SPACE 재도전'),"ready":tr('SPACE 출발'),"pause":tr('P 계속  R 봉인 재시작')}[self.mode]
        line(14, self.error or "    ".join(f"{tr(g)} {cp.gifts.count(g)}" for g in GIFTS),
             RED if self.error else MIST)
        c.center(r+16," "+keys+tr('    M 메뉴    Q 종료 '),INK,ICE)
