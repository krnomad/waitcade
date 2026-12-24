"""A half-block canvas. Coordinates in the illustration are square pixels."""
from unicodedata import east_asian_width
from functools import lru_cache
import math

INK = 0x101529
TEXT = 0xfff0d1
GOLD = 0xffc957
MINT = 0x70f4cd
RED = 0xff7967
BLUE = 0x99b8e2
FIRE = 0xee6736
WINE = 0x692d37
BOARD = 0x21213b
FLAVORS = (0xff8c97, 0xffdf78)


def width(s):
    return sum(1+(east_asian_width(ch) in "WF") for ch in s)


def mix(a, b, t):
    t = min(1., max(0., t))
    return sum(round((a >> k & 255)*(1-t)+(b >> k & 255)*t)<<k for k in (0,8,16))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.pix = [[INK]*w for _ in range(2*h)]
        self.type = {}

    def box(self, x, y, w, h, c):
        left, right = max(0, x), min(self.w, x+w)
        if right > left:
            fill = [c]*(right-left)
            for j in range(max(y, 0), min(2*self.h, y+h)):
                self.pix[j][left:right] = fill

    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < 2*self.h:
            self.pix[y][x] = c

    def glow(self, x, y, r, c, s):
        for j in range(max(0,y-r), min(2*self.h,y+r+1)):
            for i in range(max(0,x-r), min(self.w,x+r+1)):
                d = 1-((i-x)**2+(j-y)**2)/r**2
                if d > 0:
                    self.pix[j][i] = mix(self.pix[j][i], c, d*d*s)

    def stamp(self, x, y, pattern, palette):
        for j, row in enumerate(pattern):
            for i, key in enumerate(row):
                if key in palette:
                    self.dot(x+i, y+j, palette[key])

    def text(self, x, row, s, fg=TEXT, bg=INK):
        for ch in s:
            n = width(ch)
            if 0 <= x <= self.w-n and 0 <= row < self.h:
                self.type[x,row] = (ch,fg,bg)
                if n == 2:
                    self.type[x+1,row] = None
            x += n

    def mid(self, row, s, fg=TEXT, bg=INK, x=None):
        self.text(((self.w if x is None else x*2)-width(s))//2, row, s, fg, bg)

    def band(self, row, bg, h=1):
        self.box(0, 2*row, self.w, 2*h, bg)

    def rows(self):
        for row in range(self.h):
            pixels = zip(self.pix[2*row],self.pix[2*row+1])
            yield [self.type.get((x,row), (" " if a == b else "▀",a,b))
                   for x,(a,b) in enumerate(pixels)]


# O edge, d toast, m raised dough, l glint, b shadow, p pupil.
FISH = (
".............OOOOO............",
"...........OOlmldO............",
".........OOlmldmdOO...........",
"......OOOddddddddddOO.....OOOO",
"....OOllmmmmdmlldmmmdoO.OOllmO",
"...OlmmmmmdmlmmdmlmmmdOOlmmddO",
"..OlmppmmmdmldmmdmldmmmmlmddO.",
".OlmpplpmmdmmdmldmmdmmmlmdOO..",
"OlmmpppmmmdmlmmdmldmmmmdOO....",
"OdmmmmmmmlmmdmldmmdmmmmmmdO...",
".OOmdmmmdmmdmlmmdmlmmddOmdOO..",
"OdmmddmdmmmdmmdmdmmdmdoOOlmdO.",
".OddmmmmmmmdllmddmdddoO..OmdO.",
"...OOdddddmdmddmdddoOO....OoO.",
".....OOOOdddddddoOOO.......OO.",
".........OOOOOOOO.............",
)
SMALL = (
".......OOO.........",
"......OlmdO........",
"...OOOdddddOO...OOO",
"..OlmmmdmmdmmOOOlmO",
".OlppmdmldmlmmmlmO.",
"OlmpmmdmmdmmdmdOO..",
"OdmmmdmldmlmmmmmO..",
".OdmmdmmdmmddOOmdO.",
"..OddmmdlmddO..OdO.",
"....OOdddoOO....OO.",
"......OOOO.........",
)
# outline, shadow, ridge, body, sparkle, pupil
IRON = (0x9caac3,0x101325,0x25304b,0x42506a,0x7183a1,0x121324)
BATTER = (0xaa6042,0xc88356,0xe8b16f,0xffe2a3,0xfff8d2,0x7d3e33)
TOAST = (0x7a3322,0xa54417,0xd9791e,0xffb73b,0xffec83,0x4b201e)
CRISP = (0xa54718,0xad4112,0xdf6b13,0xffac21,0xfff187,0x411621)
BURNT = (0xc64b26,0x251620,0x391e24,0x58312c,0x975038,0x1d1622)


@lru_cache(256)
def fish_pixels(w, h):
    shape = FISH if w >= 27 and h >= 15 else SMALL
    sx, sy = len(shape[0]), len(shape)
    body = {}
    for j in range(h):
        line = shape[min(sy-1,int((j+.5)*sy/h))]
        for i in range(w):
            token = line[min(sx-1,int((i+.5)*sx/w))]
            if token != ".":
                body[i,j] = "Oodmlp".index(token)
    return body


def fish(c, cx, cy, w, h, colors, flip=False, rim=True):
    body = fish_pixels(w,h)
    x, y = cx-w//2, cy-h//2
    if rim:
        for i,j in body:
            for dx,dy in ((0,-1),(-1,0),(1,0),(0,1),(0,2)):
                if (i+dx,j+dy) not in body:
                    c.dot(x+i+dx,y+j+dy,0x0d1021 if dy > 0 else 0x161a2c)
    def put(i,j,k):
        c.dot(x+(w-1-i if flip else i),y+j,colors[k])
    for (i,j),k in body.items():
        put(i,j,k)
    if w>=17 and h>=9:
        # Reinforce the eye and cheek after pixel scaling.
        ex,ey = round(w*.175),round(h*.44)
        for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
            put(ex+dx,ey+dy,5)
        if w>=24:
            put(ex,ey,4)
            put(ex+1,ey-1,5)
            put(ex+2,ey,5)
        put(1,ey+3,1)
        put(2,ey+3,1)
        put(3,ey+2,1)
        for j in range(-2,4):
            put(round(w*.31)+(1 if -1<=j<=1 else 0),ey+j,1)
        if w>=25:
            for col in range(3):
                for row in range(2):
                    sx = round(w*.42)+4*col
                    sy = ey-2+row*4+col%2
                    for dx,dy,k in ((0,0,4),(1,0,2),(1,1,1),(0,2,1)):
                        put(sx+dx,sy+dy,k)


HATS = (0xfb6349,0x8e82fc,0x57c7ac,0xf1a33f,0xed6a9f,0x5297ef,0x83ce69)
HEAD = ("....ww....","...whhw...","..hhahhh..",".hhaahhhh.",
        ".wwwwwwww.","bbaaaaabbb","bbssssssbb","sspsssspss",
        ".rsssssr..","..ssssss..",".hhhhhhhh.","hhaaaaahhh","hhhaaaahhh")
TINY = ("..ww..",".hhhh.","wwwwww","bssssb","spssps",".ssss.","hhhhhh","aahhaa")


def person(c, x, base, face, t, mood=0, tiny=False, breath=True):
    h = HATS[face]
    dark = mix(h, INK, .45)
    skin = (0xffcc95,0xffdcab,0xe89d68)[face%3]
    palette = dict(w=0xfff2d9,h=h,a=dark,b=(0x362133,0x65313a,0x1a1c37)[face%3],
                   s=skin,p=INK,r=0xfc7b61)
    bob = int(math.sin(t*3+face)>.65)
    if tiny:
        c.stamp(x-3,base-8-bob,TINY,palette)
        return
    y = base-13-bob
    for j,line in enumerate(HEAD):
        pad = len(line)-len(line.lstrip("."))
        c.box(x-6+pad,y+j-1,12-pad*2,3,0x241a34)
    c.stamp(x-5,y,HEAD,palette)
    if face in (1,4):
        for dx in (-5,3):
            c.box(x+dx,y+5,2,4,h)
    elif face in (2,5):
        c.box(x-3,y+4,7,1,h)
    c.box(x-1,y+9,2,1,0xba6249)
    if mood > 0 or (t+face)%4 < .14:
        for dx in (-3,1):
            c.dot(x+dx,y+7,INK)
            c.dot(x+dx+1,y+6,INK)
            c.dot(x+dx+2,y+7,INK)
        c.box(x-1,y+9,2,1,0xaa3d41)
    if mood < 0:
        c.dot(x-2,y+7,INK)
        c.dot(x+1,y+7,INK)
        c.box(x-1,y+9,2,1,INK)
        c.dot(x+2,y+8,0x8ef0ff)
    if breath:
        u = (t*.72+face*.2)%1
        for k in range(5):
            xx, yy = x+5+int(5*u)+k%3,y+9-int(u*5)-k//2
            if 0 <= xx < c.w and 0 <= yy < c.h*2:
                c.dot(xx,yy,mix(c.pix[yy][xx],0xe5fdff,(1-u)*.86))
    if mood > 0:
        c.stamp(x+6,y+1-bob,("r.r","rrr",".r."),dict(r=0xff5070 if mood==1 else GOLD))
    if mood < 0:
        c.stamp(x+6,y+1,("r","r",".","r"),dict(r=RED))


def alley(c, base, t, fans, festival):
    w = c.w
    for j in range(4,base):
        c.box(0,j,w,1,mix(0x151739,0x756594,j/base))
    for x in range(-6,w,9):
        top = base-10-(x*37%11)
        c.box(x,top,8,24,0x30325b)
        for j in range(top+1,base,3):
            for i in (1,4):
                c.box(x+i,j,2,1,0xcf8977 if (j+i+x)%3 else 0x524d7b)
    for x in range(-15,w,29):
        y = base-11-x%4
        c.box(x,y,28,16,0x392740)
        for i in range(1,28,5):
            c.box(x+i,y+2,4,6,0x894455)
            c.box(x+i,y+2,3,4,0xff9251)
            c.box(x+i,y+2,3,1,0xffcf77)
        for i in range(30):
            dy = min(i,29-i)//3
            c.box(x+i,y-dy,i%2+1,dy+2,0x272340)
            c.box(x+i,y-dy,1,2,0xb3cde6)
    c.box(0,base-4,w,4,0x8c9ac4)
    c.box(0,base-4,w,1,0xd8e6fc)
    for i in range(min(fans//2, w//7)):
        person(c, 6+(i*37)%(w-12), base-3, i%7, t, tiny=True)
    shade = {}
    for j in range(5,base):
        for i in range(w):
            k = c.pix[j][i],j>base-14
            if k not in shade:
                shade[k] = mix(k[0],0x151432,.38 if k[1] else .22)
            c.pix[j][i] = shade[k]
    if base >= 24:
        for x,sign,col in [(6,"분식",0xa94452),(w-11,"약국",0x14615e)]:
            c.box(x-1,base-18,6,4,col)
            c.text(x,(base-16)//2,sign,TEXT,col)
    for i in range(w*(2 if festival else 1)):
        j = int((i*13.63+t*(4+i%5)) % (base-4))+4
        x = int((i*37.17+math.sin(i+t)*2+t*1.3)%w)
        c.dot(x,j,(0xf9f8ff,0x9aaed8,0xd6e6ff)[i%3])
    for x in (1,w-3):
        c.box(x,5,2,base-5,0x6d3731)
        c.box(x,6,1,base-6,0xffab57)
    # Striped canvas, snow caps, alternating drops and tungsten bulbs.
    high = 5 if base >= 24 else 3
    for x in range(w):
        s = (x//6)%2
        c.box(x,4,1,high,(0xb83832,0xe96a37)[s])
        c.box(x,4,1,1+int(x%19 < 4),0xd7f2ff)
        c.box(x,high+3,1,1+int(x%6 in (1,2,3,4)),(0xf05d36,0xffa944)[s])
    for x in range(4,w,10):
        y = high+6+int(math.sin(x*.22+t*.8)>.5)
        c.box(x,high+4,1,y-high-4,0x462942)
        c.glow(x,y,7,0xff8125,.62+.15*math.sin(t*3+x))
        c.box(x-1,y,3,2,0xffb84f)
        c.box(x,y,1,2,0xfffee2)
    for x in (2,w-6):
        c.box(x,high+6,4,6,0xe23d27)
        c.box(x+1,high+6,2,6,0xff9144)
        c.box(x,high+8,4,1,0xffbc65)
        c.box(x+1,high+12,2,1,INK)
        c.glow(x+2,high+9,6,0xff591e,.3)
