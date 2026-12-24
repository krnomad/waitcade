"""Repeatable strategy checks. Simulate real inputs at fixed polling intervals."""
from stall import Game, DURATION, TIMES
import random
from statistics import mean


def check(g):
    b = g.book
    assert b.baked == b.waste+b.sold
    assert b.served+b.missed == len(TIMES[g.day-1])
    assert b.fans <= b.served and b.tips == b.crisp*300+b.quick*100
    assert not g.queue and not g.future and g.t == DURATION
    assert g.cash == sum(x.sales+x.tips-x.cost-100*x.waste-x.spent for x in g.books)


def run(seed, strategy):
    g = Game(seed)
    rng = random.Random(seed)
    g.key("1")
    while True:
        nxt = 0
        while g.mode == "open":
            g.step(.05)
            if g.mode != "open":
                break
            assert len(g.queue) <= 4
            if g.t >= nxt:
                nxt = g.t+.14
                if strategy == "idle":
                    continue
                if strategy == "spam":
                    g.key(rng.choice("1234f"))
                elif strategy == "slow":
                    nxt = g.t+rng.uniform(.25, .58)
                    g.pilot(0, 2.32)
                elif strategy == "mistakes":
                    nxt = g.t+rng.uniform(.18, .37)
                    if rng.random() < .07:
                        g.key(rng.choice("123f"))
                    else:
                        g.pilot(3, 1.94)
                elif strategy == "batch":
                    for i, cake in enumerate(g.pans):
                        if not cake or g.t-cake.since > 2:
                            g.key(str(i+1))
                else:
                    g.pilot(0 if strategy == "react" else 4.5)
        check(g)
        if g.mode == "result":
            return g
        if strategy != "save":
            g.invest()
        g.key(" ")


if __name__ == "__main__":
    for policy in ("ahead", "save", "react", "slow", "mistakes", "batch", "spam", "idle"):
        games = [run(i, policy) for i in range(30)]
        print(f"{policy:10} win {sum(g.won for g in games):2}/30", end="  ")
        for key, fn in (("fans", lambda g:g.fans), ("cash", lambda g:g.cash),
                        ("waste", lambda g:sum(b.waste for b in g.books)),
                        ("miss", lambda g:sum(b.missed for b in g.books))):
            print(f"{key} {mean(map(fn, games)):6.1f}", end="  ")
        print()
