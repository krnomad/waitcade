"""30 Hz signal follower. Same decoder and game clock as the TTY, no sleeps."""
from time import perf_counter
from random import Random
from skyhook import Game, Input
from expedition import ISLES, TOTAL


def sail(style='normal', seed=9, game=None, observe=None, verbose=False):
    game = game or Game()
    keys = Input()
    rng = Random(seed)
    due = 0
    splits = [0]*len(ISLES)
    legs = [0]*(TOTAL+1)
    begin = perf_counter()
    for tick in range(60000):
        f = game.f
        if due is None:
            if f.target:
                if style=='medals' and f.region in (5,8) and f.rails[f.i]:
                    if f.ring.x-f.x<=21:
                        due = tick
                else:
                    due = tick+(rng.randint(5,8) if style=='normal' else 4)
            elif f.mode=='swing':
                high = style in ('expert','medals') or style=='mixed' and f.leg%2
                if f.fork and high:
                    if f.delta>=7:
                        due = tick
                elif f.cue>=0:
                    due = tick+(rng.randint(4,6) if style=='normal' else 5)
        if due==tick:
            for k in keys.decode(b' ' if tick else b'e',tick/30):
                game.key(k)
            due = None
        f = game.f
        if observe:
            observe(game)
        if f.mode in ('swing','air'):
            splits[f.region] += 1
            legs[f.leg] += 1
        game.update(1/30)
        if f.over:
            assert f.mode=='won', (tick,f.i,f.leg,f.reason,f.ring,f.grade)
            assert all(legs)
            active = sum(splits)/30
            if verbose:
                print(style, 'active',round(active,3),'ending',round((tick+1)/30,3),
                      'sim',round(f.t,3),'wall',round(perf_counter()-begin,3),
                      'short',f.routes.count('1'),'stars',len(f.stars),
                      'combo',f.best_combo,'seals',f.seals,'badges',f.badges)
                for (name,*_),value in zip(ISLES,splits):
                    print(name,round(value/30,3))
                print('70 crossings + launch gate', [round(n/30,2) for n in legs])
            return f,active
    raise AssertionError('timeout')


if __name__=='__main__':
    for style in ('normal','expert','mixed','medals'):
        sail(style,verbose=True)
