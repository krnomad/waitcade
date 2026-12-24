"""Layers of ink, rain, and broken reflections on the road."""
from functools import lru_cache
from math import sin, sqrt, pi
from random import Random

from duel import clamp
from ink import Paper, mix, BLACK, INK, GOLD, PEARL

rng = Random(379)
DROPS = [(rng.random(),rng.random(),rng.uniform(45,96)) for _ in range(260)]
PETALS = [(rng.random(),rng.random(),rng.uniform(4,15)) for _ in range(24)]


@lru_cache(10)
def sky(w,h,title):
    c = Paper(w,h//2)
    r = Random(8933)
    base = c.floor
    mx,my = w//2, round(base*(.46 if title else .393))
    radius = round(min(w*.143,h*(.207 if title else .186)))
    for y in range(base+1):
        k = y/base
        color = mix(0x091129,0x49748a,k*1.6) if k<.625 else mix(0x49748a,0xbbcfc2,(k-.625)*3)
        c.box(0,y,w,1,color)
    c.glow(mx,my,round(radius*2.42),0xe14663,.76)
    c.glow(mx,my,radius+4,0xff6267,.82)
    for y in range(-radius,radius+1):
        dx = round(sqrt(radius**2-y*y))
        red = mix(0xff334e,0xff9971, (y/radius+1)*.5)
        c.box(mx-dx,my+y,2*dx+1,1,red)
        for _ in range(dx//4):
            c.dot(mx+r.randint(-dx,dx),my+y,mix(red,0xffc088,.24))
    # Thin, stepped bands of cloud drift across the disc.
    for i in range(32):
        side = (-1,1)[i%2]
        y = r.randrange(int(my*.65),my+radius+3)
        x = mx+round((radius*(.65 if y>my else 1.12)+r.randrange(-4,22))*side)
        length = r.randint(5,23)
        for j in range(length):
            a = x+side*j
            if 0 <= a < w:
                c.dot(a,y,mix(c.p[y][a],0x283654,.66))
    for z in range(2):
        peak = 0
        for x in range(w):
            peak = .77*peak+r.uniform(-1.6,1.6)
            y0 = int(base*(.64+z*.123+.06*sin(10*x/w+2*z)+.038*sin(x*.22))+peak)
            for y in range(y0,base):
                c.dot(x,y,mix([0x566580,0x3a546c][z],0x9dc1bd,clamp((y-y0)/(base*.25))))
    return c.p


def branch(c,x,y,d,length,color,seed):
    r = Random(seed)
    c.line(x,y,x+d*length,y-length//2,color)
    for i in range(2,length+1,2):
        u,v = x+i*d, y-i//2
        a = r.randint(2,6)
        b = r.choice([-3,-2,3,4,6])
        c.line(u,v,u+d*a,v+b,color)
        if a >= 4:
            c.line(u+d,v+b//3,u+d*(a-1),v+b,color)


def bamboo(c,x,lean,thick,tint,index,fall):
    h = c.floor-2
    joint = round(11*c.scale)+3
    cut = c.floor-round(11*c.scale)
    # The upper portion rotates away from a fixed, bright stump.
    sign = -1 if index%2 else 1
    def trunk(y):
        bend = sign*fall*(cut-y+5) if y<cut else 0
        return round(x+(h-y)*lean+bend), y+(round(fall*fall*h*.62) if y<cut else 0)
    for y in range(h):
        l,v = trunk(y)
        if v >= h or y<cut and fall>=1:
            continue
        node = (y+index*3)%joint
        shade = mix(tint,0x85c8cb,.18) if not node else tint
        c.box(l,v,thick,1,shade)
        if thick >= 3:
            c.dot(l+(thick-1 if x<c.w/2 else 0),v,mix(shade,0x86a2bb,.24))
        if node == 1 and thick >= 2:
            c.box(l-1,v,thick+2,1,tint)
        if not node and y<h*.54 and thick >=3:
            branch(c,l,v,1 if (y//joint+index)%2 else -1,6+thick,tint,index+y)
    if fall:
        l,v = trunk(cut)
        c.box(l,v,thick,1,mix(0xffc289,tint,fall))


def lantern(c,x,y,t):
    c.box(x-1,y-6,3,7,INK)
    c.box(x-3,y-4,7,1,INK)
    c.box(x-2,y-9,5,5,BLACK)
    c.box(x-1,y-8,3,3,0xff762e)
    c.box(x-4,y-9,9,1,BLACK)
    c.box(x-2,y-10,5,1,BLACK)
    c.box(x-1,y-11,3,1,BLACK)
    c.glow(x,y-7,8,0xff652a,.38+.08*sin(t*10))
    c.box(x,y-8,1,3,0xffdf89)


def landscape(c,t,cam,fall,title):
    w,h = c.w,c.h
    base = c.floor
    c.p = [row[:] for row in sky(w,h,title)]
    r = Random(84)
    for layer in range(2):
        for i in range(21-layer*10):
            x = r.randrange(-8,w+9)-round(cam*(.052+.082*layer))
            a = r.uniform(-.19,.19)
            if abs(x+(base*.58)*a-w*.5) < w*.16:
                continue
            color = [0x46657a,0x28445b][layer]
            thick = r.choice((1,1,2)) if layer else 1
            bamboo(c,x,a,thick,color,i,0)
    # A ribbon of mist separates distant trunks from the duelling plane.
    for y in range(round(base*.52),base):
        f = (y/base-.52)*1.7
        row = c.p[y]
        for x in range(w):
            row[x] = mix(row[x],0x9ecbc8,f)
    for i,(x,a,d) in enumerate([(1,.09,5),(8,.23,2),(17,-.13,3),(24,.08,2),
                                (96,.18,2),(102,-.06,3),(112,-.18,2),(118,-.08,5)]):
        u = c.X(x)-round(cam*.22)
        bamboo(c,u,a,d,0x122639 if d<4 else INK,i,fall)
    for x in range(w):
        y = base-r.randint(1,4)
        c.box(x,y,1,base-y+1,0x203449)
        if x<w*.19 or x>w*.82:
            c.line(x,y,x+r.randint(-3,3),y-r.randint(0,6),0x152e40)
    for x in (10,110):
        lantern(c,c.X(x)-round(cam*.23),base-3,t)
    for i in range(5):
        d = (-1,1)[i%2]
        x = w//2-d*(w//2-r.randrange(0,w//6))
        branch(c,x,round((.10+r.random()*.22)*h+sin(t+i)),d,r.randint(8,14),BLACK,i*12)
    for i in range(round(15*w/120)):
        u,v,s = PETALS[i]
        x = int((u*w-s*t+sin(t*2+i)*4)%w)
        y = int((v*base+t*s*.72)%base)
        c.line(x,y,x+1,y+round(sin(t*5+i)),[0xed7155,0xa23448,0xf8ac59][i%3])


def water(c,t):
    r = Random(253)
    base = c.floor
    for y in range(base,c.h):
        k = y-base
        row = c.p[y]
        src = c.p[base-1-round(k*1.47)]
        dx = round((1+k*.19)*sin(y*5.2+t*6))
        for x in range(c.w):
            a = src[(x+dx)%c.w]
            strength = .43 if r.random()>.08 else .22
            row[x] = mix(0x0b162b,a,strength)
        n = round(c.w*.07)
        for i in range(n):
            x = r.randrange(c.w)
            color = 0x43647a if i%3 else 0x101c32
            if abs(x-c.w/2) < c.w*.082:
                color = [0x992e47,0xf36a66,0x62374d][i%3]
            c.box(x+dx,y,r.randint(1,5),1,color)
    for i in range(27):
        x,y = r.randrange(c.w), r.randrange(base+1,c.h)
        a = (t*2+i*.27)%1
        if a<.42:
            d = round(a*8)
            c.box(x-d,y,1+d*2,1,mix(0x9cd1d9,0x28394c,a*2))
    c.box(0,base,c.w,1,0x162336)


def rain(c,t):
    for u,v,speed in DROPS[:round(c.w*c.h/54)]:
        x = int((u*c.w-t*speed*.19)%c.w)
        y = int((v*c.h+t*speed)%c.h)
        for i in range(1+(speed>61)+(speed>76)+(speed>89)):
            a,b = x+(i>=2),y-i
            if b>=0 and a<c.w:
                c.dot(a,b,mix(c.p[b][a],0xe1f7ff,(.54-i*.083) if speed>78 else .19))
