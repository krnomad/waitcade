"""Optional macOS GIF exporter. Rasterize the actual cell buffer using CoreText."""
import ctypes as C
from functools import lru_cache
import os
from pathlib import Path
import subprocess
import tempfile

from engine import Game
from pilot import Pilot
from screen import render, size, span

COLS, ROWS = 96, 30
W, H = 10, 20
FPS = 15


class Point(C.Structure):
    _fields_ = [('x', C.c_double), ('y', C.c_double)]


def framework(name):
    return C.CDLL(f'/System/Library/Frameworks/{name}.framework/{name}')


def api(lib, name, result, *args):
    f = getattr(lib,name)
    f.restype, f.argtypes = result,args
    return f


@lru_cache(None)
def kit():
    cf,cg,ct = map(framework,('CoreFoundation','CoreGraphics','CoreText'))
    p,n,d = C.c_void_p,C.c_size_t,C.c_double
    string = api(cf,'CFStringCreateWithCString',p,p,C.c_char_p,C.c_uint32)
    face = api(ct,'CTFontCreateWithName',p,p,d,p)
    fonts = [face(string(None,name,0x08000100),pt,None)
             for name,pt in [(b'Menlo-Bold',16),(b'AppleSDGothicNeo-Bold',17),
                             (b'AppleSymbols',16)]]
    return (fonts, api(cg,'CGColorSpaceCreateDeviceGray',p)(),
            api(cg,'CGBitmapContextCreate',p,p,n,n,n,n,p,C.c_uint32),
            api(cg,'CGContextSetGrayFillColor',None,p,d,d),
            api(ct,'CTFontGetGlyphsForCharacters',C.c_bool,p,p,p,n),
            api(ct,'CTFontDrawGlyphs',None,p,p,p,n,p),
            api(cg,'CGContextRelease',None,p))


@lru_cache(None)
def mask(ch):
    fonts,gray,bitmap,fill,lookup,draw,release = kit()
    w = W*span(ch)
    dest = C.create_string_buffer(w*H)
    ctx = bitmap(dest,w,H,8,w,gray,0)
    fill(ctx,1,1)
    char, glyph = C.c_uint16(ord(ch)), C.c_uint16()
    for font in fonts[span(ch)-1:]:
        if lookup(font,C.byref(char),C.byref(glyph),1):
            break
    else:
        print('missing glyph',ch)
    draw(font,C.byref(glyph),C.byref(Point(span(ch)-1,4)),1,ctx)
    release(ctx)
    return dest.raw


@lru_cache(8192)
def tile(ch,fg,bg):
    if ch==' ':
        return [bg.to_bytes(3,'big')*W]*H
    pixels = bytearray()
    front, back = fg.to_bytes(3,'big'), bg.to_bytes(3,'big')
    for a in mask(ch):
        for i in range(3):
            pixels.append((front[i]*a+back[i]*(255-a))//255)
    stride = W*span(ch)*3
    return [pixels[j:j+stride] for j in range(0,len(pixels),stride)]


def raster(c):
    pixels = bytearray()
    for row in c.rows:
        tiles = [tile(*cell) for cell in row if cell]
        for scanline in zip(*tiles):
            pixels.extend(b''.join(scanline))
    return pixels


def frames():
    g = Game(*size(COLS,ROWS),seed=11)
    pilot = Pilot()
    for frame in range(30*150):
        if frame%2==0 and (g.wave == 1 or
                g.wave == 4 and g.mode == 'play' and g.age < 105 or
                g.wave == 6 and (g.mode != 'play' or g.age >= 60) or
                g.wave == 7 and g.age < 57):
            yield render(g,COLS,ROWS,True)
        if g.wave==7 and g.age>=57:
            return
        key = pilot.key(g)
        if key:
            g.press(key)
        g.step()
    raise RuntimeError('demo did not reach WAVE 07')


def export():
    home = Path(__file__).resolve().parent
    raw = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-s',f'{COLS*W}x{ROWS*H}','-r',str(FPS),'-i','pipe:0']
    with tempfile.TemporaryDirectory(dir=home) as work:
        palette = str(Path(work)/'palette.png')
        for step, args in [(5,['-vf','palettegen','-frames:v','1',palette]),
                           (1,['-i',palette,'-filter_complex','paletteuse=dither=none',
                               '-loop','0',str(home/'preview.gif')])]:
            with subprocess.Popen(raw+args,stdin=subprocess.PIPE,
                                  env=dict(os.environ,TMPDIR=work)) as ff:
                for index,c in enumerate(frames()):
                    if index%step==0:
                        ff.stdin.write(raster(c))
                ff.stdin.close()
                if ff.wait():
                    raise SystemExit('ffmpeg failed')
    print(index+1,'frames')


if __name__ == '__main__':
    export()
