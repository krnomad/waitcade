"""The tide dragon. A moving spline carries the ribs, scales, fins and mane."""
from math import cos, hypot, sin
from battle import ease
from pixels import GOLD, PEARL, mix

# Painted in profile. Origin (16, 10) is the hinge of the jaw.
SKULL = (
    "      vvv           gg",
    "  vvvvfffvv    g  ggwg",
    "    vffooffvv  gggggg   g",
    "vvv  vffggggffggffgggggg",
    " vffvvfoggwwgggoofffiig      mm",
    "  vfofbbttggggggffitmmmi   mmhhk",
    "  vvfbttmhhiikkkkkttttmmmmmhttbbk",
    " vffbtmtbbkkwgggkktbbttthhtbkkkik",
    "vfoobthtbvffkwgggkitttbbbbbbtttbk",
    "  vffbbvfogggkkkkkibbtthmmmmmmmk",
    " vfoobvoggffbbbbibmmwwwgwwwgwwkk",
    "vffbbfogffbttbbikkkgwwkvgwkvwwk",
    "vfbbvofbbtmtbbkkkvvvwkvvwvvvwk",
    " bvvvfbbbtbbkkvrrrrkvvvvvvvvk",
    "v  vffbttbkkvrrffrrvv",
    "  vffbbbkki",
    " vffbkk",
    " vf",
)
JAW = (
    "      w      w",
    "rwwr  ww  w  ww",
    "vrrrfffrrrrrrrvk",
    "bkkgggggggggggk",
    "tttbbbbttttttbk",
    "bbttttttbbbbkk",
    "fbbbbkkk",
    "ofkk",
)
PAINT = dict(k=0x08081D, i=0x112244, b=0x16546A, t=0x19958F, m=0x52DFC1,
             h=0xB2FFE1, v=0x621736, f=0xDE3433, o=0xFF772D, g=0xFFBF45,
             w=0xFFF9C4, r=0xF53C61)
NIGHT_PAINT = dict(PAINT, b=0x44205D, t=0x8D3478, m=0xE76387, h=0xFFDBAD,
                   v=0x440D35, f=0xCC1349, o=0xFF4439)


def spine(g):
    """Catmull-Rom interpolation of a traveling wave with variable depth."""
    t = g.t*(1.23 if g.phase == 3 else 1)
    x, y = g.head
    lunge = max(0, x-28)
    controls = [
        (x, y, 1), (x-9, y+1, 1), (6+lunge*.47, 24+sin(t)*4, .94),
        (12+lunge*.24, 10+cos(t)*3, .83), (32+lunge*.12, 8, .75),
        (52, 20, .65), (67, 24, .51), (80, 7, .4), (104, 7, .42),
        (113, 23, .55), (104, 38, .57), (76, 39, .56),
        (61, 46, .78), (73, 56, .89), (105, 53, .91),
        (123, 44, .8), (129, 52, .65), (107, 64, .56),
        (70, 65, .48), (40, 56, .45), (21, 57, .28), (9, 63, 0)]
    if g.scene >= 2.95:
        controls = [(x,y,1.2), (17,38,1.16), (7,26,1.1), (18,10,.89),
                    (45,5,.68), (73,13,.63), (102,8,.47), (114,20,.5),
                    (102,32,.7), (81,30,.8), (73,45,.9), (92,57,.93),
                    (114,52,.78), (128,42,.64), (125,57,.55), (91,66,.47),
                    (58,57,.39), (34,56,.36), (10,63,.1)]
    elif g.scene:
        # Unwind the neck as the head rises toward the moon.
        u = ease(g.scene/1.28)
        for i, (a, b) in enumerate(((31,35),(12,30),(12,13),(34,7),(53,10),
                                    (74,7),(107,7)), 2):
            ox, oy, z = controls[i]
            controls[i] = ox+(a-ox)*u, oy+(b-oy)*u, z
    moving = []
    for i, (a, b, z) in enumerate(controls):
        if i >= 3:
            a += 5*cos(i*1.31-t*1.21)
            b += (3 if i in (3,4) else 5)*sin(i*1.29-t*1.72)
            z += .09*sin(i-t*1.7)
        moving.append((a, b, max(.05, z)))
    points = [moving[0], *moving, moving[-1]]
    for i in range(len(moving)-1):
        axes = tuple(zip(*points[i:i+4]))
        for j in range(12):
            u = j/12
            yield tuple(b+.5*u*((c-a)+u*((2*a-5*b+4*c-d)+u*(3*(b-c)+d-a)))
                        for a, b, c, d in axes)


