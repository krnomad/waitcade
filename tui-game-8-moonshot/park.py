"""The Moonport ballpark, from the batter's box and the outfield camera."""
from functools import lru_cache
from math import cos, sin, pi, tau
from random import Random

from paint import Paper, letters, mix, WHITE, PEARL, GOLD, RED, JADE, INK
from derby import clamp

PURPLE = 0x382354
RAIL = 0x1b193c
CROWD = (0x68549f,0xfd9667,0xb44f79,0x3f4e89,0xffcf91,0xd56a70,0x40cfda)


def sky(c, horizon, pan=0):
    palette = (0x10103a,0x292167,0x674598,0xc1538d,0xfa6b70,0xffa556,0xffdf7e)
    for y in range(min(72,horizon+1)):
        k = clamp(6+(y-horizon)/7,0,5.999)
        c.box(0,y,120,1,mix(palette[int(k)],palette[int(k)+1],k%1))
    sx,sy = 92-pan,horizon-6
    c.glow(sx,sy,18,0xffb343,.62)
    c.disk(sx,sy,7,0xffef9a)
    c.disk(sx,sy-1,6,0xfffacf)
    rng = Random(91)
    for i in range(42):
        x = (rng.randrange(160)-pan)%160-20
        j = rng.randrange(1,43)
        y = horizon-j
        if j > 29:
            c.dot(x,y,0xf9d8da)
        elif 0 <= y < 72:
            col = mix(c.p[y][0],0xffdb91 if j<11 else 0xff9eae,.44)
            n = rng.randint(3,19)
            c.box(x,y,n,1,col)
            if i%3 == 0:
                c.box(x+3,y-1,n//2,1,col)
    for layer in range(2):
        for i in range(-4,36):
            x = i*4-pan
            y = horizon-rng.randrange(1,7)+layer*3
            color = (0xb94d73,0x653767)[layer]
            c.box(x,y,5,9,color)
            if i%4 == 1:
                c.box(x+1,y-2,2,3,color)
                c.box(x+2,y-4,1,3,color)
            if layer:
                c.dot(x+1,y+1,0xffab66)


def light(c,x,y):
    for k in (-2,2):
        c.line(x+k,y,x+k,y+22,RAIL)
    for j in range(0,19,4):
        c.line(x-2,y+j,x+2,y+j+4,PURPLE)
        c.line(x+2,y+j,x-2,y+j+4,PURPLE)
    c.box(x-7,y-4,15,7,RAIL)
    c.box(x-6,y-3,13,5,0xa06392)
    c.glow(x,y-1,12,0xffcc8b,.57)
    for a in range(-5,6,2):
        for b in (-3,-1,1):
            c.dot(x+a,y+b,WHITE)
    c.box(x-8,y-1,17,1,0xfffbc3)


def stands(c,base,detailed=False,pan=0):
    rng = Random(41)
    for i in range(120):
        y = base-round(((i-61+pan)/60)**2*(6 if not detailed else 3))
        c.box(i,y,1,35,RAIL)
        c.dot(i,y,0xffb460)
        c.dot(i,y+1,PURPLE)
        for level in range(2):
            j = y+2+level*(7 if detailed else 4)
            for n in range(5 if detailed else 2):
                col = rng.choice(CROWD)
                if rng.random()<.63:
                    c.dot(i,j+n,col)
            c.dot(i,j+(5 if detailed else 2),0x923c70 if i%28<13 else 0x237584)
        b = y+(16 if detailed else 10)
        c.dot(i,b,GOLD)
        c.box(i,b+1,1,4,0x19445c if i%17 else 0x286179)


def sparkles(c,base,t,spread=10):
    for i in range(15):
        x = (13+i*47+int(t*3+i*.7)*61)%120
        y = base-round(((x-61)/60)**2*6)+2+(i*19)%(spread-2)
        c.dot(x,y,WHITE if i%2 else GOLD)
        if i%5 == 1:
            c.dot(x-1,y,0xff9191)
            c.dot(x,y-1,0xffdad0)


@lru_cache(1)
def stadium():
    c = Paper(120,36)
    sky(c,24)
    light(c,10,10)
    light(c,110,10)
    stands(c,23)
    # Center-field LED board.
    c.box(44,8,35,13,RAIL)
    c.box(45,9,33,11,0xc15974)
    c.box(46,10,31,9,0x122344)
    letters(c,'MOON',56,11,1,0xffe78a,0xff7349)
    letters(c,'08',71,11,1,JADE)
    for x in (42,80):
        c.line(x,8,x,24,RAIL)
        c.poly([(x,8),(x+5,9),(x,11)],RED)
    for x in (46,76):
        c.box(x,21,2,6,RAIL)
    # A quieter batter's eye separates the pitching arm from the spectators.
    c.box(51,21,25,12,0x353056)
    c.box(51,22,25,1,0x614375)
    c.box(51,31,25,2,0x282440)
    # Mowed grass with strips that flare towards home plate.
    for y in range(32,68):
        for x in range(120):
            dy = round(((x-61)/60)**2*6)
            if y < 37-dy:
                continue
            band = int((x-62)/(9+(y-34)*.83)+12)%2
            c.dot(x,y,(0x288365,0x2e9368)[band] if y<43 else (0x187268,0x24856b)[band])
    c.poly([(0,41),(63,36),(119,41),(119,46),(63,39),(0,46)],0xbd6348)
    c.line(2,43,62,37,0xe98955)
    c.line(62,37,118,43,0xe98955)
    c.oval(63,39,14,2,0x88434a)
    c.oval(63,38,12,2,0xe48556)
    c.box(59,38,9,1,PEARL)
    c.oval(64,68,54,14,0x813d4a)
    c.oval(64,67,52,12,0xc06949)
    c.oval(64,65,43,9,0xde8150)
    rng = Random(62)
    for i in range(80):
        x,y = rng.randrange(18,110),rng.randrange(56,67)
        if c.p[y][x] in (0xc06949,0xde8150):
            c.box(x,y,rng.randint(1,3),1,rng.choice((0xf29a59,0xa54d42)))
    for sign in (-1,1):
        c.line(64+sign*5,63,64+sign*63,39,0xffdeac)
        c.line(64+sign*8,57,64+sign*13,68,0xffcc8d)
        c.line(64+sign*8,57,64+sign*24,57,0xffcc8d)
        x = 64+sign*49
        c.oval(x,45,3,1,PEARL)
    c.poly([(59,61),(69,61),(71,63),(64,66),(57,63)],0xfff1c1)
    return c.p


def field(c,t):
    c.p = [row[:] for row in stadium()]
    sparkles(c,23,t)


def baseball(c,x,y,r,t,hot=False):
    x,y = round(x),round(y)
    c.glow(x,y,r+5,0xff942e if hot else 0x87fffc,.61)
    c.disk(x,y,r+1,0x160e38)
    c.disk(x,y,r,0xffcf75 if hot else 0x8cecff)
    c.disk(x,y-1 if r>1 else y,max(1,r-1),WHITE)
    if r >= 3:
        for i in (-1,1):
            a = t*5
            for j in range(-r+2,r-1):
                d = i*(r*.44+j*j*.14)
                c.dot(round(x+d*cos(a)-j*sin(a)),round(y+d*sin(a)+j*cos(a)),0xe93d41)


def burst(c,x,y,size,f,col):
    if not 0 < f < 1:
        return
    for i in range(16):
        a = i*tau/16
        r = size*(1-(1-f)**3)*(.68 if i%2 else 1)
        for k in range(9,-1,-1):
            d = r*(1-k*.078*(1-f))
            px = round(x+cos(a)*d)
            py = round(y+sin(a)*d+8*f*f)
            if not k and i%2==0:
                c.disk(px,py,1,mix(col,0x352256,f**4))
            c.dot(px,py,mix(WHITE if k==0 else col,0x352256,clamp(f**4+k*.08)))
    if f<.17:
        c.glow(x,y,8,WHITE,.8)


def flight(c,g,seconds):
    """Tilt up as the ball climbs. Dolly toward the sign as the ball drops."""
    r = g.result
    hr = r.name == '홈런'
    u = clamp(seconds/(1.65 if hr else .88))
    lift = sin(pi*u)
    pan = round(r.angle*.44*u)
    rise = round((32 if hr else 9)*lift)
    horizon = 24+rise+round(12*u)
    sky(c,horizon,pan)
    for x in (10,110):
        light(c,x-pan, horizon-14)
    stands(c,horizon,True,pan)
    sparkles(c,horizon,g.clock,16)
    bx = 62-round(r.angle*1.53*u)
    by = horizon-9+round(8*u**3)
    bw = round(17+14*u)
    bh = round(6+6*u)
    for x in (bx-bw+5,bx+bw-5):
        c.box(x-1,by,3,25,RAIL)
    c.box(bx-bw,by-bh,bw*2+1,bh*2+1,RAIL)
    c.box(bx-bw+1,by-bh+1,bw*2-1,bh*2-1,0xff754a)
    c.box(bx-bw+2,by-bh+2,bw*2-3,bh*2-3,0x101635)
    for i in range(-bw+3,bw-2,2):
        for j in range(-bh+3,bh-2,2):
            c.dot(bx+i,by+j,0x253465)
    if u > .58:
        letters(c, str(r.distance)+'M' if u==1 else 'MOON',bx,by-7,2,
                WHITE if u==1 else GOLD,GOLD if u==1 else RED)
    else:
        letters(c,'MOON',bx,by-3)
    if hr:
        c.box(0,horizon+21,120,15,0x14615e)
        c.box(0,horizon+25,120,5,0x27856d)
    if not hr:
        c.box(0,horizon+19,120,25,0x288365)
        c.box(0,horizon+22,120,3,0x19665d)
    # The ball stays near the center while scenery moves under the camera.
    land = by if r.board else horizon+(13 if hr else 22)
    x = 64+round(r.angle*.25*u)
    y0 = g.contact[1] - 65*.38
    x += round((g.contact[0]+.38*r.angle*.6-64)*(1-u)**4)
    y = round(y0*(1-u) + (land-rise)*u - lift*(8 if hr else 5))
    if u < 1:
        for k in range(12,0,-1):
            a = clamp(u-k*.013)
            j = round(y0*(1-a)+(land-rise)*a - sin(pi*a)*(8 if hr else 5)+(u-a)*48*cos(pi*u))
            c.disk(round(x-r.angle*(u-a)*.84),j,1, mix(GOLD,RED,k/12))
        baseball(c,x,y,round(4-2*u),g.clock,True)
    else:
        t = seconds-(1.65 if hr else .88)
        if r.board:
            if t < .26:
                c.glow(x,y,24,WHITE,1-t/.26)
            for i in range(30 if t<.87 else 0):
                a = i*2.4
                d = (52+i%7*7)*t
                c.box(round(x+cos(a)*d),round(y+sin(a)*d+33*t*t),2,1,(GOLD,RED,WHITE)[i%3])
        if hr:
            c.wash(lambda rgb: mix(rgb,0x160f3c,.52*clamp(t*4)))
            if t>.16:
                letters(c,str(r.distance)+'M',bx,by-7,2,WHITE,GOLD)
            for i,(fx,fy,col) in enumerate(((14,21,JADE),(103,24,GOLD),(35,13,RED),
                                            (77,18,0xc399ff),(13,40,GOLD),(107,39,JADE))):
                burst(c,fx,fy,12+i%2*4,(t-.12*i)*1.2,col)
        else:
            baseball(c,x,round(y-4*abs(sin(t*8))*max(0,1-t)),2,g.clock)
