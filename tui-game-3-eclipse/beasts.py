"""Pixel art for the solar bird, star tiger and island tortoise."""
from math import sin, cos, pi, tau, hypot

from battle import ease
from guardians import PHOENIX, TIGER, TORTOISE
from pixels import INK, PEARL, ICE, GOLD, mix
from sky import clouds


def sprite(c, center, anchor, rows, palette, scale):
    left = center[0]-round(anchor[0]*scale)
    top = center[1]-round(anchor[1]*scale)
    for j in range(round(len(rows)*scale)):
        row = rows[min(len(rows)-1, int((j+.5)/scale))]
        for i in range(round(len(row)*scale)):
            color = palette.get(row[min(len(row)-1, int((i+.5)/scale))])
            if color:
                c.dot(left+i, top+j, color)


def plume(c, start, tip, bend, radius, palette):
    """A tapered feather with a curved shaft and distinct leading edge."""
    x, y = start
    dx, dy = tip[0]-x, tip[1]-y
    length = max(1, hypot(dx,dy))
    nx, ny = -dy/length, dx/length
    steps = round(length*1.5)
    for i in range(steps+1):
        u = i/steps
        arc = bend*4*u*(1-u)
        a, b = x+dx*u+nx*arc, y+dy*u+ny*arc
        r = radius*(1-u)**.62*(1+.34*sin(u*pi))
        for j in range(-round(r), round(r)+1):
            k = 0 if abs(j) >= r*.81 else 1 if j > 0 else 2
            c.dot(round(a+j*nx), round(b+j*ny), palette[k])
        c.dot(round(a), round(b), palette[3])


BEAK = (
    "    rr            w",
    "    oorrr       ww",
    "     ooggrrr  wwg  g",
    "rrroooggwwwwgggoogg",
    "  rroowwwwwwwwwgooo",
    "rrroogwwggoooowwwgggg",
    "   oogwgoorrrrooowwwwg",
    " roogwgoobkkkkkrooogwwwgg",
    "roogwggooorkwwgkkrrrogggggg",
    "  ogggoogrrkkggkrrooggokkogg",
    " ooggooorrrooorrrooggggoooogg",
    " oggooorrbbrrrooogggggggooggg",
    "oggooorrbbrooooggkkkkkkoogg",
    "ogoorrrbbrrooogkk       koo",
    "ooorrbbbbrroogggggggg     o",
    "oorrbbbbrrooggooooo",
    "orrrbbrroogggoo",
    "rrrbrrooogg",
    "rrroooog",
)


def phoenix(c, g):
    t = g.t
    x, y = g.head
    u = c.unit
    root = c.at(x-13, y+9)
    flap = sin(t*2.8)
    red = (0x74132F, 0xCB1E3B, 0xFF4A22, 0xFFAD32)
    gold = (0xA91F26, 0xF94B19, 0xFF9D20, 0xFFF18C)
    # The far wing opens across the sky behind the crown.
    for i in range(12):
        angle = i*.112+flap*.13
        end = c.at(x+8+48*cos(angle), y-1-31*sin(angle)+5*flap)
        plume(c, root, end, (-6+i*.65)*u, 6.1*u, red if i%3 else gold)
    for i in range(7):
        end = c.at(x+30*cos(i*.2), y-22*sin(i*.2)+4*flap)
        plume(c, root, end, -4*u, 4*u, gold)
    # Ribbons stream over and under the cloud deck.
    for i in range(6):
        path = []
        for j in range(90):
            f = j/89
            a = x-13+j*(.62+i*.109)
            b = y+8+f*(22-i*3)+8*sin(f*6+i*.89-1.9*t)*f
            path.append(c.at(a,b))
        for j,(a,b) in enumerate(path):
            r = round((3.3-2.8*j/90)*u)
            c.disc(a,b,r,red[i%3])
        for a,b in path:
            c.dot(a,b,GOLD)
        a,b = path[-1]
        for r,color in ((3,0xE93434),(2,GOLD),(1,PEARL)):
            c.disc(a,b,round(r*u),color)
    clouds(c,t,1,g.phase == 3)
    # Fanned primaries and a second row of coverts on the near wing.
    for i in range(10):
        a = x-22-29*cos(i*.16)
        b = y+15-45*sin(i*.16)+9*flap
        plume(c, root, c.at(a,b), 6*u, 6*u, gold if i%2 else red)
    for i in range(8):
        plume(c, root, c.at(x-16-24*cos(i*.2),y+13-26*sin(i*.2)+6*flap),
              3*u,4*u,gold)
    for i in range(9):
        plume(c, c.at(x-5,y+4), c.at(x-19+i*2,y+21+4*sin(i)), -3*u,5*u,red)
    for i in range(4):
        plume(c, c.at(x-3,y-3), c.at(x-26+i*5, y-10-3*i+3*sin(t*3+i)),
              5*u, 3*u, gold)
    sprite(c, c.at(x,y), (14,9), BEAK,
           dict(k=INK,b=0x811635,r=0xE52C38,o=0xFF6C25,g=GOLD,w=PEARL), max(.8,u))