def joints(c, g):
    points = [(x*c.sx, 4+y*c.sy, z) for x, y, z in spine(g)]
    chain = []
    length = 0.
    for i, (x, y, z) in enumerate(points[:-1]):
        a, b, _ = points[i+1]
        d = max(.001, hypot(a-x, b-y))
        chain.append((round(x)+c.pan[0], round(y)+c.pan[1],
                      (a-x)/d, (b-y)/d, max(1, z*6.6*c.unit), length, z))
        length += d
    return chain


def body(c, g, chain, shadow=False):
    pal = NIGHT_PAINT if g.phase == 3 else PAINT
    # Colder values and fewer specular highlights on the distant coils.
    shades = []
    for j in range(10):
        shades.append({k: 0x211D4C if shadow else mix(0x28204C, v, .11+.092*j)
                       for k, v in pal.items()})
    last = -100
    for x, y, dx, dy, r, s, z in reversed(chain):
        p = shades[min(9, int(z*10))]
        # Outward normal points toward the dorsal ridge.
        nx, ny = dy, -dx
        if abs(s-last) >= max(2, r*.72):
            last = s
            n = r*(1.36+.24*sin(s*.55+g.t*5))
            a = round(x+nx*n+dx*r*.76)
            b = round(y+ny*n+dy*r*.76)
            for k in (-1, 0, 1):
                c.line(round(x+nx*r*.7+dx*k), round(y+ny*r*.7+dy*k), a, b,
                       p['o' if k == -1 else 'f'])
        c.disc(x, y, round(r), p['k'])
    for x, y, dx, dy, r, s, z in reversed(chain):
        p = shades[min(9, int(z*10))]
        nx, ny = dy, -dx
        # Offset cross sections for the plated belly, core and rim light.
        r0 = max(1, round(r)-1)
        c.disc(x, y, r0, p['g'])
        c.disc(x+round(nx*r*.2), y+round(ny*r*.2), round(r*.76), p['b'])
        c.disc(x+round(nx*r*.48), y+round(ny*r*.48), round(r*.42), p['t'])
    last = -100
    for x, y, dx, dy, r, s, z in reversed(chain):
        p = shades[min(9, int(z*10))]
        nx, ny = dy, -dx
        if abs(s-last) >= max(2.8, r*.78):
            last = s
            for k in ((-.35, .27) if r>3 else (.06,)):
                a = round(x+nx*r*k)
                b = round(y+ny*r*k)
                h = max(1, round(r*.24))
                c.dot(a, b, p['i'])
                for sign in (-1, 1):
                    c.line(a, b, a+round((dx+nx*sign)*h), b+round((dy+ny*sign)*h),
                           p['m' if k>0 else 't'])
            c.dot(round(x-nx*r*.74), round(y-ny*r*.74), p['v'])


