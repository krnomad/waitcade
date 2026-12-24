"""Pixel art for Moonfin. Each terminal cell contains two square pixels."""
import math
import random
import unicodedata
from functools import lru_cache
from math import sin, cos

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

    def sprite(self, x, y, rows, palette, flip=False):
        for j, row in enumerate(rows):
            for i, key in enumerate(row[::-1] if flip else row):
                if key in palette:
                    self.dot(x+i, y+j, palette[key])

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


# Tail, dorsal fin, scales, illuminated belly and eye are separate colors.
FISH = (
    ("....ff...", "f..llbbb.", "bblbbbewb", "f..llwww.", "....f...."),
    ("....fff..", "l..lbbbl.", "bbblbbbel", "f.lbbwwww", "...ffww.."),
    ("...llb..", "..lwlbb.", "fbblbbeb", "..wbbww.", "...www.."),
    ("f....fff...", "lf..llbbbl.", ".bblbblbbeb", "lf..wwwwww.", "f....ff...."),
    ("...fbbl..", "l.bwbbwbl", "bbbwbbweb", "l.bwbbwbw", "...ffww.."),
    ("......ll...", "....llbbl..", "ffbbblbbbel", "....wwbbw..", "......ff..."),
    ("......ffw.", "....llf...", "f..lbbbbbl", "bbblbbwebb", "f..bbw....", "....fwwwww"),
    (".....lw....", "fl..lbbbbbl", ".bblbbwbbeb", "...bwwwwwww", "....ffwwww."),
    ("f....lflf..l.", "lf..llbbbbbl.", ".bblblblbbleb", "lf..bwwwwwwww", "f....ff..ff.."),
)
COLORS = (
    (0x1B9DA9, 0x30EAC2, 0x92FFDD), (0xDC556C, 0xFF8C67, 0xFFCB87),
    (0xF07B40, 0xFFBC39, 0xFFF15B), (0x8651D4, 0xBD83FF, 0xEFBDFF),
    (0xDC5234, 0xFF842F, 0xFFD34C), (0x4458DE, 0x599AFF, 0x5DFFE1),
    (0xAA386D, 0xFD5084, 0xFFABAC), (0x467ED6, 0x58BCFF, 0xACEBFF),
    (0xE97231, 0xFFB22B, 0xFFF082),
)


def fish(c, x, y, kind, t, flip=False, hidden=False, scale=1):
    rows = FISH[kind]
    f, b, light = COLORS[kind]
    pal = dict(f=f, b=b, l=light, w=WHITE, e=INK)
    if hidden:
        pal = dict.fromkeys(pal, 0x34476C)
    x -= len(rows[0])*scale//2
    y -= len(rows)*scale//2
    tail = sin(8*t+kind) > 0
    for j, row in enumerate(rows):
        for i, key in enumerate(row):
            if key in pal and not (i == 0 and tail):
                u = len(row)-1-i if flip else i
                c.rect(x+u*scale, y+j*scale, scale, scale, pal[key])
    if kind % 3 == 2 and not hidden:
        i = int(t*6) % 12
        if i < 6:
            c.dot(x+2*i*scale, y-1, WHITE if i%2 else GOLD)


def star(c, x, y, color, big=False):
    c.dot(x, y, color)
    if big:
        for i, j in ((-1,0), (1,0), (0,-1), (0,1)):
            c.dot(x+i, y+j, mix(0x593875, color, 0.54))