# One half of a symmetrical mask. The last column is the bridge of the nose.
MASK = (
    "    kkkkk",
    "   khhhhwkkk",
    "  khwwwwwwwhk    kk",
    "  khwkppkkkwwkkkkwhw",
    "  khwkpppkwkwhhhhhwk",
    "  khwkkkwhwwwwkkkwwk",
    "   khwwhhwwkkkkwwwwk",
    "   kwhhwwwwwwwkkkwwk",
    "  kwhkkkwwwwwwwwkkwk",
    "  kwhwwwkkkkwwwwwwww",
    " kwwwhwwwwwwkkkwwwwh",
    "kwwwkkkwwwwwwwhhwwhh",
    "  khwwwkkkkwhwwwwhhh",
    " khwwkkkgggkkwwwwwhh",
    "khhwwwwkkgwggkkwwwhh",
    "hhhwwkkwwkkkkwwwwwww",
    "  hwwwwkkkwwwwhhkkkk",
    " khwwwkkwwwhwwwhkppp",
    "khhwkkwwwhhwwwwwhkkk",
    " hhhwwwkhhhwkwkwkwhk",
    "  hhwhhhhkwwwwwwwwkk",
    " hhwhhkhhkkwwkkkkkkk",
    " hhwhhhkkkwwwkkkpppp",
    "  hhwhkhkkwwkkkprrrr",
    "    hhhhhhwwkkprrrrr",
    "    hhkhhhwkrrrrrppp",
    "      hhkhkkwwkkkkkk",
    "       hhkhhwwwwwwww",
    "          hhkhhhhhhh",
    "             hhkhhww",
    "                hhhh",
)


def tiger(c, g):
    x,y = g.head
    t,u = g.t,c.unit
    center = c.at(x,y)
    # A constellation wheel and a striped tail arcing over the combatants.
    radius = round(24*u)
    for r in (radius, radius+3):
        c.ring(*center, r, 0x687AE7)
    for i in range(12):
        a = i*tau/12+t*.33
        c.disc(center[0]+round(radius*cos(a)),center[1]+round(radius*sin(a)),1,GOLD)
    tail = []
    for i in range(122,-1,-1):
        f = i/122
        a,b = c.at(x-8+93*f, y+14-30*sin(4*f)+9*sin(10*f-t*2)*f)
        r = round((6-4*f)*u)
        c.disc(a,b,r+1,INK)
        tail.append((i,a,b,r))
    for i,a,b,r in tail:
        c.disc(a,b,r,0x7888DB if i%12>5 else 0x252558)
        if i%12>5:
            c.dot(a,b-r,PEARL)
    clouds(c,t,1,g.phase == 3)
    # Swept mane, pouncing paws and articulated silver claws.
    mane = (0x252052,0x515DA1,0x7B93D2,0xD4F2FF)
    for side in (-1,1):
        for j in range(12):
            end = c.at(x+side*(19+9*sin(j*.27)+2*cos(t*5+j)),y-9+j*2.8)
            plume(c,center,end,side*3*u,5*u,mane)
        lift = 10 if g.action=='claws' else 0
        a,b = c.at(x+side*(20+sin(t*3)*3),y+18+side*sin(t*2)*4-lift)
        r = round(6*u)
        c.disc(a,b,r+1,INK)
        c.disc(a,b,r,0x9DBBDC)
        for j in range(-1,2):
            v = a+round(4*u*j)
            c.disc(v,b+2,round(2*u),PEARL)
            plume(c,(v,b+3),(v+2,b+round(10*u)-abs(j)),1,2*u,mane)
    pal = dict(k=0x101036,h=0x92A7DE,w=0xEBFBFF,p=0xA04F83,r=0xFA7388,g=0xFFB331)
    sprite(c, center, (19,14), [row.ljust(20)+row.ljust(20)[-2::-1] for row in MASK],
           pal, max(.68,u))
    for side in (-1,1):
        for j in (-1,0,1):
            c.line(*c.at(x+side*6,y+5+j), *c.at(x+side*24,y+6+j*4+sin(t*4)),0xCEDDFF)
        c.glow(*c.at(x+side*8,y),round(5*u),0xFF8229,.28)


