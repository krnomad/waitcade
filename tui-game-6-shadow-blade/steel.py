"""Articulated silhouettes. Local coordinates start at the feet and face right."""
from math import sin, cos, pi
from ink import BLACK, INK, RED, PEARL, JADE, WHITE, GOLD, mix
from duel import clamp

VOID = 0x050816
BLUE = 0x183b53
RUBY = 0x911c3e


def star(c,x,y,r,color):
    c.glow(x,y,r+3,color,.61)
    c.line(x-r,y,x+r,y,color)
    c.line(x,y-r,x,y+r,color)
    d = r//3
    c.line(x-d,y-d,x+d,y+d,PEARL)
    c.line(x-d,y+d,x+d,y-d,PEARL)
    c.disk(x,y,max(1,r//5),WHITE)


class Brush:
    def __init__(self,c,x,y,scale,d,fall):
        self.c,self.x,self.y,self.s,self.d,self.f = c,x,y,scale,d,fall

    def at(self,x,y):
        f = self.f
        if f and y>=10:
            x,y = (x-(y-9)*sin(f*1.6)-f*4, 10+(y-10)*cos(f*1.6)-12*f*f)
        elif f:
            x,y = x+f*(10-y), y*(1-f)
        return round(self.x+self.d*x*self.s), round(self.y-y*self.s)

    def line(self,x,y,u,v,color):
        self.c.line(*self.at(x,y),*self.at(u,v),color)

    def poly(self,color,*pts):
        pts = [self.at(*p) for p in pts]
        edges = list(zip(pts,pts[1:]+pts[:1]))
        for y in range(min(p[1] for p in pts),max(p[1] for p in pts)+1):
            xs = []
            for (x1,y1),(x2,y2) in edges:
                if y1 == y2 == y:
                    xs.extend((x1,x2))
                elif min(y1,y2)<=y<=max(y1,y2):
                    xs.append(round(x1+(x2-x1)*(y-y1)/(y2-y1)))
            if xs:
                self.c.box(min(xs),y,max(xs)-min(xs)+1,1,color)


def fighter(c,x,d,t,kind,pose='idle',phase=0,scale=1,up=0,fall=0):
    hero = kind == 0
    s = c.scale*scale*(1.13 if kind==3 else 1)
    b = Brush(c,c.X(x),c.floor-1-round(up*c.scale),s,d,fall)
    line,poly = b.line,b.poly
    accent = [JADE,RED,0xff9afe,0xff613b][kind]
    mid = [BLUE,0x552039,0x4a2759,0x701834][kind]
    shade = [0x102337,0x30182b,0x20182f,0x381429][kind]
    run = pose in ('run','dash','slash','lunge')
    down = pose in ('draw','rush','guard','low')
    stunned = pose in ('stun','hurt')
    lean = 4 if run else -3 if stunned else 2 if down else 0
    dy = -3 if run or down else -1 if stunned else int(sin(4*t)>.7)
    stride = round(4*sin(30*t)) if pose == 'run' else 2 if run or down else 0
    # Sandals, bent knees and the two separate panels of a hakama.
    for z in (-1,1):
        foot = z*(5+stride)
        knee = z*4+2
        poly(VOID,(foot-1,0),(foot+2,0),(knee+1,5),(knee-2,5))
        line(foot-1,0,foot+2,0,BLACK)
        line(foot,1,foot+1,1,mid)
        poly(VOID,(-2,10),(3,10),(knee+2,5),(foot+1,3),(foot-3,3))
        line(1,9,foot-1,4,shade)
        line(2,9,knee+1,5,mid)
    line(-1,10,-13,5,VOID)
    line(-2,10,-13,6,shade)
    line(-11,6,-12,6,accent)
    tail = round(2*sin(t*7)) + (3 if run else 0)
    poly(VOID,(1,11),(-5,11),(-12,5+tail),(-7,4),(-3,5))
    line(-2,10,-10,6+tail,mid)
    line(-4,8,-13,4+tail,VOID)
    # Shoulders, folds and belt.
    poly(VOID,(-3,9),(3,9),(lean+4,15+dy),(lean,17+dy),(lean-4,15+dy))
    poly(shade,(-2,10),(lean-4,15+dy),(lean-1,16+dy),(1,11))
    line(lean+3,15+dy,0,10,mid)
    line(lean-2,15+dy,1,11,mid)
    line(-3,10,3,9,mid)
    line(1,9,3,9,accent)
    # Wind-blown knot.
    hx,hy = lean,17+dy
    for i in range(15 if hero else 12):
        q = hy-2+round(1.25*sin(i*.51-t*8))+(i//6 if run else 0)
        line(hx-i,q,hx-i,q+1 if i<10 else q,mid if i>6 else accent)
        if i<10:
            line(hx-i,q+1,hx-i-1,q+1,accent)
    poly(VOID,(hx-2,hy-1),(hx+2,hy-1),(hx+2,hy+3),(hx-2,hy+3))
    if hero:
        line(hx+1,hy+1,hx+2,hy+1,JADE)
        poly(VOID,(hx-8,hy+2),(hx,hy+6),(hx+7,hy+2))
        line(hx-7,hy+2,hx,hy+6,0x658fa1)
        line(hx,hy+6,hx+7,hy+2,0x93bfc2)
        line(hx-5,hy+3,hx+4,hy+3,BLUE)
        line(hx+1,hy+4,hx+3,hy+4,0x35546b)
        line(hx-3,hy+2,hx-4,hy-1,VOID)
    elif kind == 2:
        for i in range(3):
            line(hx-i,hy+4,hx-6,hy+7-i,VOID)
            line(hx-6,hy+7-i,hx-11,hy+5-i,mid)
        line(hx-3,hy+5,hx+4,hy+3,accent)
        line(hx+1,hy+1,hx+2,hy+1,WHITE)
        line(-3,12,-10,22,PEARL)
        line(-3,11,-10,21,accent)
    else:
        poly(0xd7ccc5,(hx,hy+3),(hx+3,hy+3),(hx+2,hy-1),(hx+1,hy))
        line(hx,hy+1,hx+3,hy+1,VOID)
        line(hx+2,hy+1,hx+3,hy+1,RED)
        line(hx-3,hy+3,hx+2,hy+4,mid)
        if kind == 3:
            for j in (-1,1):
                poly(VOID,(hx,hy+3),(hx+4*j,hy+4),(hx+7*j,hy+9))
                line(hx+4*j,hy+4,hx+7*j,hy+9,GOLD)
                line(hx+4*j,hy+4,hx+3*j,hy+2,RED)
            line(hx-5,hy,hx+4,hy,mid)
            line(hx-4,hy-2,hx-7,hy-5,RED)
        else:
            line(hx-3,hy+4,hx-1,hy+5,VOID)
            line(hx-2,hy+4,hx-5,hy+2,VOID)
    # Arm, grip, tsuba, polished edge. Each pose has a separate blade angle.
    gx,gy,tx,ty = {
        'idle': (6,11,20,17), 'run': (7,10,20,12), 'dash': (1,10,-16,12),
        'draw': (4,10,6,11), 'rush': (1,12,-14,10), 'high': (2,21,-9,30),
        'twin': (5,14,11,28), 'flash': (5,14,18,24), 'guard': (6,10,12,24),
        'lunge': (9,13,24,9), 'slash': (9,11,25,14), 'stun': (2,9,15,2),
        'hurt': (1,10,-11,15), 'low': (8,9,22,4), 'sheathe': (4,10,6,11)
    }[pose]
    if pose == 'flash' and phase:
        tx,ty = 19,5
    poly(VOID,(hx-2,hy-2),(hx-4,hy-5),(gx-2,gy-2),(gx,gy))
    line(hx-1,hy-3,gx-1,gy-1,mid)
    line(gx-2,gy,gx+1,gy,VOID)
    line(gx,gy,gx,gy+1,accent)
    if pose not in ('draw','sheathe'):
        line(gx+1,gy-1,gx+1,gy+1,GOLD if hero else accent)
        line(gx+2,gy,tx,ty-1,0x507386 if hero else mid)
        line(gx+2,gy+1,tx,ty,JADE if hero else accent)
        line(gx+2,gy+1,tx,ty+1,WHITE if hero else PEARL)
    else:
        line(gx+1,gy,tx,ty,GOLD)
    return b.at(gx+2,gy+1)


def arc(c,x,d,progress,color):
    # A sweeping, tapered fan following the blade.
    for i in range(34):
        a = 1.2-progress*2.0+i*.045
        r = (20+i*.16)*c.scale
        for j in range(1+(i<25)+(i<14)):
            u,v = c.X(x)+d*round((r-j)*cos(a)),c.floor-round(11*c.scale+(r-j)*sin(a)*.68)
            c.dot(u,v,WHITE if not j and i<17 else color)
