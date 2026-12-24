"""Optional GIF export. Only this script needs Pillow and macOS fonts."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

from art import width
from club import Club
from simulate import pilot
from ui import draw

SIZE = 9


@lru_cache(None)
def font(korean):
    if korean:
        return ImageFont.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc',17,index=4)
    return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',14,index=1)


def rgb(color):
    return color>>16,(color>>8)&255,color&255


def render(c):
    pixels = Image.new('RGB',(c.w,c.h*2))
    pixels.putdata([rgb(p) for row in c.pixels for p in row])
    im = pixels.resize((SIZE*c.w,2*SIZE*c.h),Image.Resampling.NEAREST)
    pen = ImageDraw.Draw(im)
    for (x,y),cell in c.labels.items():
        if not cell:
            continue
        ch,fg,bg = cell
        n = width(ch)
        a,b = x*SIZE,y*SIZE*2
        pen.rectangle((a,b,a+n*SIZE-1,b+2*SIZE-1),rgb(bg))
        pen.text((a+n*SIZE/2,b+SIZE),ch,font=font(n==2),anchor='mm',fill=rgb(fg))
    return im


def frames():
    g = Club()
    while g.mode!='result':
        if ((g.day==1 and (g.t<98 or g.mode=='shop' and g.age<46)) or
            (g.day==2 and 53<=g.t<86) or (g.day==3 and 116<=g.t<149)
            or (g.day==4 and 370<=g.t<437)):
            yield render(draw(g,120,36,demo=True))
        pilot(g)
        g.tick()
    yield render(draw(g,120,36,g.total,True))


if __name__=='__main__':
    images = [im.quantize(256,method=Image.Quantize.FASTOCTREE) for im in frames()]
    images[0].save('preview.gif',save_all=True,append_images=images[1:],
                   duration=[70]*(len(images)-1)+[2300],loop=0,optimize=True)
