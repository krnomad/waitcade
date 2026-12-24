"""Session, HUD and fixed-step clock shared by the terminal and GIF."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from expedition import Expedition, MISSIONS, ISLES, LEGS, TOTAL
from art import Canvas, scene, INK, DARK, GOLD, ICE, CREAM, RED, mix
from flight import Flight, DT, NAMES, LAST, FINISH, pilot, clamp

MIN_W, MIN_H, MAX_W, MAX_H = 80,24,160,48
TYPE = {
 'S':('01111','10000','10000','01110','00001','00001','11110'),
 'K':('10001','10010','10100','11000','10100','10010','10001'),
 'Y':('10001','10001','01010','00100','00100','00100','00100'),
 'H':('10001','10001','10001','11111','10001','10001','10001'),
 'O':('01110','10001','10001','10001','10001','10001','01110'),
}


def logo(c,t):
    z = 1 if c.w<94 else 2 if c.w<146 else 3
    h = 1 if c.h<62 else 2
    pitch = 6*z + 1
    x = (c.w-6*pitch-5*z-2)//2
    y = round(c.h*.07)
    for dx,dy,shade in ((0,3,INK),(0,2,0xB22F50),(0,0,None)):
        for i,ch in enumerate('SKYHOOK'):
            for j,row in enumerate(TYPE[ch]):
                for k,bit in enumerate(row):
                    if bit=='1':
                        u = x+i*pitch+k*z+(6-j)//3
                        col = mix(0xFFFFFF,0xFFCC6D,j/6)
                        if abs(u-(t*48)%(c.w+36))<5:
                            col = 0xFFFFFF
                        c.rect(u+dx,y+j*h+dy,z,h,shade or col)
    c.center((y+h*7+5)//2,'  09   /   구름 위의 질주  ',GOLD)


class Game:
    def __init__(self,demo=False,records=None):
        self.clock = self.acc = 0.
        self.screen = 'title'
        self.best = self.chain = 0
        self.records = records
        self.save_error = False
        self.route_path = records.with_name('.skyhook-expedition.json') if records else None
        self.checkpoint = None
        self.route_error = False
        self.trophy = 0
        if records:
            try:
                saved = json.loads(self.route_path.read_text(encoding='utf8'))
                if type(saved['best']) is int and 0<=saved['best']<10**9:
                    self.trophy = saved['best']
                if saved['camp'] is not None:
                    Expedition.restore(saved['camp'])
                    self.checkpoint = saved['camp']
            except (ValueError,TypeError,KeyError,OSError,OverflowError):
                pass
            try:
                data = json.loads(records.read_text(encoding='utf8'))
                score,combo = data['score'],data['combo']
                if type(score) is int and 0<=score<1000000 and type(combo) is int and 0<=combo<=LAST+1:
                    self.best,self.chain = score,combo
            except (ValueError,TypeError,KeyError,OSError):
                pass
        self.record = self.quit = self.demo = False
        self.f = Flight()
        if demo:
            self.start(True)

    def finish(self):
        if self.demo or self.reported:
            return
        self.reported = True
        if self.f.expedition:
            if self.f.mode=='won':
                self.trophy = max(self.trophy,self.f.score)
                self.camp(None)
            return
        self.record = self.f.score>self.best
        if not (self.record or self.f.best_combo>self.chain or self.save_error):
            return
        self.best = max(self.best,self.f.score)
        self.chain = max(self.chain,self.f.best_combo)
        self.save_error = not self.write(self.records,dict(score=self.best,combo=self.chain))

    def camp(self,data):
        self.checkpoint = data
        self.route_error = not self.write(self.route_path,dict(best=self.trophy,camp=data))

    @staticmethod
    def write(path,data):
        if path:
            temp = None
            try:
                with NamedTemporaryFile('w',dir=path.parent,delete=False) as out:
                    temp = Path(out.name)
                    json.dump(data,out)
                temp.replace(path)
            except OSError:
                return False
            finally:
                if temp:
                    try:
                        temp.unlink(missing_ok=True)
                    except OSError:
                        pass

        return True

    def embark(self,retry=False):
        self.screen = 'play'
        self.demo = self.reported = False
        self.acc = 0.
        if self.checkpoint:
            self.f = Expedition.restore(self.checkpoint)
            if retry:
                self.f.combo = 0
        else:
            self.f = Expedition()
            self.f.tap()
        self.f.pending = None

    def save_pending(self):
        # A catch can be immediate or triggered later by a buffered Space.
        if self.f.expedition and self.f.pending:
            self.camp(self.f.pending)
            self.f.pending = None

    def start(self,demo=False):
        self.screen = 'play'
        self.reported = False
        self.acc = 0.
        self.demo,self.record = demo,False
        self.f = Flight()
        self.f.tap()

    def key(self,k):
        if k=='q':
            self.quit = True
        elif k=='e' and self.screen=='title':
            self.embark()
        elif self.f.expedition and (k=='r' or k==' ' and self.f.over):
            self.embark(True)
        elif k=='m':
            self.screen,self.f,self.demo = 'title',Flight(),False
        elif k=='v':
            self.start(True)
        elif k=='r':
            self.start()
        elif k=='p' and self.screen!='title' and not self.f.over:
            self.screen = 'play' if self.screen=='pause' else 'pause'
        elif k==' ' and self.screen!='pause':
            if self.demo or self.screen=='title' or self.f.over:
                self.start()
            elif self.f.mode in ('air','swing'):
                self.f.tap()
                self.save_pending()
                if self.f.over:
                    self.finish()

    def update(self,dt):
        if self.screen=='pause':
            return
        self.clock += dt
        if self.screen=='title':
            return
        self.acc += dt
        f = self.f
        while self.acc+1e-12>=DT/f.rate:
            self.acc -= DT/f.rate
            if self.demo and pilot(f,6,{5:6,10:-5,15:5,19:5}.get(f.i,0)):
                f.tap()
            f.step()
            self.save_pending()
            if f.over:
                if self.demo:
                    if f.end>2.6:
                        self.start(True)
                        return
                else:
                    self.finish()

    def draw(self,w,h,scenery=None):
        c = Canvas(w,h)
        title = self.screen=='title'
        f = self.f
        scene(c,f,self.clock if title else f.t,title,scenery)
        if title:
            logo(c,self.clock)
            c.rect(0,c.h-10,w,10,INK)
            route = '군도 원정 시작' if not self.checkpoint else f"원정 이어하기  {len(self.checkpoint['routes'])}/{TOTAL}"
            c.center(h-5,f' E  {route}    /    약 20분    최고 {self.trophy} ',INK,GOLD)
            c.center(h-4,' SPACE   첫 고리에 연결   /   22고리 ',INK,ICE)
            c.center(h-3,'금빛이 되면 다시 Space로 놓으세요',GOLD)
            c.center(h-1,f'V  자동 데모     최고 {self.best:06d}     Q  종료')
            return c
        c.rect(0,0,w,4,INK)
        c.rect(0,c.h-6,w,6,INK)
        if f.expedition:
            self.route_hud(c,w,h)
            if f.over or self.screen=='pause':
                return c
        else:
            s = f.ring.stage
            tag = 'DEMO' if self.demo else 'SKYHOOK'
            c.text(1,0,f' {tag} ',INK,GOLD if self.demo else ICE)
            c.text(11,0,f'0{s+1}  {NAMES[s]}',CREAM)
            c.center(0,f'{int(f.x):4d} / {FINISH} m')
            c.text(w-27,0,f'COMBO {f.combo:02d}    SCORE {f.score:06d}',GOLD)
            c.text(1,1,f'{f.speed*3.6:3.0f} km/h    {f.t:05.2f} s',ICE)
            c.text(w-27,1,f'BEST {self.best:06d}  P 정지 Q 종료',0xB8BDE2)
            if w>=100:
                c.text(w-37,1,f'별 {len(f.stars)}/5',GOLD)
            for i in range(LAST+1):
                spacing = 2 if w>=100 else 1
                c.rect(w//2-(LAST+1)*spacing//2+spacing*i,2,1,2,
                       ICE if i<f.i else GOLD if i==f.i else 0x555471)
        if f.over or self.screen=='pause':
            mid = h//2
            c.rect(w//2-31,2*mid-10,62,21,INK)
            c.rect(w//2-31,2*mid-10,62,1,ICE if f.mode!='lost' else RED)
            c.rect(w//2-31,2*mid+10,62,1,DARK)
            if self.screen=='pause':
                c.center(mid-3,' P A U S E   /   일시정지 ',GOLD)
                c.center(mid-1,'청록색 고리에 연결하고 금빛에 놓으세요')
                c.center(mid+1,'Space는 한 번씩 짧게',ICE)
                c.center(mid+3,'P  계속     R  재시작     M  타이틀     Q  종료')
            else:
                win = f.mode=='won'
                c.center(mid-4,' F I N I S H    /    완주 ' if win else ' 추락 ',INK,GOLD if win else RED)
                c.center(mid-2,f'최고 속도 {f.peak*3.6:.0f} km/h   /   {f.t:.2f} 초' if win else f.reason)
                c.center(mid,f'{int(f.x)} m   별 {len(f.stars)}/5   PERFECT {f.perfect}   최대 콤보 {f.best_combo}',ICE)
                c.center(mid+1,f'점수 {f.score:06d}    최고 {self.best:06d}    최고 콤보 {self.chain}')
                if self.demo:
                    c.center(mid+2,'자동 데모   /   기록 제외',GOLD)
                elif self.record:
                    c.center(mid+2,'NEW RECORD',GOLD)
                if self.save_error:
                    c.center(h-2,'저장 실패   /   이번 실행에서만 기록을 유지합니다',RED)
                c.center(mid+4,'Space  다시 도전     M  타이틀     Q  종료',GOLD)
            return c
        if f.mode=='swing':
            hot = f.cue>=0
            color = GOLD if hot else CREAM
            msg = 'SPACE  놓기' if hot else '연결 성공   /   금빛에 Space'
            if f.expedition and f.fork and 6<=f.delta<=16:
                msg,color = 'SPACE  별길',ICE
            if f.delta>(25 if f.i<4 else 20):
                msg,color = '늦었어요   /   SPACE  놓기',RED
            if f.i==f.last:
                msg = '마지막 도약   ' + msg
            n = min(44,w-28)
            x = (w-n)//2
            y = c.h-3
            c.rect(x,y,n,1,0x565380)
            marker = lambda d: x+round((clamp(d,-90,36)+90)*(n-1)/126)
            c.rect(marker(-f.window),y,marker(f.window)-marker(-f.window)+1,1,GOLD)
            if f.expedition and f.fork:
                c.rect(marker(6),y,marker(16)-marker(6)+1,1,ICE)
            c.rect(marker(f.delta),y-1,1,3,0xFFFFFF)
        elif f.mode=='launch':
            color,msg = GOLD,'SKYHOOK   /   구름 돌파' if f.rate<.9 else '마지막 비행'
        elif f.mode=='run':
            color,msg = ICE,'착지 성공   /   결승선으로'
        elif f.target:
            color,msg = ICE,'SPACE  연결'
        else:
            color,msg = CREAM,'청록색 고리를 기다리세요'
        c.center(h-3,'  '+msg+'  ',INK,color)
        if f.flash:
            c.text(2,h-2,f.grade,GOLD if f.combo else RED)
        elif f.mode=='swing' and f.i==f.last:
            c.text(2,h-2,'도시 붕괴',RED)
        elif f.mode=='swing':
            c.text(2,h-2,f'#{f.i+1:02d}',ICE)
        if f.spark:
            c.text(2,h-1,'별 +500',ICE)
        if f.expedition and f.fork and f.mode=='swing':
            c.center(h-1,'금빛 안전로  /  민트색 별길 34~44도',ICE)
        if self.demo:
            c.text(w-12,h-2,'Space 시작',ICE)
        elif f.mode=='swing':
            angle = f.aim+round(f.delta) if f.expedition and f.fork else f.aim
            c.text(w-12,h-2,f'{angle:2d} deg',GOLD)
        elif f.mode=='air' and f.flash and f.combo:
            c.text(w-12,h-2,'가속 비행',GOLD)
        return c

    def route_hud(self,c,w,h):
        f = self.f
        n,s = f.leg,f.region
        nxt = ISLES[s+1][0] if s+1<len(ISLES) else '왕관 착지대'
        location = '결승' if n==TOTAL else f'{n%LEGS+1}/{LEGS}'
        c.text(1,0,f' 원정 {s+1:02d}  {ISLES[s][0]}  {location} ',INK,ICE)
        c.center(0,f'{int(f.x):5d} / {f.finish} m')
        c.text(w-27,0,f'콤보 {f.combo:03d}  점수 {f.score:08d}',GOLD)
        c.text(1,1,f'별 {len(f.stars)}  인장 {f.seals}  {int(f.t)//60:02d}:{int(f.t)%60:02d}')
        c.center(1,'다음  '+nxt,ICE)
        c.text(w-23,1,'P 정지  R 복귀  Q 종료')
        if self.route_error:
            c.center(2,'저장 실패 / 실행 중에만 복귀 가능',RED)
        elif f.mode in ('launch','run','won'):
            c.center(2,f'착지 보상 +{f.prize}',GOLD)
        elif f.i==f.last:
            c.center(2,'왕관 도약  /  금빛 중앙에서 놓기',GOLD)
        elif f.fork:
            c.center(2,'분기점  /  안전로 11고리  또는  별길 9고리',GOLD)
        elif f.i==0:
            c.center(2,'첫 항로  /  금빛에 놓고 청록색에 연결',GOLD)
        else:
            high = f.routes[-1:]=='1'
            route = '별길' if high else '안전로'
            target = min(f.last,f.i+int(f.mode=='swing'))
            wind,lift = f.weather[target]
            notes = ['순풍' if wind>0 else '역풍' if wind else '', '상승' if lift else '']
            if f.rails[target]:
                notes.append('이동' if s<5 else '이동 21m 안쪽 인장')
            if f.mode=='air':
                notes.append(f'{max(0,int(f.ring.x-f.x+.999))}m')
            info = '  '.join(filter(None,notes)) or '잔잔한 하늘'
            c.center(2,f'{route}  /  다음 거점까지 {f.gates[len(f.routes)]-f.i}고리  /  {info}',ICE)
        if f.until>f.t:
            c.text(w-16,h-1,f.notice,GOLD)
        if not f.fork or f.mode!='swing':
            objective,goal = MISSIONS[s]
            c.center(h-1,f'휘장 {f.badges}   {objective} {f.progress}/{goal}',GOLD)
        if not f.over and self.screen!='pause':
            return
        mid = h//2
        c.rect(w//2-33,2*mid-10,66,21,INK)
        c.rect(w//2-33,2*mid-10,66,1,ICE if f.mode!='lost' else RED)
        if self.screen=='pause':
            c.center(mid-4,'군도 원정   /   일시정지',GOLD)
            c.center(mid-2,'청록색에 연결  /  금빛에 놓기  /  분기 민트색은 별길')
            c.center(mid,'이동 고리는 잡으면 정지  /  후반 21m 안쪽 연결 +800',ICE)
            c.center(mid+2,'분기점 연결 시 저장  /  R 복귀 시 콤보 초기화')
            c.center(mid+4,'P 계속    R 거점    M 타이틀    Q 종료',GOLD)
        elif f.mode=='lost':
            c.center(mid-3,'추락  /  가까운 거점에서 다시 출발',RED)
            c.center(mid-1,f.reason)
            c.center(mid+1,f'복귀 지점  {len(self.checkpoint["routes"]) if self.checkpoint else 0} / {TOTAL}   도착한 항로까지 보상 유지',ICE)
            c.center(mid+4,'Space 재도전    M 타이틀    Q 종료',GOLD)
        else:
            c.center(mid-4,'새벽 왕관에 착지  /  열 섬을 모두 이었습니다',INK,GOLD)
            c.center(mid-2,f'{f.finish} m   {f.t:.1f}초   별길 {f.routes.count("1")}회   최대 콤보 {f.best_combo}')
            c.center(mid,f'휘장 {f.badges}/10  별 {len(f.stars)}  인장 {f.seals}  결승 비행 +{f.prize}',ICE)
            c.center(mid+2,f'원정 점수 {f.score}    최고 {self.trophy}')
            c.center(mid+4,'Space 새 원정    M 타이틀    Q 종료',GOLD)
