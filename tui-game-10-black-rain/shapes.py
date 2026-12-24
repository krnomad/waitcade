"""Solid scan lines in a 120 x 60 rain field. No drawing code here."""
from math import sin, cos, sqrt, ceil, floor

W, H = 120, 60
NAMES = ('WALKER', 'CRAWLER', 'WING', 'TWINS', 'TITAN')


class Body:
    def __init__(self, ident, x, y, scale):
        self.id, self.x, self.y, self.s = ident, x, y, scale
        self.rows = [set() for _ in range(H)]
        self.roof = [H] * W

    def oval(self, u, v, rx, ry):
        cx, cy = self.x + u*self.s, self.y + v*self.s
        a, b = rx*self.s, ry*self.s
        for y in range(max(0, ceil(cy-b)), min(H, floor(cy+b)+1)):
            span = a*sqrt(max(0, 1-((y-cy)/b)**2))
            self.rows[y].update(range(max(0, ceil(cx-span)), min(W, floor(cx+span)+1)))

    def limb(self, a, b, r, tip=None):
        if tip is None:
            tip = r
        n = max(1, ceil(max(abs(b[0]-a[0]), abs(b[1]-a[1]))*self.s/1.45))
        for i in range(n+1):
            f = i/n
            size = r+(tip-r)*f
            self.oval(a[0]+(b[0]-a[0])*f, a[1]+(b[1]-a[1])*f, size, size)

    def finish(self):
        for y, row in enumerate(self.rows):
            for x in row:
                if self.roof[x] == H:
                    self.roof[x] = y
        return self

    def has(self, x, y):
        return 0 <= y < H and x in self.rows[y]


def walker(i, x, t, s):
    step = sin(t*3.4+i*2)
    b = Body(i, x, 55-25*s+abs(step)*1.4, s)
    b.oval(0, -13, 5.4, 6.8)
    b.oval(0, 0, 10, 13)
    b.oval(0, -5, 14, 5)
    for d in (-1, 1):
        elbow = (d*15+step*2, 3+d*step*3)
        b.limb((d*11, -5), elbow, 4, 3)
        b.limb(elbow, (d*16-step, 13+d*step*4), 3, 2)
        knee = (d*6+step*3, 16)
        b.limb((d*4, 8), knee, 4, 3)
        b.limb(knee, (d*8+step*4, 24-max(0, d*step)*4), 3, 2.5)
    return b.finish()


def crawler(x, t, s, d):
    b = Body(0, x, 44+1.1*cos(12*t), s)
    b.oval(-4*d, 0, 12, 6.5)
    b.oval(9*d, 1, 6, 4.5)
    for side in (-1, 1):
        for j in range(3):
            phase = 10*t+j*2+side*1.5
            knee = (side*(12+4*j)+cos(phase)*2, -7+j*2+sin(phase)*2)
            foot = (side*(16+5*j)+cos(phase)*4, 10-4*max(0, sin(phase)))
            b.limb((side*5, 1), knee, 2.2, 1.6)
            b.limb(knee, foot, 1.6, .7)
    return b.finish()


def wing(x, t, s):
    flap = sin(5.6*t)
    b = Body(0, x, 27+7*sin(2*t)+1.5*flap, s)
    b.oval(0, 0, 8, 9.5)
    b.oval(0, -6, 4.2, 4.5)
    for d in (-1, 1):
        joint = d*15, -6+flap*7
        b.limb((d*3, 0), joint, 4, 3)
        for j in range(4):
            tip = (d*(34-4*j), -7+5*j+flap*(15-2*j))
            b.limb(joint, tip, 3.5, .85)
        b.limb((0, 4), (d*6, 14), 3, .7)
    return b.finish()


def hand(t, s, side, x=None):
    # A reaching palm, a hooked thumb and four independently curling fingers.
    if x is None:
        x = 60 + side*(24+14*cos(1.45*t))
    b = Body(0, x, 35+5*sin(2*t), s)
    b.oval(0, 0, 14, 12)
    b.limb((3*side, 6), (23*side, 34), 9, 12)
    b.limb((-10*side, 2), (-20*side, -4), 5, 3.2)
    b.limb((-20*side, -4), (-21*side, -12+sin(t*3)*3), 3, 2)
    for j, h in enumerate((19, 27, 23, 15)):
        u = (j-1.5)*7.5*side
        curl = sin(t*3+j)*3
        joint = (u*1.25, -h*.69)
        b.limb((u, -4), joint, 3.6, 2.6)
        b.limb(joint, (u*1.46+curl*.62, -h+curl), 2.6, 2)
    return b.finish()


def bodies(stage, t, progress, remaining, side):
    s = .82+.44*progress
    if stage == 0:
        return [walker(0, 60+side*(5+min(17, max(0, t-5)*6))*sin(t*.8), t, 1+.18*progress)]
    if stage == 1:
        a = 1.68*t
        return [crawler(60+side*32*sin(a), t, s, side if cos(a) > 0 else -side)]
    if stage == 2:
        # Hold a glide near each turn to give keyboard players a clear shot.
        arc = sin(1.48*t)
        return [wing(60+side*20*arc*(1.4-.4*arc*arc), t, s)]
    if stage == 3:
        offset = 28*sin(1.08*t)
        return [walker(i, 60+side*(1-2*i)*offset, t*1.3, s*.88)
                for i in sorted(remaining)]
    return [hand(t, .87+.38*progress, side)]
