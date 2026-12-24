"""Layered sky, architecture and actors for the half-block framebuffer."""
from functools import lru_cache
from math import sin, cos, sqrt, radians, pi
from flight import RINGS, FLOOR, clamp

INK, DARK, CREAM, GOLD, ICE, RED = 0x10132F,0x212142,0xFFF6D9,0xFFCD42,0x45FFE4,0xFF4350
# Zenith, horizon, light, distant ridge, shadow, deep shade, rim, sun.
SKIES = (
    (0x694593,0xFF947D,0xFFDB98,0xD46C7D,0x814170,0x382450,0xFF9665,0xFFF6BB),
    (0x207185,0x83D6BB,0xF9F4C1,0x59AC9A,0x30757B,0x123756,0x9ADB85,0xFFFCD0),
    (0x2767B8,0x70DDEA,0xFFE7BD,0x61A8CC,0x44669F,0x213464,0xFFE297,0xFFF0C7),
    (0x1B1644,0x634693,0xFF89A6,0x493678,0x332562,0x171639,0xFE527F,0xE4CBFF),
    (0x384887,0xEE9691,0xFFECAD,0xC77E94,0x805788,0x3F3263,0xFFD67F,0xFFFDB9),
    (0x1148A0,0x54C5F2,0xFFF7DB,0x79B6DF,0x467AC1,0x304877,0xFFE08A,0xFFFFFF),
)


def width(s):
    return sum(2 if ord(c)>0x2fff else 1 for c in s)


def mix(a,b,t):
    t = clamp(t,0,1)
    return sum(round((a>>k&255)*(1-t)+(b>>k&255)*t)<<k for k in (16,8,0))


def noise(i):
    return ((i*347+19)**2*31+i*73)%1009


