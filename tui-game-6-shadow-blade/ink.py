"""Drawing primitives for a two-pixel terminal cell."""
from functools import lru_cache
from math import sqrt
from unicodedata import east_asian_width

BLACK = 0x070c18
INK = 0x0b1221
PEARL = 0xfff5d8
WHITE = 0xffffff
GOLD = 0xffcf63
RED = 0xff4860
JADE = 0x65ffec
FOG = 0x9fbacd


def width(s):
    return sum(2 if east_asian_width(c) in 'WF' else 1 for c in s)


def mix(a,b,f):
    if f <= 0:
        return a
    if f >= 1:
        return b
    return (int((a>>16)*(1-f)+(b>>16)*f)<<16 |
            int((a>>8&255)*(1-f)+(b>>8&255)*f)<<8 |
            int((a&255)*(1-f)+(b&255)*f))


@lru_cache(65536)
def gray(c):
    v = min(255, int(((c>>16)*.299+(c>>8&255)*.587+(c&255)*.114)*1.22))
    return v*0x010101


class Paper:
    def __init__(self, w, rows):
        self.w, self.h = w, rows*2
        self.p = [[BLACK]*w for _ in range(self.h)]
        self.labels = {}
        self.scale = min(w/120, self.h/72)
        self.floor = round(self.h*.758)
        self.shake = 0

    def X(self, x):
        return round(x*(self.w-1)/120)+self.shake

    def dot(self,x,y,c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def box(self,x,y,w,h,c):
        l,r = max(x,0), min(x+w,self.w)
        if l >= r:
            return
        run = [c]*(r-l)
        for j in range(max(0,y),min(self.h,y+h)):
            self.p[j][l:r] = run

    def line(self,x,y,u,v,c):
        n = max(abs(x-u),abs(y-v),1)
        for i in range(n+1):
            self.dot(round(x+(u-x)*i/n), round(y+(v-y)*i/n), c)

    def disk(self,x,y,r,c):
        for j in range(-r,r+1):
            dx = round(sqrt(r*r-j*j))
            self.box(x-dx,y+j,2*dx+1,1,c)

    def glow(self,x,y,r,c,a):
        for j in range(max(0,y-r),min(self.h,y+r+1)):
            row = self.p[j]
            for i in range(max(0,x-r),min(self.w,x+r+1)):
                d = 1-((i-x)**2+(j-y)**2)/(r*r)
                if d > 0:
                    row[i] = mix(row[i],c,d*d*a)

    def wash(self, fn):
        colors = {}
        for row in self.p:
            for i,c in enumerate(row):
                if c not in colors:
                    colors[c] = fn(c)
                row[i] = colors[c]

    def text(self,x,y,s,fg=PEARL,bg=BLACK):
        for ch in s:
            n = width(ch)
            if x >= 0 and x+n <= self.w and 0 <= y < self.h//2:
                self.labels[x,y] = ch,fg,bg
                if n == 2:
                    self.labels[x+1,y] = None
            x += n

    def center(self,y,s,fg=PEARL,bg=BLACK):
        self.text((self.w-width(s))//2,y,s,fg,bg)
