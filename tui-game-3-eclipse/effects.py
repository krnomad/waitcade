"""Combat effects and the eclipse sequence. Rendering never advances combat."""
from math import sin, cos, hypot
from random import Random

from battle import clamp, ease
from guardians import DRAGON
from beasts import ART, awakening, feather_rain, star_slash, tide
from pixels import ICE, GOLD, INK, LILAC, PEARL, RED, mix
from sky import sky, clouds
from dragon import body, joints, head, talon

TONES = {'red': (0xFF393C, 0xFF982B, GOLD), 'gold': (0xF89A3C, GOLD, PEARL),
         'ice': (0x3188FF, ICE, 0xFFFFFF)}


def sparks(c, g):
    for i, s in enumerate(g.sparks):
        x, y = c.at(s.x, s.y)
        color = TONES[s.tone][i%3]
        if s.life < .1:
            color = mix(INK, color, s.life*10)
        if s.life > .33:
            c.line(x, y, x-round(s.vx*c.unit*.06), y-round(s.vy*c.unit*.06), color)
        else:
            c.dot(x, y, color)


def hero(c, g):
    if g.result == 'lost':
        return
    x, y = c.at(g.x, g.y)
    for i, (a, b, dash) in enumerate(g.trail):
        if not i%3:
            u, v = c.at(a, b)
            color = mix(0x29327C, ICE, i/24)
            c.rect(u-1, v, 3, 1, color)
            if dash:
                c.line(u-4, v-3, u, v, color)
                c.line(u+4, v-3, u, v, color)
    # Spray from the low cloud deck curls away from the wing tips.
    if g.y > 46 and (g.fly or g.dash):
        for i in range(12):
            age = (g.t*2+i/12)%1
            side = 1 if i%2 else -1
            a = x+round(side*(5+age*5)-age*g.dx*7)
            b = y+round(sin(i*18+age*3)*3-age*g.dy*6)
            c.dot(a, b, mix(PEARL, 0x7574D2, age))
    c.glow(x, y, 8, 0x1948FF, .65)
    # The rider's white cloak splits into two beating wings.
    flap = sin(g.t*10)
    pix = {}
    for side in (-1, 1):
        for j in range(1, 6):
            v = round(1-(.36+.48*flap)*j)
            pix[j*side, v+1] = 0x2BBDF9
            pix[j*side, v] = ICE if j < 4 else PEARL
            if j < 4:
                pix[j*side, v+2] = 0x4085F2
    for i in range(8):
        pix[i, -1+round(sin(g.t*8-i*.55))-i//4] = 0xFF3B52 if i > 1 else GOLD
    pix.update({(0,-3): PEARL, (-1,-2): PEARL, (0,-2): GOLD, (0,-1): RED,
                (0,0): PEARL, (0,1): PEARL, (0,2): ICE, (0,3): 0x20BBFF})
    for i, j in pix:
        c.rect(x+i-1, y+j, 3, 1, INK)
        c.rect(x+i, y+j-1, 1, 3, INK)
    for (i, j), color in pix.items():
        c.dot(x+i, y+j, PEARL if g.invulnerable and int(g.t*10)%2 else color)
    r = max(6, round(8*c.unit))
    if g.guard or g.counter:
        radius = r if not g.counter else r+round(14*(.42-g.counter))
        c.ring(x, y, radius, ICE)
        c.ring(x, y, radius-1, 0x457AFF)
        for i in range(4):
            a = i*1.5708+g.t*7
            c.disc(x+round(radius*cos(a)), y+round(radius*sin(a)), 1, PEARL)
    elif g.near_fire and not g.recharge:
        for j in (-1,1):
            for i in (-1,1):
                c.rect(x+i*r-(2 if i>0 else 0), y+j*r, 3, 1, GOLD)
                c.rect(x+i*r, y+j*r-(2 if j>0 else 0), 1, 3, GOLD)


def bolt(c, x, t, strength=1):
    rng = Random(x+int(t*19)*187)
    a, b = x, 0
    for y in range(3, c.h+4, 4):
        u = x+rng.randint(-2, 2)
        if rng.random() < .3:
            c.line(a, b, a+rng.randrange(-8, 9), b+6, LILAC)
        for j in (-2,-1,1,2,0):
            color = (0xFFFFFF, LILAC, 0x7246F1)[abs(j)]
            if abs(j) <= strength*2:
                c.line(a+j, b, u+j, y, color)
        a, b = u, y


def fire(c, x, y, r, t, blue=False, vector=(0,0)):
    outer, mid, hot = ((0x186DFD, ICE, 0xECFFFF) if blue else
                       (0xFB2C20, 0xFF9E19, 0xFFFF91))
    c.glow(x, y, 4*r, outer, .74)
    dx, dy = vector
    length = max(.01, hypot(dx, dy))
    for i in range(1, 4*r):
        u = round(x-dx*i/length)
        v = round(y-dy*i/length+sin(i*1.2+t*29))
        c.disc(u, v, round((4*r-i)*.14), outer if i > 2*r else mid)
    for i in range(8):
        a = t*8+i*2.4
        d = r+1+sin(t*28+i)*1.4
        c.dot(x+round(d*cos(a)), y+round(d*sin(a)), hot)
    c.disc(x, y, r, outer)
    c.disc(x, y, r-1, mid)
    c.disc(x, y, max(0, r-2), hot)
    c.dot(x, y, 0xFFFFFF)


def attacks(c, g):
    t = g.t
    if g.action == 'fire':
        x, y = c.at(*g.mouth)
        u = 1-g.timer/g.duration
        for j in range(13):
            a = j*3+t*5
            r = (j*17-t*35)%16
            c.dot(x+round(r*cos(a)), y+round(r*sin(a)), GOLD)
        fire(c, x, y, max(1, round((1+3*u)*c.unit)), t)
    elif g.action in ('rain', 'feathers'):
        feather_rain(c, g)
    elif g.action in ('claws', 'slash'):
        star_slash(c, g)
    elif g.action in ('pulse', 'wave'):
        tide(c, g)
    elif g.action in ('storm', 'strike'):
        for lane in g.lanes:
            x = c.at(lane, 0)[0]
            r = round(5*c.sx)
            if g.action == 'storm':
                color = mix(0x9958FF, 0xFFFFFF, 1-g.timer/g.duration)
                for y in range(4, c.h-4):
                    for u in range(max(0, x-r), min(c.w, x+r+1)):
                        c.p[y][u] = mix(c.p[y][u], 0xA949FE, .39)
                    if (y+int(t*32))%5 < 3:
                        c.dot(x-r, y, color)
                        c.dot(x+r, y, color)
                for j in range(5):
                    c.rect(x-4+j, 6+j, 9-2*j, 1, color)
            else:
                c.rect(x-r, 4, 2*r+1, c.h-8, 0x673BC5)
                bolt(c, x, t)
    elif g.action in ('breath','burn'):
        x, y = c.at(g.mouth[0], g.aim)
        r = round(6*c.sy)
        if g.action == 'breath':
            for j in range(y-r, y+r+1):
                if not 0 <= j < c.h:
                    continue
                for i in range(x, c.w):
                    c.p[j][i] = mix(c.p[j][i], 0xF6133F, .38)
                    if abs(j-y) == r and (i-int(t*34))%6 < 4:
                        c.dot(i, j, RED)
            for i in range(x, c.w, 10):
                c.line(i, y-2, i+2, y, GOLD)
                c.line(i+2, y, i, y+2, GOLD)
        else:
            for i in range(x, c.w):
                d = min(r, (i-x)//3+1)
                for j in range(-d, d+1):
                    v = abs(j)/d + .13*sin(.6*i-t*42+j)
                    c.dot(i, y+j, (PEARL, GOLD, 0xFF6620, 0xF92245)[int(clamp(v)*3.99)])
                c.dot(i, y-round(d+2*sin(i+t*25)), GOLD)
    if g.shot:
        p = g.shot
        fire(c, *c.at(p.x, p.y), max(3, round(c.unit*4)), t,
             p.reflected, (p.vx, p.vy))


def eyes(c, u):
    openness = ease((u-1.98)/.6)
    if not openness:
        return
    r = round(c.unit*15)
    for side in (-1,1):
        x, y = c.at(60+side*24, 31)
        c.glow(x, y, round(r*1.7), 0xDD0029, .46*openness)
        for i in range(-r, r+1):
            f = i/r
            v = y-round(f*r*.35)
            height = round(r*.39*(1-f*f)*openness)
            for j in range(-height, height+1):
                color = mix(0xFFF990, 0xFF1C14, abs(f)+abs(j)/r)
                if abs(i) < (height-abs(j))*.56:
                    color = 0x16051D
                c.dot(x+i*side, v+j, color)
            c.dot(x+i*side, v-height-1, 0xFF310D)
            if height > 1:
                c.dot(x+i*side, v+height, 0xFF7F0F)
        if openness > .5:
            c.rect(x-3, y-2, 3, 2, PEARL)


def serpent(c, g, shadow=False):
    chain = joints(c, g)
    body(c, g, chain[62:], shadow)
    if not shadow:
        clouds(c, g.t, 1, g.phase == 3)
    body(c, g, chain[:62], shadow)
    talon(c, g, chain[55], shadow)
    head(c, g, shadow)


def scene(c, g):
    u = g.scene
    if u < 1.61:
        sky(c, g)
        clouds(c, g.t, 0)
        serpent(c, g)
        clouds(c, g.t, 2)
        sparks(c, g)
        c.tint(0, ease((u-1.43)/.18))
    elif u < 2.95:
        c.rect(0, 0, c.w, c.h, 0)
        eyes(c, u)
    else:
        light = max(0, 1-(u-2.95)*1.45, .72-abs(u-3.42)*5)
        for y, row in enumerate(c.p):
            row[:] = [mix(0x796BD2, 0xF4FCFF, 1-abs(y/c.h-.46))]*c.w
        for x in (.09, .37, .82, .96):
            bolt(c, round(x*c.w), u, .6)
        # Reveal the entire coiled silhouette in a wide shot.
        serpent(c, g, True)
        x, y = c.at(*g.head)
        c.rect(x-1, y-3, 5, 2, RED)
        c.dot(x+1, y-3, PEARL)
        c.tint(0, 1-light)


def world(c, g, title=False):
    if g.scene and g.boss is DRAGON:
        scene(c, g)
        return
    t = g.t
    shake = max(g.impact, g.hurt, .36 if g.action in ('strike','slash','wave') and g.timer > .05 else 0)
    c.pan = round(6*shake*sin(t*103)), round(5*shake*cos(t*91))
    sky(c, g)
    clouds(c, t, 0, g.phase == 3)
    if g.result == 'won':
        intact = [row[:] for row in c.p]
    if g.boss is DRAGON:
        serpent(c, g)
    else:
        ART[g.boss](c, g)
    if g.result == 'won':
        # A shower of embers dissolves the dragon into the dawn.
        for y, row in enumerate(c.p):
            for x in range(c.w):
                if (x*7+y*51)%103 < g.end*128:
                    row[x] = intact[y][x]
    clouds(c, t, 2, g.phase == 3)
    for i in range(c.w//6):
        x = int((i*37-t*7)%c.w)
        y = int((i*11-t*(3+i%4))%c.h)
        if y > .6*c.h:
            c.dot(x, y, GOLD if i%3 else PEARL)
    if g.scene:
        awakening(c, g)
        return
    if not title:
        if not g.result:
            if getattr(g, "field", ""):
                moon_field(c, g)
            attacks(c, g)
        if g.end < 1.25:
            hero(c, g)
        sparks(c, g)
        if g.hurt:
            c.tint(RED, g.hurt*.76)
        if g.impact:
            c.tint(GOLD, g.impact*.49)


def moon_field(c, g):
    """Trace both axes of each safe island, including narrow diagonal edges."""
    live = g.action != "mark"
    above = {}
    for j in range(4, c.h-4):
        y = (j-4-c.pan[1])/c.sy
        left = None
        for i in range(c.at(53,0)[0], c.w):
            x = (i-c.pan[0])/c.sx
            zone = g.zone(x,y)
            edge = GOLD if zone == 2 else 0x67FFAD
            if zone:
                c.p[j][i] = mix(c.p[j][i], edge, .22)
            else:
                stripe = (i+j+int(g.t*10))%9 < 2
                c.p[j][i] = mix(c.p[j][i], RED if live else 0xC33280,
                                (.65 if live else .31)+.16*stripe)
            for prev, dx, dy in ((left,-1,0),(above.get(i),0,-1)):
                if prev is not None and prev != zone:
                    if zone:
                        c.dot(i,j,edge)
                    else:
                        c.dot(i+dx,j+dy,GOLD if prev == 2 else 0x67FFAD)
            left = above[i] = zone
