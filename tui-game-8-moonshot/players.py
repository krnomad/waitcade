"""Articulated sprites for the five pitchers and number 08."""
from math import sin, pi
from derby import TURN, clamp, HANDS, CX, CY, DX, DY
from paint import WHITE, PEARL, GOLD, RED, JADE

EDGE = 0x150e2b
NAVY = 0x20204b
BLUE = 0x294e90
LIT = 0x5da8d6
SUIT = 0xffebbc
SHADE = 0xad97b1
SKIN = 0xffa358
SHADOW = 0xb74836
SCARLET = 0xf43838
DARK = 0x81183c
TEAM = (0x43cfff, 0xff4122, 0xc68aff, 0x26f2b0, 0xffcb40)


def lerp(a,b,f):
    return tuple(round(x+(y-x)*f) for x,y in zip(a,b))


def pitcher(c,g):
    p = g.pitch
    i = p.kind
    col = TEAM[i]
    # Each motion has a gather, stride, release and follow-through.
    t = 0 if g.state == 'title' else (g.age if g.state == 'pitch' else p.ideal)
    w = clamp(t/p.wind)
    if i == 4:
        w = min(.45,t*.99)+.55*clamp((t-p.wind+.55)/.55)
    gather = clamp(w*2)
    throw = clamp((w-.58)/.42)
    after = clamp((t-p.wind)*3.4)
    load = sin(w*pi)
    x = round(63+load*(2,3,-2,3,-3)[i]-after*2)
    crouch = round((throw*(6 if i==3 else 1)) + after*(0 if i==3 else 2))
    y = (28,26,28,29,26)[i]+crouch
    hip = (x,33+int(crouch*.5))
    left = (x-2-round(throw*3),39-round(load*(5,7,3,2,6)[i]))
    right = (x+2+round(throw*3),39-round(after*2))
    c.oval(63,39,7,1,0x793444)
    for foot,bend in ((right,2),(left,-2)):
        knee = (foot[0]+bend,foot[1]-3)
        c.stroke(*hip,*knee,1,EDGE)
        c.stroke(*knee,*foot,1,EDGE)
        c.line(*hip,*knee,PEARL)
        c.line(*knee,*foot,SHADE)
        c.box(foot[0]-1,foot[1],3,1,col)
    shoulder = (x-1,y+1)
    hand = ((x+1,y+3),(x+4,y+2),(x-3,y+3),(x-4,y+3),(x,y+1))[i]
    high = ((x-2,y-5),(x+4,y-3),(x-8,y+1),(x+5,y+5),(x,y-7))[i]
    ball = lerp(lerp(hand,high,gather),HANDS[i],throw)
    ball = lerp(ball,(x+3,y+5),after)
    glove = lerp(hand,(x+(p.x*7 if i==1 else 6),y-(2 if i==2 else 0)),gather)
    glove = lerp(glove,(x+3,y+4),throw)
    for dest in (glove,ball):
        c.stroke(*shoulder,*dest,1,EDGE)
        c.line(*shoulder,*dest,col)
    wide = 3 if i in (1,4) else 2
    c.box(x-wide,y,wide*2+1,max(2,hip[1]-y+1),EDGE)
    c.box(x-wide+1,y+1,wide*2-1,max(1,hip[1]-y-1),col)
    c.line(x,y+1,x,hip[1],NAVY)
    c.box(x-2,y-4,5,5,EDGE)
    c.box(x-1,y-3,3,3,SKIN)
    c.dot(x-1,y-2,EDGE)
    c.box(x-2,y-5,4,2,col)
    c.box(x-3,y-4,5,1,NAVY)
    if i == 1:
        c.line(x+1,y-5,x+3,y-7,RED)
        c.dot(x+1,y-6,GOLD)
    if i == 2:
        c.line(x+1,y-3,x+5,y-1,EDGE)
        c.box(x-4,y-4,8,1,col)
        c.box(x-1,y-6,2,2,col)
    if i == 4:
        c.line(x+1,y-2,x+6,y-5,PEARL)
        c.line(x+1,y-1,x+7,y-2,GOLD)
    c.disk(*glove,1,0x551938)
    c.dot(*glove,0xf28441)
    if t < p.wind:
        c.dot(*ball,WHITE)


HELMET = (
    '     ########     ',
    '   ##aalllllb##   ',
    '  #laabbbbbbbbl#  ',
    ' #labbbbbnnnbbbl# ',
    ' #abbbnnnnnnnbbl# ',
    '#lbbbnnnnbbnnnbb# ',
    '#bbnnnnnbllbnnnb##',
    '#bnnnnnnbbbbnrrrrr',
    '#nrrrrrrnnnrr#### ',
    ' #rnnnnnnnnbn#ss# ',
    '  #nnnnnn#bnb#s#  ',
    '   ##nn###nbn#s#  ',
    '     #######ss#   ',
)
COLORS = {'#':EDGE,'a':0x9cfbff,'l':LIT,'n':NAVY,'b':BLUE,'r':SCARLET,'s':SKIN}


