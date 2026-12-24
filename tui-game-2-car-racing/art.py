"""SUNSHIFT pixel graphics. Each terminal cell contains two square pixels."""
import math
import random
import unicodedata
from math import sin, cos
from race import LANE

INK = 0x0A0D24
PANEL = 0x131833
WHITE = 0xFFF4DC
MINT = 0x6CFDE0
GOLD = 0xFFCF68
PINK = 0xFF869A
SOFT = 0xA8BCE2
BLUE = 0x405280


def mix(a, b, f):
    f = min(1, max(0, f))
    return sum(round((a >> n & 255) * (1-f) + (b >> n & 255) * f) << n
               for n in (16, 8, 0))


def width(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


class Canvas:
    def __init__(self, w, rows):
        self.w, self.h = w, rows * 2
        self.p = [[INK] * w for _ in range(self.h)]
        self.labels = {}

    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def rect(self, x, y, w, h, c):
        left, right = max(0, x), min(self.w, x+w)
        if right > left:
            for j in range(max(0, y), min(self.h, y+h)):
                self.p[j][left:right] = [c] * (right-left)

    def text(self, x, row, text, fg=WHITE, bg=None):
        if not 0 <= row < self.h//2:
            return
        for ch in text:
            n = width(ch)
            if 0 <= x and x+n <= self.w:
                color = self.p[row*2][x] if bg is None else bg
                self.labels[x, row] = (ch, fg, color)
                if n == 2:
                    self.labels[x+1, row] = None
            x += n

    def center(self, row, text, fg=WHITE, bg=None, offset=0):
        self.text((self.w-width(text))//2+offset, row, text, fg, bg)

    def cells(self):
        for y in range(self.h//2):
            a, b = self.p[y*2:y*2+2]
            yield [self.labels.get((x, y), ("▀", top, bottom) if top != bottom
                                   else (" ", bottom, bottom))
                   for x, (top, bottom) in enumerate(zip(a, b))]


# Sky top, mid, horizon, solar disc, distant ridge, foreground ridge, ground, verge.
PALETTES = {
    "솔빛 산맥": (0x14475B, 0x63BDA7, 0xFFDB84, 0xFFF5BF, 0x417C79, 0x193C51, 0x327064, 0x95AD60),
    "달빛 염전": (0x251753, 0x7146AE, 0xF09FCC, 0xF7F4FF, 0x8E64B6, 0x544A94, 0x736CBF, 0xD3B3DD),
    "설원 능선": (0x264477, 0x7CACE3, 0xFFDABE, 0xFFFBE1, 0xBDDBFF, 0x6386BA, 0xB1D8FC, 0xEFFAFF),
    "노을 해안": (0x452787, 0xFC518E, 0xFFBA68, 0xFFF69C, 0xBE5386, 0x5D3E89, 0x218AA4, 0xFED288),
    "붉은 협곡": (0x572975, 0xF4536B, 0xFFD574, 0xFFFAD1, 0xDA604F, 0x903450, 0xE67B4C, 0xFEAB62),
    "유리 항만": (0x144277, 0x378EAA, 0xFAC692, 0xF9FEDE, 0x557DA6, 0x1D3B62, 0x20799B, 0x579AA8),
    "네온 항구": (0x100F41, 0x4038A0, 0xFC60AB, 0xB5FDFF, 0x683693, 0x1E1852, 0x23438E, 0x6A59C4),
    "새벽 대교": (0x183779, 0x4CA9C3, 0xFFB095, 0xFFFBD1, 0x9167AB, 0x424581, 0x246792, 0x6690BF),
}


def scenery(c, top, horizon, road, pan, t):
    high, mid, low, sun, far, near, water, _ = PALETTES[road]
    height = horizon-top
    night = road == "네온 항구"
    sx = round(c.w * .69 - pan)
    radius = round(height * (.24 if night else .39))
    sy = horizon - round(height * (.64 if night else .41))
    for j in range(height):
        u = j / height
        sky = mix(high, mid, u/.56) if u < .56 else mix(mid, low, (u-.56)/.44)
        y = top+j
        c.rect(0, y, c.w, 1, sky)
        dy = y-sy
        if abs(dy) <= radius:
            span = round(math.sqrt(radius**2 - dy**2))
            if night or dy < 0 or dy % 3 != 2:
                c.rect(sx-span, y, 2*span+1, 1, mix(sun, low, dy/radius))
    for i in range(c.w // 5):
        x = round((i*59.37 - pan*.35) % c.w)
        y = top + int((i*7.13) % (height*.52))
        if (x-sx)**2 + (y-sy)**2 > (radius+1)**2 and sin(t*2+i*4) > -.3:
            c.dot(x, y, WHITE if night else 0xFFC5BA)
    if not night:
        for i in range(6):
            x = round((i*33+t*1.2-pan*1.4) % (c.w+19))-14
            y = top+round(height*(.39+(i*7%5)*.085))
            c.rect(x, y, 5+i, 1, mix(mid, low, .68))
            c.rect(x+3, y-1, 2+i//2, 1, mix(mid, low, .5))

    for layer, color in enumerate((far, near)):
        for x in range(c.w):
            u = (x + pan*(1+layer*.6))/height
            wave = .19 + .12*sin(3*u+layer*4) + .06*cos(8*u) + .035*sin(15*u)
            if road == "붉은 협곡":
                wave = round(wave*7)/5 + .09
            elif night or road == "유리 항만":
                block = int(u*6)
                wave = .15 + ((block*39 + 13*layer) % 17)/42
            else:
                wave *= min(1, abs(x-sx) / (radius*1.3))
            size = max(0, round(height * wave * (1-.35*layer)))
            c.rect(x, horizon-size, 1, size, color)
            if night and layer and x % 2:
                for j in range(2, size, 2):
                    if (j*x+int(u*9)) % 5 < 2:
                        c.dot(x, horizon-j, (PINK, MINT, GOLD)[x%3])
    c.rect(0, horizon, c.w, c.h-horizon, water)
    for y in range(horizon, c.h):
        if road == "붉은 협곡":
            if y % 3 == 0:
                c.rect(0, y, c.w, 1, mix(water, near, .21))
        else:
            depth = (y-horizon)/height
            c.rect(0, y, c.w, 1, mix(water, high, depth*.58))
            shimmer = round(sx + 2*sin(5*t+y*19))
            c.rect(shimmer-y%6, y, y%9+1, 1, sun if y%3 else low)
        for i in range(4):
            x = int((y*43+i*29+t*(1+y%3)-pan) % c.w)
            c.rect(x, y, 1+(y+i)%5, 1, mix(water, sun, .35 if i else .62))


# A mirrored, hand-pixelled rear view. Each row ends at the centreline.
COUPE = (
    "     hhhhhh",
    "    hjggggg",
    "   hjgwgggg",
    "  bjjjjjjjj",
    "hhhhhbbbbbb",
    "bdrrrrdgggg",
    "bdllllbgggg",
    " jbbbbbbdpp",
    " gjjddddddd",
    " gggeeddddd",
    " ggg       ",
)
PAINT = ((0x16E6D2, 0x97FFF0, 0x128597), (0xFFBB2D, 0xFFF195, 0xC74438),
         (0xE642AC, 0xFFAFDC, 0x922F8E), (0x6693FF, 0xAAFCFF, 0x334BA3),
         (0xF6F0EE, 0xFFFFFF, 0x9497C1))


def coupe(c, x, base, size, paint=0, steer=0, brake=False, fire=0):
    body, hi, shade = PAINT[paint]
    pal = dict(b=body, h=hi, j=shade, d=0x2B1E47, g=0x110F26, w=0x7084AD,
               r=0xFFF291 if brake else 0xFF375F, l=0xFF4444 if brake else 0xA92752,
               p=WHITE, e=0x988EAF)
    half = max(1, round(size/2))
    if size < 9:
        if half >= 2:
            c.rect(x-half+1, base-3, 2*half-1, 1, hi)
            c.rect(x-half+1, base-2, 2*half-1, 1, INK)
        c.rect(x-half, base-1, half*2+1, 2, INK)
        c.rect(x-half, base-1, half*2+1, 1, body)
        c.dot(x-half, base, PINK)
        c.dot(x+half, base, PINK)
        return
    c.rect(x-half, base, 2*half+1, 1, 0x16122C)
    c.rect(x-half+1, base-1, 2*half-1, 1, 0x16122C)
    if fire:
        for side in (-1, 1):
            for j in range(1, 4+fire%2):
                c.rect(x+side*(half//2)-1, base-1+j, 3 if j < 3 else 2, 1,
                       (WHITE, MINT, 0x00B1FF, 0x765BFE)[j-1])
    for j in range(half+1):
        row = COUPE[round(j*10/half)]
        lean = round(steer*(1-j/half)*1.6)
        for i in range(-half, half+1):
            key = row[10-round(abs(i)*10/half)]
            if key in pal:
                c.dot(x+i+lean, base-half+j, pal[key])


def indicator(c, x, y, size, car):
    side = car.signal
    half = max(1, round(size/2))
    lamp = 0xFFFF58 if int(car.change_time * 6) % 2 == 0 else 0xFF852F
    tip = x + side*(half+3)
    cy = y - (half//2 if size >= 9 else 1)
    c.rect(x+side*half-1, cy, 2, 1, lamp)
    for dy in (-1, 0, 1):
        c.dot(tip-side*abs(dy), cy+dy, lamp)


def oil_patch(c, x, y, span):
    # Bright edges and a streak of reflected colour survive 256-colour terminals.
    r = max(2, round(span*.21))
    h = max(1, round(r*.38))
    for dy in range(-h, h+1):
        dx = round(r*(1-.55*(dy/h)**2))
        c.rect(x-dx, y+dy, 2*dx+1, 1, 0x070513)
        c.dot(x-dx, y+dy, 0xCC65FF)
        c.dot(x+dx, y+dy, MINT)
    c.rect(x-r//2, y-h+1, max(1, r//2), 1, 0x9367FF)
    c.dot(x+1, y-h, PINK)


def palm(c, x, base, size, side):
    shadow, green, light = 0x281641, 0x144665, 0x239078
    trunk = max(1, size//10)
    for i in range(size):
        dx = round(side * .19*i*i/size)
        c.rect(x+dx-trunk//2, base-i, trunk, 1, shadow)
        if trunk > 1 and i%3:
            c.dot(x+dx-side*(trunk//2), base-i, 0x89416B)
    x += round(side*.19*size)
    y = base-size
    for direction in (-1, 1):
        for k, (length, rise, drop) in enumerate(((.42,.73,.06), (.67,.53,.25), (.4,.19,.52))):
            for i in range(1+round(size*length)):
                f = i/(size*length)
                v = y+round(size*((rise+drop)*f*f-rise*f*1.7))
                thick = max(1, round(size*(1-f)*.15))
                c.rect(x+direction*i, v, 1, thick+(i%2), shadow)
                c.dot(x+direction*i, v, light if k == 1 else green)


def roadside(c, x, y, size, side, road, turn):
    if size < 3:
        c.rect(x, y-size, 1, size, INK)
        return
    if turn * side < -.4 and road != "새벽 대교":
        r = max(1, size//4)
        c.rect(x, y-size//2, 1, size//2+1, INK)
        c.rect(x-r, y-3*r, 2*r+1, 2*r+1, GOLD)
        for j in range(-r, r+1):
            c.rect(x+side*(abs(j)-r//2)-r//4, y-2*r+j, 1+r//2, 1, INK)
    elif road == "새벽 대교":
        r = max(1, size//10)
        c.rect(x-r//2, y-size, r, size, 0x4C4D91)
        c.rect(x-r//2, y-size, 1, size, 0xFFECCD)
        c.rect(x-r, y-size, r*2, r, PINK)
        for j in range(size):
            c.dot(x+side*round(j*.39), y-size+j, 0xFDC3BB)
    elif road == "유리 항만":
        r = max(1, size//6)
        c.rect(x-r, y-size, 2*r, size, WHITE)
        for k in (2, 4):
            c.rect(x-r, y-k*r, 2*r, r, 0xDE465C)
        c.rect(x-r-1, y-size-1, 2*r+2, 2, INK)
        c.rect(x-r, y-size-r-1, 2*r, r, GOLD)
    elif road in ("솔빛 산맥", "설원 능선"):
        c.rect(x, y-size, 1, size, INK)
        for j in range(size-1):
            r = (j+j%4)//4
            c.rect(x-r, y-size+j, 2*r+1, 1, WHITE if road == "설원 능선" and j%4 < 2 else 0x154456)
    elif road == "노을 해안":
        palm(c, x, y, size, side)
    elif road == "붉은 협곡":
        r = max(1, size//6)
        c.rect(x-r//2, y-size, r, size+1, 0x4A294A)
        for s in (-1, 1):
            h = y-size//2+s*r
            c.rect(x+2*s*r, h-2*r, r, r*2, 0x4A294A)
            c.rect(min(x, x+2*s*r), h-r, 3*r, r, 0x4A294A)
    else:
        r = max(1, size//9)
        c.rect(x-r//2, y-size, r, size, INK)
        c.rect(x if side < 0 else x-4*r, y-size, 4*r, r, MINT if side > 0 else PINK)
        c.rect(x if side < 0 else x-4*r, y-size+r, 4*r, 1, WHITE)

def gate(c, x, y, span, finish):
    r = max(1, span//16)
    top = y-round(span*.73)
    for side in (-1, 1):
        c.rect(x+side*span-r//2, top, r, y-top, WHITE)
    c.rect(x-span-r//2, top, 2*span+r, 3*r, INK)
    for j in range(3):
        for i in range(j%2, 2*span//r+1, 2):
            c.rect(x-span-r//2+i*r, top+j*r, r, r, WHITE if finish else MINT)


def highway(c, g, t, menu=False):
    w, h = c.w, c.h
    horizon = round(h * (.48 if menu else .43))
    base = h - (12 if menu else 10)
    depth = base-horizon
    bend = .37 if menu else g.curve(65)
    dist = t*15 if menu else g.distance
    shake = round(1.5*sin(80*t)) if g.impact else 0
    cx = w//2 + shake
    pan = bend*w*.18 + g.x*w*.04
    scenery(c, 0 if menu else 4, horizon, g.road, pan, t)
    verge = PALETTES[g.road][-1]
    # A point z metres ahead projects at scale u = focal / (focal + z).
    focal = 32
    # Use the same road centre and scale for lane markings, props and traffic.
    def project(u):
        x = cx + w*(bend*.33*(1-u)**2 - g.x*.22*u)
        return round(x), horizon+round(depth*u), w*.39*u

    surface = getattr(g, "surface", "건조")
    tint = {"모래":0xAB653C, "젖음":0x336C9F, "눈길":0xA1BFE0}.get(surface)
    for y in range(horizon, h):
        u = max(.015, (y-horizon)/depth)
        x, _, span = project(u)
        z = dist + focal*(1/u-1)
        band = int(z/6) % 2
        r = max(1, round(span))
        edge = max(1, round(span*.067))
        ground = mix(verge, INK, .16*band)
        c.rect(x-round(span*1.55), y, round(span*3.1)+1, 1, ground)
        c.rect(x-r-edge, y, 2*(r+edge)+1, 1, WHITE if band else 0xFF3364)
        road = mix(0x795276, 0x27233F if band else 0x2E284A, u**.55)
        if tint:
            road = mix(road, tint, .4)
        c.rect(x-r, y, 2*r+1, 1, road)
        for sign in (-1, 1):
            c.dot(x+sign*r, y, 0xFFC1B0)
            if int(z/8) % 2 and r > 2:
                line = max(1, round(span*.04))
                c.rect(x+sign*round(span/3)-line//2, y, line, 1, 0xE5C9DC)

    if getattr(g, "gates", None):
        pos, side = g.gates[0]
        gap = pos-g.distance
        if 0 <= gap < 180:
            x, y, span = project(focal/(gap+focal))
            gate(c, x+side*round(.61*span), y, max(2, round(.38*span)), False)
    if getattr(g, "goal", "") in ("전","결") and -6 < g.gap < 180:
        x, y, span = project(focal/(g.gap+focal))
        # Non-contact pace marker, distinct from solid traffic.
        for j in range(3):
            c.rect(x-3+j, y-4+j, 7-2*j, 1, GOLD)
        c.rect(x-round(span), y, round(span*2), 1, GOLD)
    if not menu and g.slick:
        gap, lane = g.slick
        x, y, span = project(focal/(gap+focal))
        oil_patch(c, x + round(lane*LANE*span), y, span)
    objects = []
    for side in (-1, 1):
        first = (21 + side*4 - dist) % 27 - 8
        for i in range(6):
            gap = first + 27*i
            objects.append((gap, side, None))
    for car in g.cars:
        objects.append((car.gap, 0, car))
    if not menu and g.left < 165:
        objects.append((g.left, 0, None))
    for gap, side, car in sorted(objects, key=lambda item: -item[0]):
        u = focal/(gap+focal)
        x, y, span = project(u)
        if side:
            size = min(round(span*.68), round(depth*1.4*u))
            roadside(c, x+side*round(1.21*span), y, size, side, g.road, bend)
        elif car:
            car_x = x + round(car.x*span)
            size = min(span*.44, depth*1.25*u)
            coupe(c, car_x, y, size, car.paint)
            if car.signal:
                indicator(c, car_x, y, size, car)
        else:
            gate(c, x, y, round(span*1.06), g.stage == 2)

    px = cx+round(w*.17*g.x)
    size = min(round(w*(.25 if menu else .198)), 2*depth-4)
    if g.offroad or g.impact or g.boost:
        rng = random.Random(int(t*20))
        for _ in range(w//4):
            side = rng.choice((-1, 1))
            if g.boost:
                xx, yy = cx+side*rng.randint(w//3, w//2), rng.randrange(horizon+3, base)
                c.rect(xx, yy, 3, 1, rng.choice((MINT, WHITE, PINK)))
            else:
                xx = px+side*rng.randrange(size//4, size)
                c.dot(xx, base+rng.randrange(-3, 4), rng.choice((GOLD, WHITE, PINK)))
    if g.skid:
        for side in (-1, 1):
            for i in range(4):
                c.rect(px+side*size//3-round(g.slide*i), base+i, 3, 1, INK)
                c.dot(px+side*(size//2+i), base-i%3, SOFT)
    steer = -g.slide*1.7 if g.skid else g.steer
    coupe(c, px, base, size, 4 if g.impact and int(t*14)%2 else 0,
          steer, g.brake, int(t*30)+1 if g.boost else 0)


LETTERS = {
    "S": ("01111","11000","11000","01110","00011","00011","11110"),
    "U": ("11011","11011","11011","11011","11011","11011","01110"),
    "N": ("11001","11101","11101","11111","10111","10111","10011"),
    "H": ("11011","11011","11011","11111","11011","11011","11011"),
    "I": ("1111","0110","0110","0110","0110","0110","1111"),
    "F": ("11111","11000","11000","11110","11000","11000","11000"),
    "T": ("111111","111111","001100","001100","001100","001100","001100"),
}


def logo(c, y):
    scale = 2 if c.w >= 112 else 1
    start = c.w//2-20*scale-7
    for layer in (1, 0):
        x = start
        for letter in "SUNSHIFT":
            bitmap = LETTERS[letter]
            for j, row in enumerate(bitmap):
                color = (WHITE, 0xFFF6AD, GOLD, 0xFF974F, 0xFF5963, 0xFF417D, 0xFD65BD)[j]
                for i, bit in enumerate(row):
                    if bit == '1':
                        dx = x+i*scale+(7-j)//3
                        if layer:
                            c.rect(dx-1, y+j-1, scale+2, 4, INK)
                        else:
                            c.rect(dx, y+j, scale, 1, color)
            x += len(bitmap[0])*scale+2
    for side in (-1, 1):
        for j, color in enumerate((GOLD, PINK, MINT)):
            length = min(7, (c.w-40*scale-18)//2)-2*j
            x = c.w//2+side*(20*scale+9)+1-j
            c.rect(x-length if side < 0 else x, y+1+2*j, length, 1, color)
