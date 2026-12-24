"""macOS only. Paint the actual terminal cells with CoreText, encode via FFmpeg."""
import ctypes as ct
from functools import lru_cache
import os
from pathlib import Path
import subprocess
import tempfile

from hunt import Game
from scene import draw, width

SIZE = 8


class Point(ct.Structure):
    _fields_ = [('x', ct.c_double), ('y', ct.c_double)]


def api(framework, name, ret, *args):
    lib = ct.CDLL('/System/Library/Frameworks/'+framework+'.framework/'+framework)
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, ret
    return fn


P, N, D = ct.c_void_p, ct.c_size_t, ct.c_double
string = api('CoreFoundation', 'CFStringCreateWithCString', P, P, ct.c_char_p, N)
font = api('CoreText', 'CTFontCreateWithName', P, P, D, P)
lookup = api('CoreText', 'CTFontGetGlyphsForCharacters', ct.c_bool, P, P, P, N)
paint = api('CoreText', 'CTFontDrawGlyphs', None, P, P, P, N, P)
gray = api('CoreGraphics', 'CGColorSpaceCreateDeviceGray', P)()
bitmap = api('CoreGraphics', 'CGBitmapContextCreate', P, P, N, N, N, N, P, N)
white = api('CoreGraphics', 'CGContextSetGrayFillColor', None, P, D, D)
release = api('CoreGraphics', 'CGContextRelease', None, P)
faces = [font(string(None, name, 0x08000100), size, None) for name, size in
         [(b'Menlo-Bold', 13), (b'AppleSDGothicNeo-Bold', 14)]]


@lru_cache(None)
def glyph(ch):
    n = width(ch)
    buf = ct.create_string_buffer(2*SIZE*SIZE*n)
    ctx = bitmap(buf, SIZE*n, SIZE*2, 8, SIZE*n, gray, 0)
    white(ctx, 1, 1)
    index = ct.c_uint16()
    lookup(faces[n-1], ct.byref(ct.c_uint16(ord(ch))), ct.byref(index), 1)
    paint(faces[n-1], ct.byref(index), ct.byref(Point(n-1, 3)), 1, ctx)
    release(ctx)
    return buf.raw


@lru_cache(4096)
def patch(ch, fg, bg):
    a, b = fg.to_bytes(3, 'big'), bg.to_bytes(3, 'big')
    if ch in ('▀', ' '):
        return [(a if ch == '▀' else b)*SIZE]*SIZE+[b*SIZE]*SIZE
    span = SIZE*width(ch)
    alpha = glyph(ch)
    return [bytes((u*level+v*(255-level))//255 for level in alpha[i:i+span]
                  for u, v in zip(a, b)) for i in range(0, len(alpha), span)]


def raster(rows):
    data = bytearray()
    for row in rows:
        tiles = [patch(*cell) for cell in row if cell]
        for line in zip(*tiles):
            data.extend(b''.join(line))
    return data


def still(path, rows):
    data = raster(rows)
    w, h = len(rows[0])*SIZE, len(rows)*SIZE*2
    assert len(data) == w*h*3
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                    '-s', f'{w}x{h}', '-i', '-', '-frames:v', '1', str(path)], input=data, check=True)


def frames():
    game = Game(10)
    for _ in range(14):
        yield game
        for _ in range(3):
            game.tick()
    game.key('v')
    end = flash = 0
    for _ in range(600):
        flash += game.mode == 'flash'
        yield game
        if game.mode == 'won':
            end += 1
            if end == 15:
                assert flash == 3
                return
        for _ in range(3):
            game.tick()
    raise RuntimeError('데모 미완료')


def export():
    os.chdir(Path(__file__).resolve().parent)
    raw = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', '960x576', '-r', '10', '-i', '-']
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        target = tmp+'/palette.png'
        for stride, args in [(5, ['-vf', 'palettegen', '-frames:v', '1', target]),
                             (1, ['-i', target, '-filter_complex', 'paletteuse=dither=none',
                                  '-loop', '0', 'preview.gif'])]:
            with subprocess.Popen(raw+args, stdin=subprocess.PIPE) as proc:
                for i, g in enumerate(frames()):
                    if not i % stride or g.mode == 'flash':
                        proc.stdin.write(raster(draw(g, 120, 36).cells()))
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError('FFmpeg failed')


if __name__ == '__main__':
    export()
