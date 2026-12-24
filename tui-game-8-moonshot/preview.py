"""MOONSHOT preview. CoreText glyph rasterizer adapted from ECLIPSE."""
from ctypes import (CDLL, Structure, POINTER, byref, c_double, c_size_t, c_uint16,
                    c_ulong, c_void_p, c_char_p, create_string_buffer)
from functools import lru_cache
import os
import subprocess

from paint import width
from derby import Game

W, H, SCALE = 120, 36, 8
FPS = 16
SIZE = f"{W*SCALE}x{2*H*SCALE}"


class Point(Structure):
    _fields_ = [("x", c_double), ("y", c_double)]


def framework(name):
    return CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")


def bind(lib, name, result, *params):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, params
    return fn


@lru_cache(None)
def fonts():
    cf, cg, ct = map(framework, ("CoreFoundation", "CoreGraphics", "CoreText"))
    ptr, num, real = c_void_p, c_size_t, c_double
    string = bind(cf, 'CFStringCreateWithCString', ptr, ptr, c_char_p, c_ulong)
    font = bind(ct, 'CTFontCreateWithName', ptr, ptr, real, ptr)
    return (
        [font(string(None, name, 0x08000100), size, None)
         for name, size in ((b'Menlo-Bold', 13), (b'AppleSDGothicNeo-Bold', 14))],
        bind(cg, 'CGColorSpaceCreateDeviceGray', ptr)(),
        bind(cg, 'CGBitmapContextCreate', ptr, ptr, num, num, num, num, ptr, num),
        bind(cg, 'CGContextSetGrayFillColor', None, ptr, real, real),
        bind(ct, 'CTFontGetGlyphsForCharacters', None, ptr, ptr, ptr, num),
        bind(ct, 'CTFontDrawGlyphs', None, ptr, ptr, POINTER(Point), num, ptr),
        bind(cg, 'CGContextRelease', None, ptr),
    )


@lru_cache(None)
def glyph(text):
    face, gray, bitmap, fill, lookup, draw, release = fonts()
    n = SCALE*width(text)
    buf = create_string_buffer(n*2*SCALE)
    ctx = bitmap(buf, n, 2*SCALE, 8, n, gray, 0)
    fill(ctx, 1, 1)
    char, index = c_uint16(ord(text)), c_uint16()
    f = face[width(text)-1]
    lookup(f, byref(char), byref(index), 1)
    draw(f, byref(index), byref(Point(width(text)-1, 3)), 1, ctx)
    release(ctx)
    return buf.raw


@lru_cache(maxsize=4096)
def tile(ch, fg, bg):
    data = bytearray()
    for alpha in glyph(ch):
        for shift in (16,8,0):
            a, b = (fg >> shift) & 255, (bg >> shift) & 255
            data.append((a*alpha+b*(255-alpha))//255)
    return data


def raster(c):
    stride = c.w*SCALE*3
    data = bytearray()
    for row in c.p:
        data.extend(b''.join(rgb.to_bytes(3, 'big')*SCALE for rgb in row)*SCALE)
    for (x,y), cell in c.labels.items():
        if cell is None:
            continue
        patch = tile(*cell)
        span = width(cell[0])*SCALE*3
        start = y*SCALE*2*stride+x*SCALE*3
        for i in range(2*SCALE):
            at = start+i*stride
            data[at:at+span] = patch[i*span:(i+1)*span]
    return data


def frames():
    """Use only complete game frames, cutting between pitches of a seeded demo."""
    game = Game(seed=413)
    for _ in range(20):
        yield game.draw(W,H)
        game.update(1/FPS)
    game = Game(True,seed=413)
    for _ in range(65*FPS):
        number = len(game.history)+(game.state=='pitch')
        if game.state=='end':
            assert any(r.board for r in game.history)
            if game.age>2.3:
                return
            yield game.draw(W,H)
        elif (number in (1,3,5,6,7,9) and
              (game.state=='pitch' or number==3 or game.age<(.90 if number==1 else .63))):
            yield game.draw(W,H)
        game.update(1/FPS)
    raise RuntimeError('자동 데모 시간 초과')


def export():
    env = dict(os.environ, TMPDIR=os.getcwd())
    raw = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-s',SIZE,'-r',str(FPS),'-i','-']
    # A common palette lets unchanged pixels stay transparent across frames.
    # Sample one frame in eight to avoid buffering the entire movie in memory.
    import tempfile
    with tempfile.TemporaryDirectory(dir=os.getcwd()) as folder:
        palette = os.path.join(folder,'palette.png')
        passes = [
            (8,raw+['-vf','palettegen','-frames:v','1',palette]),
            (1,raw+['-i',palette,'-filter_complex','paletteuse=dither=none','-loop','0','preview.gif'])
        ]
        for skip,cmd in passes:
            with subprocess.Popen(cmd,stdin=subprocess.PIPE,env=env) as proc:
                for i,frame in enumerate(frames()):
                    if i%skip==0:
                        proc.stdin.write(raster(frame))
                proc.stdin.close()
                if proc.wait():
                    raise SystemExit('FFmpeg failed')


if __name__ == '__main__':
    export()
