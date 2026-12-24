"""Diagnostic stills via the same pixel and glyph renderer as preview.gif."""
import subprocess
import sys
import preview
from stage import Game


def still(game,name,w=120,h=36):
    preview.W,preview.H=w,h
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                    '-s',f'{w*8}x{h*16}','-i','-','-frames:v','1',name+'.png'],
                   input=preview.raster(game.draw(w,h)),check=True)


if __name__=='__main__':
    for arg in sys.argv[1:]:
        now,*size = arg.split(',')
        game = Game(now!='title')
        if game.demo:
            game.update(float(now))
        still(game,'shot'+now,*map(int,size))
