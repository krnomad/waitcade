"""Repeatable Space timing experiments. No rendering, exact 120 Hz inputs."""
import random
from collections import Counter
from statistics import mean

from flight import DT, NAMES
from skyhook import Game, Input


def trial(catch=.2, release=.18, jitter=0., seed=0, beat=None):
    game, keyboard = Game(), Input()
    rng = random.Random(seed)
    due = 0
    for tick in range(120*80):
        f = game.f
        if due is None:
            if f.target or (f.mode=='swing' and f.cue>=0):
                reaction = rng.gauss(catch if f.target else release, jitter)
                due = tick+max(0,round(reaction/DT))
        if tick==due:
            for key in keyboard.decode(b' ',tick*DT):
                game.key(key)
            due = tick+round(beat/DT) if beat else None
        game.update(DT)
        if game.f.over:
            return game.f
    raise AssertionError('time limit')


def main():
    print('catch release    result   sim_s  perfect combo stars score')
    for catch,release in ((.05,.05),(.10,.12),(.12,.18),(.15,.22),
                          (.18,.16),(.20,.20),(.22,.24),(.24,.28),
                          (.28,.32),(.30,.35),(.35,.40),(.42,.46)):
        f = trial(catch,release)
        print(f'{catch:5.2f} {release:6.2f} {f.mode:>6} #{f.i+1:02d} {f.t:6.2f}'
              f' {f.perfect:6} {f.best_combo:5} {len(f.stars):5} {f.score:6} {f.reason}')
    for jitter in (.05,.10,.15):
        runs = [trial(.22,.20,jitter,i) for i in range(100)]
        won = [f for f in runs if f.mode=='won']
        failures = Counter(NAMES[f.ring.stage] for f in runs if f.mode=='lost')
        print(f'jitter={jitter:.2f}s  wins={len(won)}/100  '
              f'avg perfect={mean(f.perfect for f in runs):.1f}  losses={dict(failures)}')
    beats = [trial(beat=i/100) for i in range(45,111,5)]
    print('fixed intervals 0.45..1.10:',sum(f.mode=='won' for f in beats),
          'wins out of',len(beats),'/ last rings:',[f.i+1 for f in beats])


if __name__=='__main__':
    main()
