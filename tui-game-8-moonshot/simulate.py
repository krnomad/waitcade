"""Seeded input experiments. No renderer, wall clock or save file required."""
from collections import Counter
from random import Random
from statistics import mean
from derby import Game

PROFILES = (
    ('중앙 고정', .035, 1.0),
    ('입문', .180, .22),
    ('연습', .105, .09),
    ('숙련', .049, .02),
)


def round_trip(seed, spread, skip):
    rng = Random(seed+519)
    g = Game(seed=seed)
    g.key('space')
    while g.state != 'end':
        p = g.pitch
        # Ignore a component of the course, or correct it after a detour.
        moves = []
        for axis,negative,positive in ((p.x,'left','right'),(p.y,'up','down')):
            if rng.random()<skip:
                continue
            if rng.random()<.25:
                moves.extend((negative,positive))
            if axis:
                moves.append(negative if axis<0 else positive)
        swing_at = p.ideal+rng.gauss(0,spread)
        time = max(0,p.reveal)+rng.uniform(.10,.29)
        for key in moves:
            if time>swing_at or g.state!='pitch':
                break
            g.update(time-g.age)
            g.key(key)
            time += rng.uniform(.065,.13)
        if g.state=='pitch':
            g.update(max(0,swing_at-g.age))
            if g.state=='pitch':
                g.key('space')
        assert g.state=='result'
        g.update(.42)
        g.key('space')
    return g


def experiment(count=30):
    for name,spread,skip in PROFILES:
        games = [round_trip(seed,spread,skip) for seed in range(count)]
        counts = Counter(r.name for g in games for r in g.history)
        courses = len({tuple((p.x,p.y) for p in g.pitches) for g in games})
        boards = sum(r.board for g in games for r in g.history)
        print(f'{name} {count}판 / 코스 {courses}종 / 평균 홈런 {mean(g.hr for g in games):.2f}'
              f' / 최장 {max(g.longest for g in games)}m / 직격 {boards} / {dict(counts)}')
        assert sum(counts.values())==count*10
        assert all(g.history==round_trip(seed,spread,skip).history for seed,g in enumerate(games))




def reaction_round(seed):
    """Respond to a visible course and SPACE prompt, including arrow-to-swing delay."""
    g = Game(seed=seed)
    g.key('space')
    rng = Random(4096+seed)
    step = 1/60
    while g.state != 'end':
        p = g.pitch
        # Draw the same reaction samples for each pitch, even after a take.
        first = rng.uniform(.32, .60)
        second = rng.uniform(.17, .32)
        transition = rng.uniform(.13, .25)
        reaction = rng.uniform(.19, .42)
        directions = []
        if p.x:
            directions.append('left' if p.x<0 else 'right')
        if p.y:
            directions.append('up' if p.y<0 else 'down')
        move_at = max(0,p.reveal)+first
        swing_at = None
        ready = 0
        while g.state=='pitch':
            if directions and g.age>=move_at:
                g.key(directions.pop(0))
                ready = g.age+transition
                move_at += second
            if g.cue and swing_at is None:
                swing_at = g.age + reaction
            if not directions and swing_at is not None and g.age>=max(ready,swing_at):
                g.key('space')
            g.update(step)
        g.update(.45)
        g.key('space')
    return g


def reaction_check(count=100):
    games = [reaction_round(seed) for seed in range(count)]
    for i in range(0,10,2):
        totals=Counter(r.name for g in games for r in g.history[i:i+2])
        print(f'{i+1}–{i+2}구 {dict(totals)}')
    late = [r for g in games for r in g.history[6:]]
    failures = sum(r.name not in ('안타','홈런') for r in late)
    print(f'반응 입력 {count}판 / 마지막 4구 중 파울·헛스윙·지켜봄 {failures}/{len(late)}')


if __name__=='__main__':
    experiment()
    reaction_check()