REEF = (
    "       h             h",
    "      hh    t   h   hh",
    "    hhhb  ttthhhtthhh",
    "   hhtttttthhhhhhhht",
    "  tttggggtttgggggggtt",
    " ttbtttggggggooooottthhht",
    "bbttbttttkkgggootttthhhhtt",
    "bbtbbbtkkkwwkkttthttttkkttt",
    "bbtbtttbkkwwgkktttttbbbkbbbt",
    "ttbttbttbbkkkkbbttttttbbbbbt",
    "tbbbtbbtttbttttttthhhhhhhhht",
    "bbtbbtttbttthhhhhgggggggggb",
    "bbbtbbbttthhgggwwkkkkkbggb",
    "bbtbtbbttggggkkwkkkkkkkgb",
    "ttbbttbbgggbkkkkkkkkkkkb",
    "bbbtbttbbgggggggggggggb",
    "bbbbtbbtttthhhhhhhhhh",
    "ttbbbbbtttttttttttt",
    " bbtbtttttbbbbbb",
    "   bbbbbbbbb",
)


def tortoise(c, g):
    t,u = g.t,c.unit
    x,y = g.head
    # Tessellated dome. Each hexagonal plate has a jade rim and dark inset.
    a,b = c.at(x-19,y+2)
    r = round(30*u)
    c.disc(a,b,r+1,INK)
    c.disc(a,b,r,0x144463)
    for j in range(-3,2):
        for i in range(-3,4):
            dx,dy = 9*i+4.5*(j%2), j*8
            if dx*dx+dy*dy > 27**2:
                continue
            ox,oy = a+round(dx*u), b+round(dy*u)
            for length,tone in ((5,0x40D4B1),(4,0x147C79),(3,0x173F63)):
                h = round(length*u)
                for k in range(-h,h+1):
                    v = round(h-.52*abs(k))
                    c.rect(ox-v,oy+k,v*2+1,1,tone)
            c.dot(ox,oy,ICE)
    # A serpent loops around the island, rising toward the moon.
    snake = []
    for i in range(101):
        f = i/100
        sx,sy = c.at(x-23+60*f+5*sin(f*12),y+6-31*f+7*sin(f*11+t*1.6))
        n = round((4-2*f)*u)
        c.disc(sx,sy,n+1,INK)
        snake.append((i,sx,sy,n))
    for i,sx,sy,n in snake:
        c.disc(sx,sy,n,0x088A86 if i%7 else 0x33C4AF)
        c.dot(sx,sy+n,GOLD)
    sprite(c,(sx,sy),(4,3),(' ttthhhht','thhhggtttth','tttkkwktthht','bttttttttttt',' bbbggggggb'),
           dict(t=0x159D91,h=ICE,g=GOLD,w=PEARL,b=0x162F46,k=INK),max(.8,u))
    clouds(c,t,1,g.phase == 3)
    # Jade pagoda and drifting lanterns on the shell.
    a,b = c.at(x-19,y-21)
    for j in range(3):
        v = b-round(5*u*j)
        w = round((10-2*j)*u)
        c.rect(a-w//2,v,w,round(5*u),0x1E213F)
        for dx in (-2,0,2):
            c.rect(a+dx,v+1,1,2,GOLD)
        for i in range(-w,w+1):
            yy = v-round(3*(1-abs(i)/w)**2)-int(abs(i)==w)
            c.rect(a+i,yy,1,2,0x08122E)
            c.dot(a+i,yy,ICE)
    c.rect(a,v-7,1,5,GOLD)
    for i in range(12):
        lx,ly = c.at(47+i*6, 60-(t*6+i*23)%58)
        c.rect(lx,ly,2,3,0xF89844)
        c.dot(lx,ly,PEARL)
    for i in range(20):
        ox,oy = c.at(x-19+i,y+15-i*.71)
        c.disc(ox,oy,round(9*u),0x1C817B if i%4 else 0x153757)
    sprite(c, c.at(x,y), (13,8), REEF, dict(k=INK,b=0x163752,t=0x128780,
           h=0x76F6C8,g=GOLD,o=0xE58128,w=PEARL), max(.78,u))


ART = {PHOENIX: phoenix, TIGER: tiger, TORTOISE: tortoise}


def feather_rain(c, g):
    live = g.action == 'feathers'
    left = c.at(g.target[0]-g.gap,0)[0]
    right = c.at(g.target[0]+g.gap,0)[0]
    for y in range(4, c.h-4):
        for x in range(c.at(49,0)[0], c.w):
            if left <= x <= right:
                if x in (left,right) and (y+int(g.t*27))%6 < 4:
                    c.dot(x,y,ICE)
            else:
                c.p[y][x] = mix(c.p[y][x], 0xE82716, .43 if live else .22)
    for i in range(62 if live else 21):
        x = round((.43+.57*((i*37)%101)/100)*(c.w-1))
        if left-1 <= x <= right+1:
            continue
        y = round((i*17+g.t*(130 if live else 29))%(c.h+9))
        c.line(x,y,x+2,y-7,0xFE351A)
        c.line(x+1,y-1,x+2,y-5,GOLD)
        c.dot(x,y,PEARL)
    for j in range(4):
        c.rect((left+right)//2-3+j,6+j,7-2*j,1,ICE)


def star_slash(c, g):
    live = g.action == 'slash'
    ox,oy = g.target
    for i in range(c.at(42,0)[0], c.w):
        dx = (i-c.pan[0])/c.sx-ox
        for sign in (-1,1):
            y = c.at(0,oy+sign*dx*.68)[1]
            r = round(g.gap*c.sy)
            for j in range(max(4,y-r),min(c.h-4,y+r+1)):
                c.p[j][i] = mix(c.p[j][i],0x7B51FA,.58 if live else .32)
            if live:
                for n in (-1,0,1):
                    a = y+n*round(r*.69)
                    c.rect(i,a-1,1,3,0x6093FF)
                    c.dot(i,a,PEARL)
            elif (i+int(g.t*35))%6 < 4:
                c.dot(i,y-r,0xE8CEFF)
                c.dot(i,y+r,0xE8CEFF)
    if live:
        c.glow(*c.at(ox,oy),round(15*c.unit),0xACDFFF,.78)


def tide(c, g):
    # Converging wave fronts meet the rider at impact. There is no safe lane.
    u = g.timer/g.duration if g.action == 'pulse' else 0
    for side in (-1,1):
        ox = g.x + (g.x if side == -1 else 120-g.x)*u*side
        for j in range(4,c.h-4):
            x = c.at(ox,0)[0]+round(sin(j*.39+g.t*15)*2)
            for k,color in enumerate((PEARL, ICE, 0x46BDDE, 0x235FD2, 0x4828B5)):
                c.dot(x+side*k,j,color)
            c.dot(x+round(side*(8+3*sin(g.t*22+j*.43))),j,0x68DCCF)
    x,y = c.at(g.x,g.y)
    c.ring(x,y,round((10+u*28)*c.unit),ICE)
    if g.action == 'wave':
        c.tint(ICE,.39)


def awakening(c, g):
    """Each guardian tears a different pattern through the sky at two HP."""
    t = g.scene
    a = ease(t/1.15)
    x,y = c.at(90-30*a,17+14*a)
    tone = g.boss.accent
    c.tint(INK,.62*a)
    c.glow(x,y,round(42*c.unit),tone,.6)
    r = round((9+20*a)*c.unit)
    if g.boss is PHOENIX:
        for i in range(24):
            angle = i*tau/24+t
            tip = x+round(r*cos(angle)),y+round(r*sin(angle))
            plume(c,(x,y),tip,r*.32,3*c.unit,(0xCE1736,0xFF561D,GOLD,PEARL))
    elif g.boss is TIGER:
        for side in (-1,1):
            for i in range(-1,2):
                h = round(6*i*c.unit)
                c.line(x-r*2,y-side*r+h,x+r*2,y+side*r+h,tone)
                c.line(x-r*2,y-side*r+h+1,x+r*2,y+side*r+h+1,0x773CFF)
    else:
        for k in range(5):
            c.ring(x,y,max(1,r-5*k),tone)
    c.disc(x,y,round(r*.53),INK)
    c.ring(x,y,round(r*.53),PEARL)
    if t > 1:
        c.tint(tone, .72*(1-ease((t-1)/.43)))
        c.tint(INK,ease((t-1.97)/.38))
        if t < 2.15:
            c.center(c.h//4, '  '+g.boss.name+'   /   '+g.boss.title+'  ',tone,INK)
