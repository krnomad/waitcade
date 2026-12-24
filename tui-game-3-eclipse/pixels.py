"""Two RGB samples per cell, with optional terminal text over the bitmap."""
from functools import lru_cache
from math import cos, sin, sqrt, tau
from unicodedata import east_asian_width

INK = 0x090920
NIGHT = 0x151433
PEARL = 0xFFF8D9
GOLD = 0xFFCB61
RED = 0xFF536A
ICE = 0x78FFF8
LILAC = 0xD3A1FF
MIST = 0xA4B6DB


def mix(a, b, u):
    if u <= 0:
        return a
    if u >= 1:
        return b
    r = int((a >> 16)*(1-u)+(b >> 16)*u)
    g = int((a >> 8 & 255)*(1-u)+(b >> 8 & 255)*u)
    return (r << 16) + (g << 8) + int((a & 255)*(1-u)+(b & 255)*u)


def width(text):
    return sum(2 if east_asian_width(c) in 'WF' else 1 for c in text)


@lru_cache(maxsize=128)
def circle(r):
    return {(round(r*cos(i/r)), round(r*sin(i/r))) for i in range(round(r*tau)+1)}


class Canvas:
    def __init__(self, w, rows):
        self.w, self.h = w, 2*rows
        self.p = [[INK]*w for _ in range(self.h)]
        self.labels = {}
        self.sx, self.sy = w/120, (self.h-8)/64
        self.unit = min(self.sx, self.sy)
        self.pan = (0, 0)

    def at(self, x, y):
        return round(x*self.sx)+self.pan[0], 4+round(y*self.sy)+self.pan[1]

    def dot(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = color

    def rect(self, x, y, w, h, color):
        a, b = max(0, x), min(self.w, x+w)
        if a < b:
            band = [color]*(b-a)
            for j in range(max(0, y), min(y+h, self.h)):
                self.p[j][a:b] = band

    def line(self, x, y, a, b, color):
        n = max(1, abs(x-a), abs(y-b))
        for i in range(n+1):
            self.dot(x+round((a-x)*i/n), y+round((b-y)*i/n), color)

    def disc(self, x, y, r, color):
        for j in range(-r, r+1):
            d = round(sqrt(r*r-j*j))
            self.rect(x-d, y+j, d*2+1, 1, color)

    def ring(self, x, y, r, color):
        for dx, dy in circle(max(1, r)):
            self.dot(x+dx, y+dy, color)

    def glow(self, x, y, r, color, power):
        for j in range(max(0, y-r), min(y+r+1, self.h)):
            row = self.p[j]
            for i in range(max(0, x-r), min(x+r+1, self.w)):
                a = 1-((x-i)**2+(y-j)**2)/(r*r)
                if a > 0:
                    row[i] = mix(row[i], color, a*a*power)

    def tint(self, color, u):
        cache = {}
        for row in self.p:
            for i, c in enumerate(row):
                if c not in cache:
                    cache[c] = mix(c, color, u)
                row[i] = cache[c]

    def text(self, x, row, text, fg=PEARL, bg=INK):
        for ch in text:
            n = width(ch)
            if 0 <= x <= self.w-n and 0 <= row < self.h//2:
                self.labels[x, row] = (ch, fg, bg)
                if n == 2:
                    self.labels[x+1, row] = None
            x += n

    def center(self, row, text, fg=PEARL, bg=INK):
        self.text((self.w-width(text))//2, row, text, fg, bg)

    def cells(self):
        for y in range(self.h//2):
            yield [self.labels.get((x, y), ('▀' if a != b else ' ', a, b))
                   for x, (a, b) in enumerate(zip(self.p[y*2], self.p[y*2+1]))]
