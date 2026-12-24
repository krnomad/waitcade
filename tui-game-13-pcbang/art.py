"""Night street, furniture, monitor games and people, in half-block pixels."""
from unicodedata import east_asian_width

BLACK, INK, NAVY, PANEL = 0x030510, 0x080c1c, 0x101833, 0x172443
WHITE, SOFT, DIM = 0xf1f7ff, 0xa6bcda, 0x637196
CYAN, GREEN, PURPLE, PINK = 0x38eeff, 0x5dffbe, 0xb393ff, 0xff67b7
GOLD, RED = 0xffd361, 0xff786b
TEAL, VIOLET, EDGE = 0x10506b, 0x47206d, 0x364467


def width(s):
    return sum(1+(east_asian_width(c) in 'WF') for c in s)


def mix(a,b,t):
    return sum(int(((a>>i)&255)*(1-t)+((b>>i)&255)*t)<<i for i in (0,8,16))


class Board:
    def __init__(self,w,h):
        self.w,self.h = w,h
        self.pixels = [[BLACK]*w for _ in range(2*h)]
        self.labels = {}

    def dot(self,x,y,color):
        if 0<=x<self.w and 0<=y<2*self.h:
            self.pixels[y][x] = color

    def box(self,x,y,w,h,color):
        a,b = max(0,x),min(self.w,x+w)
        if a<b:
            for j in range(max(0,y),min(2*self.h,y+h)):
                self.pixels[j][a:b] = [color]*(b-a)

    def glow(self,x,y,r,color,amount):
        for j in range(max(0,y-r),min(2*self.h,y+r+1)):
            row = self.pixels[j]
            for i in range(max(0,x-r),min(self.w,x+r+1)):
                f = 1-((i-x)**2+(j-y)**2)/(r*r)
                if f>0:
                    row[i] = mix(row[i],color,amount*f*f)

    def sprite(self,x,y,rows,palette):
        for j,row in enumerate(rows):
            for i,k in enumerate(row):
                if k in palette:
                    self.dot(x+i,y+j,palette[k])

    def text(self,x,y,s,fg=WHITE,bg=None):
        assert x>=0 and x+width(s)<=self.w and 0<=y<self.h,(x,y,s,self.w,self.h)
        for ch in s:
            size = width(ch)
            self.labels[x,y] = (ch,fg,self.pixels[2*y][x] if bg is None else bg)
            if size==2:
                self.labels[x+1,y] = None
            x += size

    def mid(self,x,y,s,fg=WHITE,bg=None):
        self.text(x-width(s)//2,y,s,fg,bg)

    def cells(self):
        for y in range(self.h):
            yield [self.labels.get((x,y),('▀',a,b) if a!=b else (' ',0,b))
                   for x,(a,b) in enumerate(zip(*self.pixels[y*2:y*2+2]))]


SIGN = [
    "#...#...#...#...#..#.....####..####",
    "#####.###...#####..#.....#..#..#...",
    "#...#...#...#...#..###...####..#...",
    "#####.###...#####..#.....#.....#...",
    "........#..........#.....#.....####",
    "..#######....#######...............",
    "........#....#.....#.....##########",
    "..#######....#.....#...............",
    "..#..........#.....#.....##..##..##",
    "..#######....#######...............",
]


def sky(c,h,t,party=False):
    w = c.w
    for y in range(h):
        c.box(0,y,w,1,mix(BLACK,0x32165b,y/h))
    for x in range(0,w,5):
        high = 2+(x*17+x*x//10)%max(2,h-3)
        c.box(x,h-high,4,high,INK)
        for j in range(h-high+1,h,2):
            for i in (x+1,x+3):
                if (i*j+i)%5<3:
                    c.dot(i,j,[VIOLET,TEAL,0x854684,EDGE][(j+i)%4])
    for i in range(w//5):
        x,y = i*37%w, (i*31+3)%(h-1)
        c.dot(x,y,WHITE if (t//4+i)%8==0 else DIM)
    x = w//2-23
    c.glow(x,3,6,GOLD,.18)
    c.sprite(x-2,0,['..##.','.##..','##...','##..#','.###.'],{'#':GOLD})
    if h>=10:
        start = w//2-17
        for i in range(3):
            c.glow(start+i*13,h//2,9,[CYAN,PINK,TEAL][i],.22)
        for j,row in enumerate(SIGN):
            for i,k in enumerate(row):
                if k=='#':
                    col = CYAN if i<10 else PINK if i<23 else GOLD
                    c.dot(start+i,j+(h-10)//2,WHITE if (t//2-i)%45<2 else col)
    else:
        c.mid(w//2,h//4," ★ 별밤 PC방 ★ ",CYAN,NAVY)
    # Shooting star with a stepped tail.
    for i in range(5):
        c.dot(w//2+20+(t//2)%9+i,4-i,mix(WHITE,PURPLE,i/5))
    if party:
        for i in range(0,w//2-25,3):
            length = 1+(t//2+i)%max(1,h-2)
            for j in (i,w-i-1):
                c.box(j,h-length,2,length,[PINK,TEAL,CYAN,VIOLET][i%4])


HAIR = [0xb65735,0x495284,0xe7ac43,0x8257b9,0x207e96,0xbe386b]
COATS = [CYAN,PINK,GREEN,GOLD,PURPLE,0xff8557]


def walker(c,x,y,style,t):
    leg = t//2%2
    c.sprite(x-3,y-7,["..hhh..",".hlhhh.",".hsshs.","..s.ks.","..jjj..",".sjds..","..ddd.."],
             {'h':HAIR[style],'l':GOLD,'s':0xffb995,'k':INK,'j':COATS[style],'d':EDGE})
    c.dot(x-1-leg,y,WHITE)
    c.dot(x+1+leg,y,SOFT)


def screen(c,x,y,w,h,style,t):
    # A tiny moon skiff, a mountain sunset, or a two-eyed void jelly.
    color = (CYAN,PINK,GREEN)[style%3]
    for j in range(h):
        c.box(x,y+j,w,1,mix(0x261355,color,(j+1)/h*.85))
    if style%3==1:
        c.box(x+w//2-1,y,3,max(2,h//2),GOLD)
        for i in range(w):
            high = max(1,h//2-min(abs(i-w//4),abs(i-w*3//4)))
            c.box(x+i,y+h-high,1,high,VIOLET)
        c.dot(x+t//3%w,y+h-1,GOLD)
    elif style%3==0:
        c.dot(x+w-1-t//2%w,y,WHITE)
        c.sprite(x+w//2-2,y+h//2-1,["..#..","o####",".##.."],{'#':WHITE,'o':GOLD})
    else:
        c.sprite(x+w//2-2,y+h//2-1,[".###.","#k#k#","#.#.#"],{'#':WHITE,'k':INK})


def ramen(c,x,y,t):
    c.box(x-1,y-1,3,2,RED)
    c.dot(x,y-1,GOLD)
    c.box(x-1,y-2,3,1,WHITE)
    for i in range(3):
        c.dot(x+((i+t//3)%3==0),y-3-i,(SOFT,DIM,EDGE)[i])


def desk(c,x,y,w,h,i,v,pc,selected,t,festival):
    big = h>=14 and w>=23
    lit = bool(v) or festival
    accent = GOLD if pc else (CYAN if i%2==0 else PURPLE)
    base = y+h-1
    mid = x+w//2
    mw = 16 if big else 10
    mh = min(10,h-7) if big else 6
    mx = mid-mw//2-(3 if big else 2)
    my = base-(5 if big else 3)-mh
    dy = my+mh+1
    c.box(x,y,w,h,INK)
    for k in range(1,w,4):
        c.box(x+k,y,1,h,0x10162a)
    c.box(x,base-1,w,2,0x12152b)
    if lit:
        c.glow(mx+mw//2,my+mh//2,mw-1,accent,.32)
    # Steel desk and backlit rail.
    c.box(x+1,dy,w-2,2,EDGE)
    c.box(x+1,dy+1,w-2,1,accent if lit or pc else 0x263352)
    c.box(x+2,dy+2,1,base-dy-1,EDGE)
    c.box(x+w-3,dy+2,1,base-dy-1,EDGE)
    c.box(mx+mw//2-1,my+mh,3,1,DIM)
    c.box(mx,my,mw,mh,accent if pc else (SOFT if lit else EDGE))
    c.box(mx+1,my+1,mw-2,mh-2,0x080f22)
    if lit:
        screen(c,mx+1,my+1,mw-2,mh-2,v.party.style+i if v else i,t)
    else:
        for j in range(mh-2):
            c.box(mx+mh-j-1,my+1+j,2,1,0x14203b)
        c.dot(mx+mw-2,my+mh-1,RED)
    # Tower with one or two ring fans.
    tx = mx+mw+2
    c.box(tx,my,5 if big else 3,mh+1,BLACK)
    c.box(tx,my,5 if big else 3,1,accent if pc else EDGE)
    if big:
        for j in range(my+1,my+mh-1,4):
            c.sprite(tx+1,j,['.o.','o.o','.o.'],{'o':accent if lit or pc else EDGE})
            if lit:
                c.dot(tx+1+t//2%3,j+1,WHITE)
    else:
        c.box(tx+1,my+1,1,mh-1,accent if lit else EDGE)
    for k in range(6 if big else 4):
        c.dot(mx+k+1,dy,(accent if lit else SOFT) if k%2 else DIM)
    # The chair faces the monitor at a slight angle.
    cx = mid+(3 if big else 2)
    if v:
        elapsed = t-v.start
        if elapsed<6:
            walker(c,cx-8+elapsed,base,(v.party.style+i-v.seats[0])%6,t)
        else:
            style = (v.party.style+i-v.seats[0])%6
            c.box(cx-3,base-3,6,3,COATS[style])
            c.box(cx-5,base-3,2,1,0xffbd94)
            c.dot(cx-5,base-4 if t%8<3 else base-3,WHITE)
            head = ([
                "..wwww...",".wkkkkw..",".khhahkw.","hhahhhkh.","sshhaooo.",
                "sksshobo.","sssshooo.","k.kshhh..",".kkjjj..."] if big else [
                ".www..","whhkw.","hhakho","sshooo","skhobo","sshooo",".kjjj."])
            c.sprite(cx-(4 if big else 3),base-(11 if big else 9),head,
                     {'h':HAIR[style],'a':mix(HAIR[style],WHITE,.32),'w':WHITE,
                      'k':BLACK,'o':0x101126,'b':accent,'s':0xffba93,'j':COATS[style]})
    chair = accent if pc else (0x4771ae if i%2==0 else 0x8c5bd0)
    if not v or t-v.start<6:
        c.box(cx-1,base-2,2,2,DIM)
        c.box(cx-3,base,6,1,EDGE)
        c.sprite(cx-4,base-(7 if big else 6),
                 ['..oooo..','.o####o.','.o#--#o.','.o####o.','k#o##o#k','k######k'],
                 {'o':chair,'#':0x1c2948,'-':BLACK,'k':DIM})
    else:
        c.sprite(cx-3,base-2,['.ooooo.','o#####o','o##o##o'],{'o':chair,'#':0x16203d})
    if v and v.served and i==v.seats[0]:
        ramen(c,mx+1,dy,t)
    if selected:
        for a,b in ((x+1,1),(x+w-2,-1)):
            for row,d in ((y,1),(base,-1)):
                c.box(a,row+d,1,2 if d>0 else 1,GREEN)
                c.box(min(a,a+b*2),row,3,1,GREEN)


def lobby(c,y,h,t,queue,auto):
    w = c.w
    c.box(0,y,w,h,INK)
    floor = y+h-1
    for j in range(y,h):
        for x in range(0,w,8):
            if (j-y)%4==0:
                c.box(x,j,8,1,0x162039)
            c.dot(x+((j-y)//2)%8,j,0x1a223a)
    # Vending machine and trailing plants.
    c.glow(10,floor-6,10,CYAN,.14)
    vh = min(14,h)
    c.box(4,floor-vh+1,10,vh,TEAL)
    c.box(5,floor-vh+2,8,vh-3,BLACK)
    c.box(5,floor-vh+2,8,1,CYAN)
    for j in range(floor-vh+3,floor-3,3):
        for k in range(3):
            c.box(6+2*k,j+1,1,2,[PINK,GREEN,GOLD][(j+k)%3])
    c.box(7,floor-2,4,1,EDGE)
    c.sprite(15,floor-8,["...o...",".g.o.gg","..goo..","gg.ogo.","..go.g.","...o...","..ppp..","..ppp..","..ddd.."],
             {'g':GREEN,'o':0x178778,'p':PURPLE,'d':VIOLET})
    # Snack stand.
    c.glow(w-13,floor-6,10,PINK,.16)
    c.box(w-23,floor-4,21,5,VIOLET)
    c.box(w-23,floor-4,21,1,PINK)
    c.box(w-23,floor-1,21,1,0x813476)
    c.mid(w-13,(floor-3)//2,'AUTO' if auto else 'RAMEN',GOLD,VIOLET)
    for q in range(3):
        ramen(c,w-20+q*6,floor-5,t+q)
    for j,p in enumerate(queue):
        for k in range(min(3,p.count)):
            walker(c,w//2-11+j*10+k*4+max(0,6-(t%16)),floor-1,(p.style+k)%6,t+k)


def confetti(c,y,h,t):
    for k in range(c.w//3):
        c.dot((k*31+(t+k)//3)%c.w,y+(k*17+t//2)%h,[GOLD,PINK,GREEN,CYAN][k%4])


def trophy(c,y,h,t):
    """Pixel cup and a cheering crowd, centered in the lobby."""
    mid = c.w//2
    bottom = y+h-1
    c.glow(mid,bottom-5,11,GOLD,.24)
    c.sprite(mid-6,bottom-9,[
        "..wwwwwwwww..","gggwggggggggg","g.gwgggggog.g","g.gggwgggog.g",
        ".gggggggoggg.","...gggggo....",".....go......",".....go......",
        "...wwgggoo...","..ooooooooo.."],
        {'w':0xfff8c6,'g':GOLD,'o':0xe5873c})
    for i in range(6):
        if c.w<96 and i%3==2:
            continue
        x = mid+(11+6*(i%3))*(1 if i>=3 else -1)
        walker(c,x,bottom-((t//3+i)%3==1),i,t)
    confetti(c,y,h,t)