def bat(c, grip, end, power):
    x,y = grip
    u,v = end
    c.stroke(x,y,u,v,2,EDGE)
    c.stroke(x,y,u,v,1,0xd16b32)
    a,b = lerp(grip,end,.49)
    c.stroke(a,b,u,v,2,0xfaa343 if not power else JADE)
    c.line(a,b-1,u,v-1,WHITE if power else 0xfff5ad)
    c.stroke(x,y,*lerp(grip,end,.28),1,NAVY)
    c.line(x,y,*lerp(grip,end,.28),LIT)
    c.disk(u,v,1,PEARL)


def batter(c,g):
    aim = g.aim if g.state != 'title' else (0,0)
    hit = g.state == 'result' and g.result.name != '지켜봄'
    phase = g.progress if g.state == 'pitch' else -1
    swing = clamp(g.age/TURN) if hit else 0
    load = 1-swing if hit else clamp((phase+.25)*1.6)
    follow = clamp((g.age-g.hold)/.32) if hit else 0
    bob = round(.75*sin((g.hit_clock if hit else g.clock)*4))
    x = 29+round(6*swing+4*follow-3*load)
    y = 37+round(2*load+aim[1]*1.4)+(0 if hit else bob)
    power = g.result.power if hit else g.charge==2
    # Pivot on the back foot, drive the front knee toward the pitcher.
    waist = (x-1,53)
    for foot,knee in [((12,73),(x-10,61)),((47,71),(x+10,58-round(4*load)))]:
        c.stroke(*waist,*knee,6,EDGE)
        c.stroke(*knee,*foot,5,EDGE)
        c.stroke(*waist,*knee,5,SHADE)
        c.stroke(*knee,*foot,4,SHADE)
        c.stroke(*waist,knee[0]+1,knee[1]-1,3,SUIT)
        c.stroke(knee[0]+1,knee[1],*foot,2,SUIT)
        c.line(*waist,knee[0]-2,knee[1],SCARLET)
    c.box(x-8,51,16,3,EDGE)
    c.box(x-7,52,14,1,DARK)
    c.box(x+2,52,3,1,GOLD)
    # Far arm, neck and jersey.
    grip = (x-8-round(2*load),y-1+round(2*load))
    end = (x-20-round(2*load)+bob,y-24+round(6*load))
    if hit:
        grip = lerp(grip,(x+12-round(3*follow)+aim[0]*2,y+6+aim[1]*3-round(9*follow)),swing)
        target = (CX+aim[0]*DX+8,CY+aim[1]*DY)
        # Barrel lags the wrists, then whips across the plate and up.
        end = lerp(end,target,swing**1.7)
        end = lerp((end[0],end[1]+round(17*sin(pi*swing))), (x-19,y-15),follow)
    c.stroke(x+6,y+2,x+10,y+6,3,EDGE)
    c.stroke(x+6,y+2,x+10,y+6,2,SHADOW)
    c.stroke(x+10,y+6,*grip,2,SKIN)
    if not hit:
        c.disk(x+10,y+6,2,NAVY)
    c.box(x-4,y-7,8,8,EDGE)
    c.box(x-2,y-6,6,6,SHADOW)
    c.poly([(x-10,y),(x-4,y-3),(x+6,y-3),(x+11,y),(x+7,52),(x-8,52)],EDGE)
    c.poly([(x-9,y+1),(x-4,y-2),(x+5,y-2),(x+10,y+1),(x+6,51),(x-7,51)],SHADE)
    c.poly([(x-8,y+1),(x-3,y-2),(x+5,y-1),(x+9,y+1),(x+6,46),(x+4,50),
            (x-6,49),(x-5,45)],SUIT)
    c.line(x-7,y,x-2,y-2,WHITE)
    c.line(x-3,y-2,x+6,y-2,SCARLET)
    # Stitched numerals.
    for a in (x-5,x+1):
        c.box(a,y+3,5,7,DARK)
        c.box(a+1,y+3,3,6,SCARLET)
        c.box(a+1,y+4,3,5,SUIT)
    c.box(x+2,y+6,3,1,DARK)
    hx = x-8+(3 if hit else 0)
    hy = y-15
    for j,row in enumerate(HELMET):
        for k,ch in enumerate(row):
            if ch != ' ':
                c.dot(hx+k,hy+j,COLORS[ch])
    # Near arm and elbow guard.
    shoulder = (x-8,y+2)
    elbow = lerp((x-14,y+7),(x+3,y+10-round(6*follow)),swing)
    c.stroke(*shoulder,*elbow,4,EDGE)
    c.stroke(*shoulder,*elbow,3,SUIT)
    c.stroke(*elbow,*grip,3,EDGE)
    c.stroke(*elbow,*grip,2,SHADOW)
    c.line(elbow[0],elbow[1]-1,*grip,SKIN)
    c.disk(*elbow,3,NAVY)
    c.box(elbow[0]-2,elbow[1]-1,5,2,SCARLET)
    if swing>.5:
        for k,col in enumerate((RED,GOLD,PEARL)):
            c.arc(grip[0],grip[1],31-k*2,10-k,-1.55-follow*1.65,.48-follow*2,col)
    if power:
        c.glow(*end,10,JADE,.65)
    bat(c,grip,end,power)
    for i in (0,4):
        gx,gy = lerp(grip,end,i*.031)
        c.disk(gx,gy,2,DARK)
        c.box(gx-1,gy-1,3,2,SCARLET)
        c.box(gx-1,gy-1,2,1,PEARL)