@lru_cache(maxsize=8)
def stars(w, h):
    r = random.Random(24)
    return [(r.randrange(w), r.randrange(h), r.random()*6.28)
            for _ in range(w*h//25)]


def landscape(c, top, horizon, t, dawn=0, title=False, region=0):
    w, h = c.w, horizon-top
    mx, my = int(w*0.825), top+round(h*0.39)
    radius = min(8, max(3, h//4))
    # Gradient and a pair of soft halos around the moon.
    high = mix(0x101337, 0x482D70, dawn)
    mid = mix(0x593983, 0xD45179, dawn)
    low = mix(0xFB8293, 0xFFCC75, dawn)
    sky, water = ((mid, 0x146286), (0xAD4966, 0x34678B), (0x217778, 0x10716C),
                  (0x547FC3, 0x385FAD), (0x953BA1, 0x563B87))[region]
    mid = mix(mid, sky, .78)
    for j in range(h):
        u = j/h
        base = mix(high, mid, u/0.64) if u < 0.64 else mix(mid, low, (u-0.64)/0.36)
        row = c.p[top+j]
        row[:] = [base]*w
        for x in range(max(0, mx-3*radius), min(w, mx+3*radius+1)):
            d = math.hypot(x-mx, j+top-my)/radius
            if d < 1:
                row[x] = mix(0xFFFADE, 0xFFBA77, (j+top-my)/radius)
            elif d < 3:
                row[x] = mix(base, 0xFF9B78, (3-d)**2/12)
    shimmer = int(t*10)/10
    for x, y, phase in stars(w, max(1, int(h*0.73))):
        if title and abs(w//2-x) < 22 and (h-13)//2-1 <= y <= (h-13)//2+8:
            continue
        if math.hypot(x-mx, y+top-my) > radius+1:
            glow = sin(shimmer*1.8+phase)
            star(c, x, y+top, mix(c.p[top+y][x], WHITE, .55+.45*glow),
                 glow > 0.96 and phase > 3)
    if region:
        for i in range(w//3):
            x = (i*37 + int(t*2)) % w
            y = top + int((i*17 + t*(1+i%3)) % h)
            if region == 1:
                c.rect(x, horizon-2-i%3, 2, 1, GOLD)
            elif region == 2:
                c.rect(x, top+int(h*(.23+.15*sin(x*.12+t))), 2, 1, MINT)
            elif region == 3:
                c.dot(x, y, WHITE)
            elif i%4 == 0:
                star(c, x, y, GOLD, True)
    # Shooting star and high cirrus.
    k = (t+0.8) % 9
    if k < 1.5:
        for i in range(10):
            x, y = int(w*.7-k*23)+i, top+int(k*7)-i//3
            if top <= y < horizon and 0 <= x < w:
                c.dot(x, y, mix(WHITE, c.p[y][x], i*.1))
    for i in range(8):
        x, y = int(w*.23*i+t*(1+i%3))%(w+20)-16, horizon-2-i%4
        c.rect(x, y, 5+i%4*3, 1, mix(c.p[y][0], 0xFFAC94, 0.4))
    for x in range(w):
        u = x/w
        ridge = (sin(u*20+1)+cos(u*41)+sin(u*75)*0.3+2.2)*h*.044
        c.rect(x, horizon-int(ridge), 1, int(ridge), 0x593969)
        cliff = int(max(0, (0.29-u)*.9, (u-.84)*1.5)*h + sin(x*.46)*.6)
        if cliff > 0:
            c.rect(x, horizon-cliff, 1, cliff, 0x25204A)
            if x%5 == 0:
                y = horizon-cliff
                c.rect(x, y-2-x%3, 1, 3+x%3, 0x25204A)
                c.rect(x-1, y-1, 3, 2, 0x25204A)
    # A tiny lighthouse on the headland.
    lx, ly = w//10, horizon-int(.14*h)
    for i in range(11):
        c.dot(lx+2+i, ly-6+round(i*sin(t)*.12), mix(0xFFDB92, c.p[ly-6][lx+2+i], i/10))
    c.sprite(lx-2, ly-8, ("..r..", ".rrr.", ".dwd.", "ddddd", ".wll.", ".rrr.", ".wll.", ".wll.", "ddddd"),
             dict(w=WHITE, l=0xBE8FAD, r=0xF56261, d=0x292040))
    for y in range(horizon, c.h):
        depth = (y-horizon)/(c.h-horizon)
        base = mix(water, 0x101033, depth**.68)
        if y == horizon:
            base = mix(0xFF94AD, 0xFFD086, dawn)
        elif y <= horizon+2:
            base = mix(0x574882, 0xA64786, dawn)
        c.p[y][:] = [base]*w
        spread = int(2+radius+depth*5)
        a = mx+round(2*sin(y+t*2))
        for x in range(max(0, a-spread), min(w, a+spread)):
            glint = .54+.22*sin(y*20+x*.41+shimmer*3)+.22*sin(12*y-shimmer*2)
            c.dot(x, y, mix(base, 0xFFBA96, glint*(1-depth)**4))
        if depth < .25:
            for i in range(w//9):
                x = int((i*31+y*7+sin(t*2+i)*3)%w)
                c.rect(x, y, 1+(y+i)%4, 1, mix(c.p[y][x], WHITE, .18+.16*sin(i+shimmer)))
    for i in range(w//2):
        x = (i*37+int(2*sin(t+i*2)))%w
        y = c.h-1-int((i*17+t*(1+i%3))%(c.h-horizon-3))
        c.dot(x, y, mix(c.p[y][x], 0x5CD8E3, .26+.19*sin(i+shimmer*2)))
    for x in range(w):
        n = round(1.3+sin(x*.36)+.6*cos(.93*x)+max(0, 8-min(x, w-x))*.6)
        c.rect(x, c.h-n, 1, n, 0x080E25)
        if x%7 in (0, 2, 5):
            for dy in range(2+(x*3)%6):
                c.dot(x+round(sin(t*1.6+x+dy*.6)), c.h-n-dy, 0x13526A if x%7 else 0x10717C)


def boat(c, x, y, t, catching=False):
    # (x, y) is the tip of the fishing rod.
    for i in range(7):
        c.dot(x-i, y+round(i*i/13), 0xFFD481)
    c.sprite(x-16, y-2, (
        "....w...w....",
        "....wwwww....",
        "....wkwkw....",
        ".w..wwwww....",
        ".wwrrrprrw...",
        "..w.wwwww....",
        "lllllllllllll",
        ".obbbbbbbbbo.",
        "..ddddddddd..",
    ), dict(w=WHITE, k=INK if t%4>.14 else WHITE, r=0xFF4268, p=0xBE2055,
            l=GOLD, o=0xFFB354, b=0xE4653E, d=0x7F3555))
    if catching:
        c.dot(x-10, y+1, PINK)
    c.rect(x-14, y+7, 9, 1, 0x224066)
    c.rect(x-17+round(sin(t*4)), y+6, 3, 1, WHITE)
    c.rect(x-4, y+6, 3, 1, WHITE)


FONT = {
    'M': ("10001","11011","10101","10101","10001","10001","10001"),
    'O': ("01110","10001","10001","10001","10001","10001","01110"),
    'N': ("10001","11001","11001","10101","10011","10011","10001"),
    'F': ("11111","10000","10000","11110","10000","10000","10000"),
    'I': ("111","010","010","010","010","010","111"),
}


def logo(c, y, t):
    letters = []
    x = (c.w-39)//2
    for letter in "MOONFIN":
        rows = FONT[letter]
        for j, row in enumerate(rows):
            for i, bit in enumerate(row):
                if bit == "1":
                    letters.append((x+i, y+j))
        x += len(rows[0])+1
    for x, v in letters:
        c.dot(x+1, v+1, 0x23183F)
        c.dot(x, v+1, 0x993E71)
    for x, v in letters:
        color = mix(0xFFF9D7, 0xFF9D76, ((v-y)/6)**2)
        if (x+v-int(t*24))%128 < 3:
            color = 0xFFFFFF
        c.dot(x, v, color)