def head(c, g, shadow=False):
    x, y = c.at(*g.head)
    t = g.t
    scale = max(.73, c.unit)*(1+.42*ease(g.scene/1.2))
    p = (NIGHT_PAINT if g.phase == 3 else PAINT).copy()
    if shadow:
        p = dict.fromkeys(p, 0x080619)
    elif g.impact > .19:
        p = {k: mix(v, PEARL, .78) for k, v in p.items()}
    def xy(a, b):
        return x+round(a*scale), y+round(b*scale)
    def stroke(path, color, thick=0):
        start = xy(*path[0])
        for point in path[1:]:
            end = xy(*point)
            c.line(*start, *end, color)
            if thick:
                c.line(start[0], start[1]+1, end[0], end[1]+1, color)
            start = end
    # Branching, backward-swept antlers.
    for path in (
        [(-4,-5),(-10,-11),(-15,-12),(-21,-17)],
        [(-11,-11),(-12,-16),(-15,-19)],
        [(-15,-12),(-19,-12),(-23,-14)],
        [(2,-7),(-1,-13),(-5,-15),(-8,-20)],
        [(-1,-13),(-1,-17),(1,-20)],
        [(-5,-15),(-9,-15),(-12,-18)]):
        if shadow:
            stroke(path, p['k'], 1)
            continue
        for a, b in ((-1, 0), (1, 0), (0, -1), (0, 2)):
            stroke([(u+a,v+b) for u,v in path], p['k'])
        stroke(path, p['o'], 1)
        stroke(path, p['w'])
    # Long forked mane and chin tassels.
    for i in range(10):
        a, b = -6+i*.77, -6+i*1.63
        path = [(a-j*(1+i*.02), b+j*(i-3)*.11+1.5*sin(t*4-i-j*.47))
                for j in range(15-i%4)]
        stroke(path, p['v'], 1)
        stroke(path[:-2], p['f'], 1)
        stroke(path[:-4], p['o' if i%3 else 'g'])
    gape = 1+sin(t*3)
    if g.action in ('fire', 'breath', 'burn'):
        gape = 3
    if g.scene:
        gape = 6*ease(g.scene/.8)*(1-ease((g.scene-1.17)/.36))
    if shadow:
        gape = 5
    def stamp(rows, left, top, tilt=0):
        for j in range(round(len(rows)*scale)):
            row = rows[min(len(rows)-1, int((j+.5)/scale))]
            for i in range(round(len(row)*scale)):
                k = row[min(len(row)-1, int((i+.5)/scale))]
                if k in p:
                    c.dot(x+round(left*scale)+i, y+round(top*scale+i*tilt)+j, p[k])
    stamp(JAW, -1, 3, gape/16)
    stamp(SKULL, -16, -10)
    # Burning pupil and two long, sinuous barbels.
    if not shadow:
        a, b = xy(0, -2)
        c.rect(a-1, b, 5, 2, 0x160D21)
        c.rect(a-1, b-1, 4, 1, 0xFF7324)
        c.rect(a, b, 3, 1, 0xFFFFD9)
        c.dot(a+2, b, 0xB31F16)
        c.dot(a+3, b, GOLD)
        c.glow(a, b, 4, 0xFF4A14, .31)
    for i in (0, 1):
        path = []
        for j in range(34):
            u = j/33
            a = 12 + (19 if i else 10)*sin(u*3.9) + sin(4*t+u*6)*u*4
            b = -1 + (18 if i else 22)*u + (4 if i else -4)*sin(u*6+t*2)*u
            path.append((a, b))
        stroke(path, p['g' if i else 'w'])


def talon(c, g, joint, shadow=False):
    x, y = joint[:2]
    p = PAINT if g.phase < 3 else NIGHT_PAINT
    if shadow:
        p = dict.fromkeys(p, 0x080619)
    u = c.unit
    for i in range(18):
        a = x+round(u*(i*.4+3*sin(i*.34)))
        b = y+round(u*(i*.77+sin(g.t*3)*i*.12))
        r = max(1, round((3-i*.075)*u))
        c.disc(a, b, r, p['k'])
        c.disc(a, b, r-1, p['t' if i%4 else 'b'])
    for j in (-1,0,1):
        q, v = a+round(j*4*u), b+round((4-abs(j))*u)
        c.line(a, b, q, v, p['m'])
        c.line(q, v, q-1, v+2, p['w'])
