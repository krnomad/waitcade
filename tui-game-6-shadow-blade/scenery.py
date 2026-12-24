"""Landmarks along the road, behind the two rows of swords."""
from math import sin
from random import Random

from grove import sky, lantern, branch, landscape, rain, PETALS
from ink import BLACK, INK, GOLD, PEARL, mix

TINT = (0,0x225298,0x812346,0xbadeff,0x96532d,0x57206a,0xad3020,0xffb653)


def roadscape(c,g,cam,fall):
    ch,t,w,y = g.chapter,g.weather,c.w,c.floor
    if not ch:
        return landscape(c,t,cam,fall,False)
    c.p = [row[:] for row in sky(w,c.h,False)]
    c.wash(lambda col:mix(col,TINT[ch],.53))
    r = Random(62)
    dx = round(cam*.09)
    if ch in (1,5):
        # Curved bridge or a street of tiled roofs.
        for x in range(w):
            k = round(9*sin((x+dx)*3.14/w)) if ch==1 else abs((x+dx)%22-11)//2
            top = y-10-k
            c.box(x,top,1,3,0x1e2747)
            c.dot(x,top,PEARL if ch==1 else 0xb66776)
            if ch==5:
                c.box(x,top+3,1,k+9,0x29203a)
                if x%6<3:
                    c.box(x,y-6,1,4,0xeb8144)
            elif x%13==0:
                c.box(x,top-2,2,k+12,INK)
        if ch==5:
            for x in range(5,w,14):
                a = 9+round(2*sin(x*.07+t))
                c.line(x,0,x,a,BLACK)
                c.box(x-2,a,5,6,0xf13e43)
                c.line(x,a,x,a+5,0xffbb5a)
                c.box(x-1,a+6,3,1,INK)
                c.glow(x,a+3,8,0xff4021,.45)
    elif ch in (2,4,7):
        for u in (15,105):
            x = c.X(u)-dx
            c.box(x-3,6,6,y-6,0x551832 if ch==2 else INK)
            c.box(x-4,y-6,8,6,BLACK)
            if ch==2:
                d = 1 if u<60 else -1
                for j in range(18):
                    a = 10+round(2*sin(j*.4-t*6))
                    c.box(x+d*j,a,1,10-j//2,0xaf1537)
                    c.dot(x+d*j,a+1,GOLD)
        for j in range(7):
            a = 4+min(j,6-j)
            c.box(c.X(3)+j, a+j//2, w-2*(c.X(3)+j),2,INK)
        c.box(c.X(10),13,c.X(100),2,0x342032)
        if ch==4:
            x = w//2+round(sin(t)*2)
            c.box(x-6,10,13,9,0x764933)
            c.box(x-8,18,17,3,0x432731)
            c.box(x-5,11,1,7,0xe9a753)
            c.box(x-8,19,17,1,GOLD)
            c.box(x,21,1,4,INK)
        if ch==7:
            for i in range(4):
                x = c.X(8+i*4)
                branch(c,x,9+i,1,14,INK,i)
                branch(c,w-x,9+i,-1,14,INK,i)
    elif ch==3:
        for i in range(18):
            x = r.randrange(w)-dx
            height = r.randrange(9,y-6)
            for j in range(height):
                a = j%7//2+j//6
                c.box(x-a,y-height+j,2*a+1,1,0x273d55)
                if j%7==1:
                    c.box(x-a,y-height+j,2*a+1,1,PEARL)
    else:
        for x in range(0,w,6):
            a = r.randrange(6,21)
            c.box(x,y-a,5,a,0x391729)
            for j in range(5):
                h = round(5+3*sin(t*8+x+j)+2*sin(t*11+j))
                c.box(x+j,y-a-h,1,h,0xe74721)
                c.box(x+j,y-a-h//2,1,h//2,0xffb632)
    c.box(0,y-3,w,4,0x152238)
    c.box(0,y-3,w,1,PEARL if ch==3 else 0x876572)
    for x in (6,w-7):
        lantern(c,x,y-2,t)


def weather(c,g):
    if g.chapter in (0,1,2):
        rain(c,g.weather)
        return
    for i,(u,v,s) in enumerate(PETALS):
        t = g.weather
        x = int((u*c.w+s*t)%c.w)
        y = int((v*c.floor+s*t*(-1 if g.chapter==6 else 1))%c.floor)
        c.box(x,y,1+i%2,1,PEARL if g.chapter==3 else 0xff641f if g.chapter==6 else GOLD)
