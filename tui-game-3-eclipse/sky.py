"""Night sky, lunar maria, karst pinnacles, and banks of illuminated mist."""
from functools import lru_cache
from math import cos, sin, sqrt
import random

from battle import MOON, ease
from guardians import DRAGON
from pixels import PEARL, circle, mix


@lru_cache(maxsize=12)
def stars(w, h):
    rng = random.Random(306)
    return [(rng.randrange(w), rng.randrange(h), rng.random()*6.28)
            for _ in range(w*h//52)]


def moon(c, blood, swallow):
    x, y = c.at(*MOON)
    r = max(1, round(c.unit*13*(1-swallow)))
    if swallow == 1:
        return
    x -= round(9*c.unit*swallow)
    y += round(3*c.unit*swallow)
    glow = mix(0xFFB089, 0xFF2644, blood)
    c.glow(x, y, r*3, glow, .56)
    c.glow(x, y, r+5, glow, .64)
    for dx, dy in circle(r+3):
        if abs(dx) > r//2 or dx%3 == 0:
            c.dot(x+dx, y+dy, mix(0xA87D9E, glow, .6))
    for j in range(-r, r+1):
        d = round(sqrt(r*r-j*j))
        bright = mix(0xFFFFDD, 0xFF6841, blood)
        dark = mix(0xFFCC90, 0xCF0D38, blood)
        color = mix(bright, dark, (.5+j/r*.5)**1.6)
        c.rect(x-d, y+j, d*2+1, 1, color)
        for i in range(-d+1, d):
            m = sin(i*.6+cos(j))+sin(j*.76+i*.32)+cos(i*.4-j*.57)
            if m > 1.2 and (i < -r*.25 or j > r*.3):
                c.dot(x+i, y+j, mix(color, 0xAE4567, .17))
    c.ring(x, y, r, mix(PEARL, 0xFFAD69, blood))


def sky(c, g):
    t = g.t
    day = ease(g.end/1.2) if g.result == 'won' else 0
    final = g.phase == 3
    blood = min(1, (6-g.hp)/4)
    high = mix(0x070821, 0x384783, day)
    mid = mix(0x29164D if final else g.boss.night, 0xDB6894, day)
    low = mix(0xBD2859 if final else mix(0xED8898, 0xE44C61, blood), 0xFFD180, day)
    if g.boss is not DRAGON:
        low = mix(low, g.boss.accent, .55)
        if final:
            mid = mix(g.boss.night, 0x220C31, .55)
    for y, row in enumerate(c.p):
        u = y/c.h
        color = mix(high, mid, u/.6) if u < .6 else mix(mid, low, (u-.6)/.27)
        row[:] = [color]*c.w
    for x, y, f in stars(c.w, 3*c.h//4):
        a = (1+cos(f+t*2))*.5
        if a > .96 and f > 3.8:
            c.rect(x-1, y, 3, 1, 0x766DAB)
            c.rect(x, y-1, 1, 3, 0x968AC2)
        c.dot(x, y, mix(c.p[y][x], PEARL, .14+.8*a))
    if not final or day:
        eclipse = ease((g.scene-.91)/.66) if g.boss is DRAGON else ease(g.scene/1.35)
        moon(c, blood*(1-day), eclipse if not day else 1-day)
    else:
        c.glow(*c.at(91, 21), round(30*c.unit), 0xAD1040 if g.boss is DRAGON else g.boss.accent, .38)
    # Wisps crossing the moon.
    for i in range(12):
        x = round((i*37-t*(2+i%3))%(c.w+23))-12
        y = round((.19+i*13%52*.01)*c.h)
        color = mix(c.p[y][max(0, min(c.w-1, x))], 0xFD86A1, .34)
        c.rect(x-8, y, 10+i%9, 1, color)
        c.rect(x-1, y-1, 4+i%4, 1, color)
    for x in range(c.w):
        u = (x+t*1.5)/c.unit
        v = .78-.19*max(0, sin(u*.25)+.22*sin(u*.74))**3-.015*cos(u*2)
        y = round(c.h*v)
        c.rect(x, y, 1, c.h-y, mix(mid, low, .36))
        if sin(u*.25) > .85:
            c.rect(x, y, 1, c.h-y, mix(mid, low, .24))


def clouds(c, t, layer, final=False):
    # Scroll banks at different depths. Use a scalloped envelope and inset curls.
    colors = ((0xFD929F, 0xB46191, 0x794779, 0x533675),
              (0xC779A1, 0x774784, 0x443370, 0x2A2455),
              (0x85578E, 0x4C356F, 0x261C4A, 0x110F2C))[layer]
    if final:
        colors = tuple(mix(a, 0x330627, .49) for a in colors)
    r = max(3, round((5+layer*2)*c.unit))
    offset = (t*(4, 8, 15)[layer]*c.unit)
    y0 = c.h-round((.24-.098*layer)*c.h)
    for x in range(c.w):
        u = (x+offset)/r+layer*4
        n = .25*sin(u*1.8)+.4*sin(u*.75)+.23*cos(u*3.8)
        top = round(y0+n*r)
        c.rect(x, top, 1, c.h-top, colors[3])
        c.rect(x, top, 1, 1+r//3, colors[2])
        c.dot(x, top, colors[1])
    for i in range(-1, c.w//(4*r)+3):
        x = i*4*r-round(offset%(4*r))
        y = y0+round(r*(.31+.38*sin((x+offset)/r*.75+layer*3)))
        for k in range(5*r):
            a = k/r*1.37
            length = r*.83*(1-k/(5*r))
            c.dot(x+round(length*sin(a)), y+round(length*cos(a)), colors[1 if k>r else 2])
        c.rect(x-2*r, y, r+1, 1, colors[1])
        c.rect(x-2*r+3, y-2, r//2, 1, colors[0])
