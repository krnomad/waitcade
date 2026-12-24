"""Optional macOS preview exporter. Game frames + system fonts, piped to FFmpeg."""
from ctypes import (CDLL, Structure, POINTER, byref, c_double, c_size_t, c_uint16,
                    c_ulong, c_void_p, c_char_p, create_string_buffer)
from functools import lru_cache
import os
import subprocess
import sys

from pixels import width
from screens import Game

W, H, SCALE = 120, 36, 8
FPS = 20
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


def frames(rush):
    if not rush:
        game = Game(True)
        for _ in range(FPS*22):
            yield game.draw(W,H)
            game.update(1/FPS)
            if game.battle.end > 2.65:
                break
        return
    # The first few seconds of each duel in a seeded run. Play through the
    # remainder off camera, so both the order and carried lives are genuine.
    game = Game(seed=2)
    game.rush()
    for _ in game.order:
        for i in range(60*FPS):
            if i < FPS*3:
                yield game.draw(W,H)
            game.battle.pilot()
            game.update(1.55/FPS)
            if game.mode == 'results':
                break
        if game.battle.result != 'won':
            raise RuntimeError('자동 연전을 완료하지 못했습니다.')
        game.key('space')


def export(rush=False):
    env = dict(os.environ, TMPDIR=os.getcwd())
    filters = ("split[a][b];[a]palettegen=stats_mode=single:reserve_transparent=0[p];"
               "[b][p]paletteuse=new=1:dither=none")
    cmd = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-s',SIZE,'-r',str(FPS),'-i','-','-filter_complex',filters,
           '-loop','0','rush.gif' if rush else 'preview.gif']
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, env=env) as proc:
        for frame in frames(rush):
            proc.stdin.write(raster(frame))
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("FFmpeg failed")


if __name__ == '__main__':
    if len(sys.argv) == 1 or sys.argv[1] == '--rush':
        export('--rush' in sys.argv)
    else:
        game = Game(sys.argv[1] != 'title')
        for _ in range(round(float(sys.argv[2])*FPS)):
            game.update(1/FPS)
        sys.stdout.buffer.write(f'P6\n{W*SCALE} {2*H*SCALE}\n255\n'.encode())
        sys.stdout.buffer.write(raster(game.draw(W,H)))
