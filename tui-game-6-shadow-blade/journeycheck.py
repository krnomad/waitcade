"""Replay a fresh journey via the keyboard decoder and Game at 30 Hz."""
import os
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from road import TOTAL, load
from shadow_blade import Input
from stage import Game


def fight(game,expert=False,observe=None):
    g = game.g
    keyboard = Input()
    sent = None
    count = 0
    for frame in range(30*240):
        state = (g.serial,g.phase,g.state,g.beat)
        if observe:
            observe(game)
        assert g.state not in ('miss','hurt'), (g.index,state,g.reason)
        key = {'flash':'space','break':'j','seal':'f','rush':'x','turn':g.arrow,
               'chase':'f' if g.can_special else 'x','open':'f' if g.can_special else 'j',
               'wind':g.arrow}.get(g.state)
        delay = (.20 if expert else .38) + ((frame//30+g.index)%4)*.02
        if key and sent!=state and g.age>=delay:
            sent = state
            for k in keyboard.decode((' ' if key=='space' else key).encode(),frame/30):
                game.key(k)
                count += 1
        game.update(1/30)
        if g.result:
            assert g.result=='won' and g.life==g.maxlife,(g.index,g.reason,g.life)
            assert game.mode=='camp' and game.next==g.index+1
            return g,count
    raise AssertionError(g.index)


def replay(expert=False,observe=None,report=False):
    game = Game()
    game.key('n')
    active = elapsed = presses = 0
    for i in range(TOTAL):
        if i%5==0:
            chapter = duration = 0
        if expert and i==35:
            game.key('a')
        if observe:
            observe(game)
        game.key('space')
        g,n = fight(game,expert,observe)
        assert load()==(i+1,game.art)
        active += g.active
        elapsed += g.elapsed
        presses += n
        chapter += g.active
        duration += g.elapsed
        if report and i%5==4:
            print(g.place,round(chapter,1),round(duration,1))
    if observe:
        observe(game)
    return active,elapsed,presses


if __name__=='__main__':
    for expert in (False,True):
        with TemporaryDirectory(dir='.') as tmp, patch.dict(os.environ,SHADOW_BLADE_HOME=tmp):
            start = perf_counter()
            active,elapsed,presses = replay(expert,report=True)
            print('숙련' if expert else '일반',round(active,1),round(elapsed,1),presses,
                  '실측',round(perf_counter()-start,3))
