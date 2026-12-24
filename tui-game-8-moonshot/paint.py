"""Drawing primitives for a two-pixel terminal cell."""
from math import cos, sin, sqrt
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


class Paper:
    def __init__(self, w, rows):
        self.w, self.h = w, rows*2
        self.p = [[BLACK]*w for _ in range(self.h)]
        self.labels = {}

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

    def cells(self):
        for y in range(self.h//2):
            yield [self.labels.get((x,y), ('▀' if a != b else ' ',a,b))
                   for x,(a,b) in enumerate(zip(self.p[2*y], self.p[2*y+1]))]

    def resize(self,w,h):
        if (w,h*2) != (self.w,self.h):
            xs = [int((i+.5)*self.w/w) for i in range(w)]
            self.p = [[row[x] for x in xs] for row in
                      (self.p[int((j+.5)*self.h/(2*h))] for j in range(h*2))]
            self.w,self.h = w,h*2

    def oval(self,x,y,a,b,c):
        for j in range(-b,b+1):
            d = round(a*sqrt(1-(j/(b+.25))**2))
            self.box(x-d,y+j,2*d+1,1,c)

    def poly(self, pts, c):
        # Scanline fill using a half-open vertical interval.
        edges = list(zip(pts,pts[1:]+pts[:1]))
        for j in range(max(0,min(y for x,y in pts)),min(self.h,max(y for x,y in pts))):
            xs = sorted(round(x+(j-y)*(u-x)/(v-y)) for (x,y),(u,v) in edges
                        if min(y,v) <= j < max(y,v))
            for l,r in zip(xs[::2],xs[1::2]):
                self.box(l,j,r-l+1,1,c)

    def stroke(self,x,y,u,v,r,c):
        n = max(abs(x-u),abs(y-v),1)
        for i in range(n+1):
            self.disk(round(x+(u-x)*i/n),round(y+(v-y)*i/n),r,c)

    def arc(self,x,y,a,b,start,end,c):
        n = max(2,round(abs(end-start)*max(a,b)*1.6))
        for i in range(n+1):
            t = start+(end-start)*i/n
            self.dot(round(x+a*cos(t)),round(y+b*sin(t)),c)


# Condensed scoreboard alphabet, stems encoded as bit columns.
FONT = {
    '0':[62,65,65,62], '1':[66,127,64], '2':[98,81,73,70],
    '3':[34,65,73,54], '4':[24,20,18,127], '5':[39,69,69,57],
    '6':[62,73,73,50], '7':[1,113,13,3], '8':[54,73,73,54], '9':[38,73,73,62],
    'A':[126,9,9,126], 'B':[127,73,73,54], 'C':[62,65,65,34],
    'D':[127,65,65,62], 'E':[127,73,73,65], 'F':[127,9,9,1],
    'G':[62,65,73,58], 'H':[127,8,8,127], 'I':[65,127,65],
    'K':[127,8,20,99], 'L':[127,64,64,64], 'M':[127,2,12,2,127],
    'N':[127,6,24,127], 'O':[62,65,65,62], 'P':[127,9,9,6],
    'R':[127,9,25,102], 'S':[38,73,73,50], 'T':[1,1,127,1,1],
    'U':[63,64,64,63], 'V':[31,32,64,32,31], 'W':[63,64,56,64,63],
    'Y':[7,8,112,8,7], '!':[95], ' ':[0,0]
}


def letters(c, word, cx, y, scale=1, color=GOLD, bottom=None, lean=0, border=None):
    x = cx - ((sum(len(FONT[ch])+1 for ch in word)-1)*scale)//2
    pts = []
    for ch in word:
        for bits in FONT[ch]:
            for j in range(7):
                if bits & 1<<j:
                    pts.append((x+round((3-j)*lean), y+j*scale, j))
            x += scale
        x += scale
    if border:
        for a,b,j in pts:
            c.box(a-1,b-1,scale+2,scale+3,border)
    for a,b,j in pts:
        c.box(a,b,scale,scale,mix(color,bottom,j/6) if bottom else color)
