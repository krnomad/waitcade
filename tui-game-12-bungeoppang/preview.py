"""macOS-only preview. Render the same terminal cells with CoreText and FFmpeg."""
import ctypes as ct
from functools import lru_cache
import subprocess
import sys
from pixels import width
from screens import draw
from stall import Game

PX = 8
FPS = 12


def system(name):
    return ct.CDLL("/System/Library/Frameworks/%s.framework/%s"%(name,name))


def api(lib, name, ret, *params):
    call = getattr(lib,name)
    call.argtypes = params
    call.restype = ret
    return call


cf, cg, font = [system(x) for x in ("CoreFoundation","CoreGraphics","CoreText")]
P, N, D = ct.c_void_p, ct.c_size_t, ct.c_double
name_of = api(cf,"CFStringCreateWithCString",P,P,ct.c_char_p,N)
face = api(font,"CTFontCreateWithName",P,P,D,P)
fonts = [face(name_of(None,n,0x08000100),s,None) for n,s in
         [(b"Menlo-Bold",13),(b"AppleSDGothicNeo-Bold",15)]]
gray = api(cg,"CGColorSpaceCreateDeviceGray",P)()
new_context = api(cg,"CGBitmapContextCreate",P,P,N,N,N,N,P,N)
set_white = api(cg,"CGContextSetGrayFillColor",None,P,D,D)
lookup = api(font,"CTFontGetGlyphsForCharacters",ct.c_bool,P,P,P,N)
show = api(font,"CTFontDrawGlyphs",None,P,P,P,N,P)
release = api(cg,"CGContextRelease",None,P)


@lru_cache(None)
def mask(ch):
    w = width(ch)
    target = ct.create_string_buffer(PX*PX*2*w)
    ctx = new_context(target,PX*w,2*PX,8,PX*w,gray,0)
    set_white(ctx,1.,1.)
    index = ct.c_uint16()
    assert lookup(fonts[w-1],ct.byref(ct.c_uint16(ord(ch))),ct.byref(index),1)
    show(fonts[w-1],ct.byref(index),(D*2)(0.,3.),1,ctx)
    release(ctx)
    return target.raw


@lru_cache(4096)
def tile(ch,ink,paper):
    rgb = list(zip(ink.to_bytes(3,"big"),paper.to_bytes(3,"big")))
    return bytes((f*a+b*(255-a))//255 for a in mask(ch) for f,b in rgb)


def raster(c):
    data = bytearray()
    for line in c.pix:
        data.extend(b"".join(color.to_bytes(3,"big")*PX for color in line)*PX)
    for (x,y),cell in c.type.items():
        if cell is None:
            continue
        glyph = tile(*cell)
        stride = 3*width(cell[0])*PX
        for j in range(2*PX):
            off = 3*PX*(c.w*(y*2*PX+j)+x)
            data[off:off+stride] = glyph[j*stride:(j+1)*stride]
    return data


def snap(c,filename):
    subprocess.run(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                    "-s",f"{c.w*PX}x{c.h*2*PX}","-i","-",filename],input=raster(c),check=True)


def frames():
    g = Game(1,True)
    for tick in range(205*FPS):
        if ((g.mode=="open" and ((g.day==1 and g.t<5) or (g.day==2 and 11<g.t<14)
             or (g.day==3 and 7<g.t<13) or (g.day==4 and 35<g.t<40)))
             or (g.mode=="shop" and g.day==1 and g.rest<2) or g.mode=="result"):
            yield draw(g,120,36)
        for _ in range(2):
            g.step(1/(2*FPS))


if __name__ == "__main__":
    if "--inspect" in sys.argv:
        g = Game(1,True)
        for i in range(205*24):
            if i in [55, 245, 48*24+40, 111*24+4, 189*24, 203*24]:
                print(i,g.day,g.t,g.mode)
                snap(draw(g,120,36),f"scene{i}.png")
                snap(draw(g,80,24),f"small{i}.png")
            g.step(1/24)
        snap(draw(Game(),80,24),"start.png")
    else:
        cmd = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
               "-s","960x576","-r",str(FPS),"-i","-","-filter_complex",
               "split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none",
               "-loop","0","preview.gif"]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for canvas in frames():
                proc.stdin.write(raster(canvas))
            proc.stdin.close()
            if proc.wait():
                raise SystemExit("FFmpeg error")