class Canvas:
    def __init__(self,w,h):
        self.w,self.h = w,h*2
        self.p = [[INK]*w for _ in range(self.h)]
        self.labels = {}

    def dot(self,x,y,c):
        if 0<=x<self.w and 0<=y<self.h:
            self.p[y][x] = c

    def rect(self,x,y,w,h,c):
        l,r = max(0,x),min(self.w,x+w)
        if l<r:
            line = [c]*(r-l)
            for j in range(max(y,0),min(self.h,y+h)):
                self.p[j][l:r] = line

    def line(self,x,y,u,v,c,step=1):
        d = max(abs(u-x),abs(v-y),1)
        for i in range(0,d+1,step):
            self.dot(x+round(i*(u-x)/d),y+round(i*(v-y)/d),c)

    def oval(self,x,y,w,h,c):
        for j in range(-h,h+1):
            dx = round(w*sqrt(1-(j/max(h,.5))**2))
            self.rect(x-dx,y+j,2*dx+1,1,c)

    def text(self,x,y,s,fg=CREAM,bg=INK):
        for ch in s:
            n = width(ch)
            if 0<=x<=self.w-n and 0<=y<self.h//2:
                self.labels[x,y] = ch,fg,bg
                if n==2:
                    self.labels[x+1,y] = None
            x += n

    def center(self,y,s,fg=CREAM,bg=INK):
        self.text((self.w-width(s))//2,y,s,fg,bg)


def cross(c,x,y,color,r=1):
    c.rect(x-r,y,r*2+1,1,color)
    c.rect(x,y-r,1,r*2+1,color)
    c.dot(x,y,0xFFFFFF)


def cloud(c,x,y,r,shade,lit):
    for dx,dy,a in ((-1,0,.5),(-.4,-.22,.7),(.29,-.45,.86),(.92,0,.52)):
        u,v = x+round(dx*r),y+round(dy*r)
        w,h = round(a*r),round(a*r*.7)
        c.oval(u,v,w,h,lit)
        c.oval(u-1,v+2,w,h,shade)
    c.rect(x-r,y,2*r,3,shade)
    c.rect(x-2*r,y+3,r+3,1,shade)


def pagoda(c,x,y,r,n,wall,roof,light):
    c.rect(x-r//2,y,r,42,wall)
    for j in range(n):
        b = r-j
        v = y-j*6
        c.rect(x-b//2,v-4,b,5,wall)
        for u in range(x-b//2+1,x+b//2,3):
            c.rect(u,v-3,1,2,light)
        for k in range(4):
            w = max(1,b-2*k)
            c.rect(x-w,v-4-k,w*2+1,1,roof)
            c.dot(x+w,v-5-k,light)
        for side in (-1,1):
            c.dot(x+side*b,v-5,roof)
            c.dot(x+side*(b+1),v-6,roof)
    c.rect(x,y-6*n-6,1,6,roof)
    c.dot(x,y-6*n-7,light)


def skyline(c,scroll,base,p,style,far=False,fall=0,zoom=1):
    top,hz,light,ridge,wall,roof,rim,sun = p
    if far:
        roof,wall,rim = wall,ridge,mix(light,ridge,.45)
    step = max(6,round((10 if far else 18)*zoom))
    for i in range(scroll//step-1,(scroll+c.w)//step+2):
        x = i*step-scroll
        seed = noise(i+style*53)
        y = base-round((seed%14)*zoom)
        r = max(3,step//2-1)
        if fall:
            # The fracture front travels right across distinct towers.
            age = max(0,fall - (x+3)*.014)
            y += round(age*age*56)
            if .02<age<1.15:
                for j in range(15):
                    t = age*(j%6+2)
                    c.rect(x+round(sin(j*45)*3*t),y-round(9*t)+j,2,2,
                           [roof,GOLD,RED,wall][j%4])
        if y>c.h+22:
            continue
        if style in (0,4,5) and i%3==1:
            pagoda(c,x,y+3,r+1,1 if far or zoom<.7 else 2+seed%2,wall,roof,rim)
        else:
            c.rect(x-r,y,2*r,c.h,wall)
            c.rect(x-1,y,r+1,c.h,roof)
            c.rect(x-r,y,2*r,1,rim)
            c.rect(x-r+2,y-3,r,3,wall)
            if style==3 or seed%3==1:
                c.rect(x,y-9,1,8,roof)
                c.dot(x,y-10,rim)
                c.rect(x+r-2,y+1,1,9,ICE if style==3 else rim)
            for u in range(x-r+1,x+r,3):
                for v in range(y+3,min(y+23,c.h),4):
                    if (u*7+v+seed)%5<2:
                        c.rect(u,v,1,2,rim)
        if not far and style==0:
            for j in range(step):
                c.dot(x+j,base+round(4*sin(pi*j/step)),roof)


def bamboo(c,x,y,color,edge,t,i):
    sway = round(sin(t+i)*2)
    for j in range(6):
        v = y+j*8
        u = x+(i%3-1)*j
        c.rect(u,v,3,8,color)
        c.rect(u,v+1,1,6,edge)
        c.rect(u-1,v+7,5,1,color)
        if not j%2:
            d = 1 if (i+j//2)%2 else -1
            c.line(u,v,u+d*8,v-4,color)
            for k in range(3):
                a = u+d*(5+k*2)
                c.line(a,v-3,a+d*(3+k)+sway,v+k*3-6,color)
                c.dot(a+d*2,v-3+k,color)


def island(c,x,y,p,t,garden):
    _,_,light,ridge,wall,roof,rim,sun = p
    for j in range(10):
        w = 12-j
        c.rect(x-w,y+j,w*2,1,wall if j<4 else roof)
        c.dot(x+w,y+j,rim)
    c.rect(x-13,y-1,26,2,rim)
    if garden:
        c.rect(x-6,y-9,2,9,roof)
        c.line(x-6,y-3,x-1,y-8,roof)
        for dx,dy in ((-8,-8),(-3,-10),(-6,-12)):
            c.oval(x+dx,y+dy,5,3,0xD34D74)
            c.oval(x+dx,y+dy-1,5,2,0xFFA394)
        for j in range(4):
            c.rect(x+2+j*3,y-8,2,7,light)
        c.rect(x+1,y-10,13,2,rim)
    else:
        for dx in (-8,-2,7):
            h = 6 if dx<0 else 10
            c.rect(x+dx,y-h,3,h,wall)
            c.rect(x+dx+2,y-h,1,h,rim)
            c.rect(x+dx-1,y-h-1,5,2,light)
        c.rect(x-10,y-9,11,2,wall)
        for k in (0,1,2,3,9,10):
            c.rect(x-k,y,1,c.h-y,0x7AE8F8 if k%3 else 0x46BFEA)
            for j in range(3):
                c.rect(x-k,y+int(t*26+k*7+j*12)%36,1,4,0xDDFFED)
            c.dot(x-k,y,sun)


# Let the next landscape scroll in ahead of the first catch. Recolouring
# the full sky on each frame can overwhelm a terminal during the handoff.
BORDERS = tuple((r.x, r.stage) for r,prev in zip(RINGS[1:], RINGS)
                if r.stage != prev.stage)


@lru_cache(8192)
def mist(a, b, band):
    return mix(a, b, band/4)


def landscape(c,f,t,zoom,title):
    if f.expedition:
        terrain(c,f,t,zoom,title,f.ring.stage)
        return
    s = 0
    if not title:
        for x,stage in BORDERS:
            distance = x-f.x
            if distance>=96:
                break
            if distance<=8:
                s = stage
                continue
            terrain(c,f,t,zoom,title,s)
            ahead = Canvas(c.w,c.h//2)
            terrain(ahead,f,t,zoom,title,stage)
            # A soft diagonal edge changes only a few columns of sky at once.
            edge = round((distance-8)/88*(c.w+36))-18
            for y,(row,new) in enumerate(zip(c.p,ahead.p)):
                left = edge+round((y/c.h-.5)*16)-6
                for j in range(max(0,left),min(c.w,left+12)):
                    row[j] = mist(row[j],new[j],1+(j-left)//4)
                start = max(0,left+12)
                row[start:] = new[start:]
            return
    terrain(c,f,t,zoom,title,s)


def terrain(c,f,t,zoom,title,s):
    w,h = c.w,c.h
    reveal = clamp((1-zoom)*2.35,0,1)
    lift = max(-6,23-f.y)
    base = round(h*.65+lift*.25)
    scroll = f.x if not title else t*3
    p = SKIES[s]
    if f.expedition and f.region>=5:
        p = tuple(mix(a,b,.34) for a,b in zip(p,SKIES[(s+2)%5]))
    if reveal:
        p = tuple(mix(a,b,reveal) for a,b in zip(p,SKIES[5]))
    top,hz,light,ridge,wall,roof,rim,sun = p
    strike = t%2.74
    if s==3 and strike<.25:
        top = mix(0xA990DC,top,strike*4)
    for y in range(h):
        a = y/(h*.65)
        color = mix(top,hz,a*1.54) if a<.65 else mix(hz,light,(a-.65)*3)
        c.p[y] = [color]*w
    x,y = round(w*.78-5*sin(scroll*.009)),round(base*.60)
    radius = max(6,h//7)
    c.oval(x,y,radius+2,radius+2,mix(sun,hz,.58))
    c.oval(x,y,radius,radius,sun)
    for i in range(30):
        a = (noise(i)-int(scroll*.1+t*1.4))%(w+18)-10
        b = noise(i+87)%max(base-8,1)+3
        if i%3:
            c.rect(a,b,3+i%14,1,mix(c.p[b][max(0,min(w-1,a))],light,.45))
        else:
            c.dot(a,b,CREAM)
    if s==3 and strike<.34:
        u,v = (int(t//2.74)*37+62)%w,0
        for i in range(9):
            a,b = u+noise(i+int(t)*2)%15-7,v+5
            c.line(u,v,a,b,0xE6D6FF)
            if i%3==0:
                c.line(a,b,a+6,b+7,0xAF82F5)
            u,v = a,b
    for a in range(w):
        b = a+int(scroll*.16)
        v = base-6+round(3*sin(b*.19)+4*sin(b*.074)+sin(b*1.9))
        c.rect(a,v,1,h,ridge)
    skyline(c,round(scroll*.22),base+10,p,s,True,zoom=zoom)
    for i in range(8):
        cloud(c,(i*27-int(scroll*.32+t*3))%(w+40)-20,base+noise(i)%8,
              8+i%5,mix(hz,ridge,.54),light)
    if s==1:
        # Space stems evenly across the wrap, including narrow windows.
        for i in range((w+43)//23):
            x = (i*23-round(scroll*.44))%(w+44)-20
            bamboo(c,x,base-noise(i)%34,wall,ridge,t,i)
    elif s==2 or (s==4 and reveal<.35):
        for i in range(4):
            x = (i*61-round(scroll*.54))%(w+52)-26
            if s==4 and f.x>f.launch-84 and x<w*.53 and f.mode not in ("run","won"):
                continue
            island(c,x,base-6-i%2*19+round(sin(t+i)*2),p,t,s==4)
    if s in (0,3,4) and reveal<.45:
        collapse = clamp((f.x-f.launch+86)/115,0,1.4) if s==4 and f.mode not in ("run","won") else 0
        skyline(c,round(scroll*.54),round(h*.85-lift*.11),p,s,
                fall=collapse if reveal<.65 else 0,zoom=zoom)
    for i in range(9):
        x = (i*31-round(scroll*.79+t*4))%(w+52)-26
        cloud(c,x,h-4+noise(i)%7-round(reveal*10),10+i%7,
              mix(roof,hz,.33) if reveal<.5 else ridge,mix(hz,light,.65))
    if s==1:
        for i in range(5):
            bamboo(c,(i*47-round(scroll*1.14))%(w+36)-18,h-18-noise(i)%12,roof,wall,t,i)
    if f.launch-83<scroll<f.launch+36 and s==4:
        # Fragments peel off the near towers as the fault reaches each one.
        for j in range(7):
            age = (scroll-f.launch+83-j*14)/36
            if 0<age<1.15:
                u = round(w*.23+j*2-21*age)
                v = round(h*.82-19*sin(age*2.8))
                for i in range(12):
                    x = u+round((noise(i)%24-12)*age)
                    y = v+round((noise(i+17)%28-14)*age)
                    c.rect(x,y,1+i%3,1+i%3, (RED,GOLD,roof,wall)[i%4])
                c.line(u-2,v+1,u+3,v+5,rim)
    if reveal>.35:
        panorama(c,scroll,h,p,reveal,f.launch)
    if s==1:
        for j in range(8):
            x = (noise(j)-int(scroll*.44+t*4))%(w+40)-20
            y = base-9+noise(j-2)%17
            c.rect(x,y,19+j*2,1,mix(hz,light,.42))
    if s in (1,3,4) and reveal<.4:
        for i in range(55 if s==3 else 19):
            x = (noise(i)-int(scroll*.86+t*(19+i%5)))%w
            y = (noise(i+19)+int(t*(66 if s==3 else 6)+4*sin(i+t)))%h
            if s==3:
                c.line(x,y,x-1,y+2,0x9C9AEA)
            else:
                c.rect(x,y,2,1,0xFFC3BD if s==4 else 0xCCEB81)


def panorama(c,scroll,h,p,reveal,launch):
    """Distant citadel above the cloud sea, with aqueducts and satellite spires."""
    top,hz,light,ridge,wall,roof,rim,sun = p
    horizon = round(h*(.86-.20*reveal))
    centre = round(c.w*.68-(scroll-launch-100)*.13)
    for a in range(c.w):
        b = a+int(scroll*.08)
        v = horizon-5+round(3*sin(b*.19)+4*sin(b*.074)+sin(b*1.9))
        c.rect(a,v,1,h,ridge)
    for i in range(10):
        x = (i*21-int(scroll*.12))%(c.w+36)-18
        cloud(c,x,horizon+noise(i)%6,10,hz,light)
    for x in range(centre-70,centre+66):
        c.rect(x,horizon+3,1,2,wall)
        if (x-centre)%9<2:
            c.rect(x,horizon+4,1,12,wall)
        else:
            c.dot(x,horizon+5+round(((x-centre)%9-5)**2/5),wall)
    for i in (-4,-3,-2,-1,1,2,3):
        x = centre+i*17
        y = horizon-5+noise(i+4)%9
        pagoda(c,x,y,4,1+(i%3==1),wall,roof,rim)
    pagoda(c,centre,horizon,8,4,wall,roof,rim)
    for i in range(11):
        x = (i*20-round(scroll*.34))%(c.w+36)-18
        cloud(c,x,horizon+15+noise(i)%6,10,ridge,light)
    for i in range(8):
        x = (i*27-round(scroll*.58))%(c.w+36)-18
        cloud(c,x,horizon+24+noise(i)%5,14,wall,hz)
    for i in range(6):
        x = (i*21-int(scroll*.21))%c.w
        y = horizon-17+noise(i)%11
        c.dot(x-1,y-1,roof)
        c.dot(x,y,roof)
        c.dot(x+1,y-1,roof)


def ring(c,x,y,lit,attached,gold,final,t,title):
    edge = GOLD if gold else ICE if lit or attached else CREAM
    r = 4 if lit or attached or final else 3
    start = round(c.h*.39) if title else 4
    c.rect(x,start,1,y-start-1,DARK)
    for i in range(7,y-start,4):
        c.dot(x,y-i,edge)
    for k in range(3):
        c.oval(x,y,r+1-k,r+1-k,(INK,edge,INK)[k])
    c.rect(x-1,y-r,3,1,0xFFFFFF)
    c.dot(x,y,edge)
    if lit or final:
        d = r+3+round(sin(t*10))
        for side in (-1,1):
            for j in range(3):
                c.rect(x+(d+j)*side-1,y-j,3,1,INK)
                c.rect(x+(d+j)*side-1,y+j,3,1,INK)
            for j in range(3):
                c.dot(x+(d+j)*side,y-j,edge)
                c.dot(x+(d+j)*side,y+j,edge)
        cross(c,x+3,y-3,CREAM,1)


def runner(c,x,y,t,vx,vy,running,flying,small):
    # Soot-black courier with a lacquer mask and two torn silk tails.
    tilt = clamp(vy/max(10,vx),-1,1)
    for tail in range(2):
        for i in range(17-tail*4 if not small else 10-tail*2):
            v = y-1+round(tail*2+(1+i/11)*sin(i*.47-t*15+tail)-tilt*i*.72)
            c.rect(x-i-2,v,2,2 if not small else 1,0xAC1746 if tail else RED)
            if not tail:
                c.dot(x-i-2,v-1,0xFFAF46)
    if small:
        c.rect(x-1,y-3,4,4,INK)
        c.dot(x+2,y-2,ICE)
        c.rect(x-2,y,3,3,INK)
        c.dot(x-3,y+3,INK)
        c.dot(x+1,y+3,INK)
        c.rect(x-2,y,4,1,RED)
        return
    stride = round(sin(t*21)*3) if running else 2
    for side in (-1,1):
        u = x-1+side*stride
        v = y+5-(1 if running and sin(t*21+side)>0 else 0)
        if not running and side==-1:
            u -= 2
            v -= 2
        c.line(x-1,y+1,u,v,INK)
        c.line(x,y+1,u+1,v,INK)
        c.dot(u+2,v,GOLD)
    c.rect(x-2,y-1,5,4,INK)
    c.rect(x-1,y-5,5,5,INK)
    c.rect(x,y-6,3,1,INK)
    c.rect(x-2,y-4,2,3,INK)
    c.rect(x+1,y-4,3,1,ICE)
    c.dot(x+3,y-4,0xFFFFFF)
    c.rect(x-1,y-6,3,1,CREAM)
    c.rect(x-3,y-1,6,1,RED)
    c.dot(x+1,y+1,GOLD)
    c.line(x+1,y,x+4,y-(2 if flying else 0),INK)
    c.dot(x+4,y-(2 if flying else 0),CREAM)


class Scenery:
    """Keep parallax at 15 Hz while the rope, runner and input cues run at 30."""
    def __init__(self):
        self.key = self.rows = None

    def draw(self,c,f,t,zoom,title):
        # Cinematic camera changes need the same cadence as the actor.
        key = (c.w,c.h,f,title,round(t*120)//8,zoom)
        if self.key!=key:
            landscape(c,f,t,zoom,title)
            self.rows = [row.copy() for row in c.p]
            self.key = key
        else:
            c.p = [row.copy() for row in self.rows]


def route_marks(c,f,at,t):
    # Dashed rails, small pennants and moving streamers share world coordinates.
    for i in range(f.i,min(f.last+1,f.i+3)):
        x,y = at(*f.anchor(i)[:2])
        if x>c.w+8:
            continue
        if f.rails[i]:
            c.line(x-6,y-6,x-6,y+6,ICE,2)
            for dy in (-6,6):
                c.rect(x-7,y+dy,3,1,CREAM)
        if i in f.gates:
            c.rect(x+4,y-9,1,10,INK)
            for j in range(5):
                c.rect(x+5,y-9+j,7-j,1,GOLD if j<3 else RED)
        wind,lift = f.weather[i]
        if wind or lift:
            for j in range(5):
                a = (round(t*17)+j*7)%21
                u,v = x-16-j*3,y+10+j*3
                if lift:
                    cross(c,u,v+8-a,ICE)
                if wind:
                    d = 1 if wind>0 else -1
                    u += d*(a-10)
                    c.line(u,v,u-5*d,v,CREAM)
                    c.dot(u-d,v-1,CREAM)
                    c.dot(u-d,v+1,CREAM)
    if f.fork and f.mode=='swing':
        x,y = at(*f.alternate[:2])
        c.oval(x,y,4,4,INK)
        c.oval(x,y,3,3,ICE)
        c.oval(x,y,2,2,INK)
        cross(c,x+4,y-4,GOLD,2)


def scene(c,f,t,title=False,scenery=None):
    w,h = c.w,c.h
    launch = f.mode=='launch'
    running = f.mode in ('run','won')
    widen = min(1,f.age*1.35, max(0,(FLOOR-f.y)/23)) if launch else 0
    zoom = 1-.45*widen
    # An anchor up to 110 m ahead stays visible from the first valid catch.
    # Ease back to the closer view as the last anchor approaches.
    lead = clamp((f.launch-34-f.x)/40,0,1)
    unit = min(w/(120+30*lead),h/72)*zoom
    if scenery is None:
        landscape(c,f,t,zoom,title)
    else:
        scenery.draw(c,f,t,zoom,title)
    # Follow the course's slope continuously rather than snapping on catch.
    a,b = f.rings[max(0,f.i-2)],f.ring
    for b in f.rings[max(1,f.i-1):f.i+3]:
        if b.x>f.x:
            break
        a = b
    origin = a.y+(b.y-a.y)*clamp((f.x-a.x)/max(1,b.x-a.x),0,1)
    px = round(w*(.28-.065*lead+.1*widen))
    py = round(h*(.29+.053*lead+.07*widen)+unit*(f.y-origin)*.78)
    if title:
        px,py = round(w*.28),round(h*.68)
        unit = min(w/120,h/72)
    py = clamp(py,12,h-11)
    def at(x,y):
        return px+round((x-f.x)*unit),py+round((y-f.y)*unit)
    if title or f.x<45:
        u,v = at(-4,24)
        c.rect(0,v,u+1,h,INK)
        c.rect(0,v,u+3,2,GOLD)
        for j in range(1,u,4):
            c.rect(j,v+3,2,3,0xFB7057)
    if running or (launch and f.vy>8):
        u,v = at(f.launch+99,FLOOR)
        v += 4 if widen>.55 or w<95 else 6
        if launch:
            v += round(h*clamp((35-f.vy)/27,0,1)**2)
        g,_ = at(f.finish,FLOOR)
        if u<w:
            c.rect(u,v,w-u,h,DARK)
            c.rect(u,v,w-u,2,CREAM)
            c.rect(u,v+2,w-u,1,GOLD)
            for j in range(u+3,w,8):
                c.rect(j,v+4,4,6,0x7A4D76)
            for x in (g-3,g+4):
                c.rect(x,v-28,2,28,INK)
                c.rect(x,v-30,2,5,GOLD)
            c.rect(g-8,v-27,19,3,RED)
            c.rect(g-7,v-28,17,1,GOLD)
            if g<w+5 and v-24<h-6:
                c.text(min(w-8,g-4),max(2,(v-24)//2),' FINISH ',INK,GOLD)
    if launch and f.age<1.1:
        # Fly through the edge of the cloud shelf, then above its sunlit rim.
        for j in range(5):
            x,y = at(f.launch+38+j*13,-4+3*sin(j))
            y += round(110*max(0,f.age-.55))
            cloud(c,x,y,round(11*unit),0xADD8F6,0xFFFAE3)
    boosting = launch or (f.flash>0 and f.mode=='air')
    if boosting or f.speed>48:
        for i in range(14 if launch else 7):
            x = int((noise(i)-t*115)%w)
            y = noise(i+67)%h
            c.line(x,y,x+4+i%7,y+round(f.vy*.1),CREAM if launch else 0xFFDCAC)
    for i,(x,y) in enumerate(reversed(f.trail)):
        if i%2==0 and i<42:
            u,v = at(x,y)
            c.dot(u,v,GOLD if boosting else ICE)
            if boosting and i<26:
                c.dot(u,v-1,CREAM)
    for birth,x,y,kind in f.events:
        age = f.t-birth
        if age>.55:
            continue
        u,v = at(x,y)
        for i in range(15):
            r = (age**.6)*(9+i%6*3)
            a = i*2.4
            c.dot(u+round(cos(a)*r),v+round(sin(a)*r+age**2*24),
                  (ICE if kind=='hook' else GOLD) if i%2 else CREAM)
    swing = f.mode=='swing'
    gold = swing and f.cue>=0
    if not launch and not running:
        if f.expedition:
            route_marks(c,f,at,t)
        if not title:
            for i in range(max(0,f.i-1), min(f.last+1,f.i+3)):
                if i not in f.stars_at:
                    continue
                y = f.stars_at[i]
                if i not in f.stars:
                    u,v = at(f.rings[i].x+36,y)
                    if -5<u<w+5:
                        for k in range(-3,4):
                            a = 3-abs(k)
                            c.rect(u-a,v+k,a*2+1,1,0x8B3E54)
                        cross(c,u,v,GOLD,2)
                        c.dot(u-1,v-1,CREAM)
                        if sin(t*10)>0:
                            cross(c,u+3,v-3,CREAM)
        for i in range(max(0,f.i-1),min(f.last+1,f.i+3)):
            x,y = at(*f.anchor(i)[:2])
            if title:
                if i:
                    continue
                x,y = round(w*.5),round(h*.5)
            if -8<x<w+8:
                if i==f.i and (swing or title or f.target):
                    if swing or title:
                        c.line(x-1,y,px+2,py-1,INK)
                        c.line(x,y,px+3,py-1,GOLD if gold else CREAM)
                        if swing:
                            for a in range(f.aim-f.window,f.aim+f.window+1,4):
                                u,v = at(f.ring.x+f.length*sin(radians(a)),
                                         f.ring.y+f.length*cos(radians(a)))
                                c.dot(u,v+1,INK)
                                c.dot(u,v,GOLD)
                            cross(c,u,v,GOLD)
                    else:
                        c.line(px,py,x,y,INK,3)
                        c.line(px,py-1,x,y-1,ICE,3)
                ring(c,x,y,i==f.i and (f.target or title),i==f.i and swing,
                     i==f.i and gold,i==f.last,t,title)
    runner(c,px,py,t,f.vx,f.vy,running,boosting,widen>.55 or w<95)
