"""Fit the battle damage formula against measured panel values."""
import itertools
import math

# measured: (enemy_id, player_atk, player_def, enemy_hp, enemy_atk, enemy_agi, panel_damage)
OBS = [
    (2, 2, 1, 32, 3, 80, 20),
    (4, 2, 1, 25, 6, 70, 51),
    (3, 2, 1, 80, 2, 50, 72),
    (5, 2, 1, 42, 5, 90, 141),
    (2, 3, 2, 32, 3, 80, 2),
    (4, 3, 2, 25, 6, 70, 23),
    (2, 4, 2, 32, 3, 80, -2),
    (2, 5, 2, 32, 3, 80, -4),
]


def hits_of(ehp, patk, mode):
    if mode == "ceil":
        return math.ceil(ehp / patk)
    if mode == "floor1":
        return ehp // patk + 1
    return int(round(ehp / patk))


def rounds_of(hits, mode):
    return hits if mode == "all" else hits - 1


def ehits_of(rounds, agi, mode):
    v = rounds * agi / 100.0
    if mode == "ceil":
        return math.ceil(v)
    if mode == "floor":
        return math.floor(v)
    return int(round(v))


def per_of(eatk, pdef, agi, armor):
    base = max(eatk - pdef, 0) * math.sqrt(agi) / 10.0
    if armor == "none":
        return base
    if armor == "1.06":
        return base / 1.06
    if armor == "def":
        return base / (1 + 0.06 * max(pdef, 0))
    return base * (1 - 0.06 * max(pdef, 0))


def final_of(x, mode):
    if mode == "ceil":
        return math.ceil(x)
    if mode == "floor":
        return math.floor(x)
    return int(round(x))


def main():
    best = []
    for h, r, e, a, f in itertools.product(["ceil", "floor1", "round"], ["all", "minus"], ["ceil", "floor", "round"],
                                            ["none", "1.06", "def", "pct"], ["ceil", "floor", "round"]):
        err = 0
        ok = 0
        for eid, patk, pdef, ehp, eatk, agi, panel in OBS:
            hits = hits_of(ehp, patk, h)
            rounds = rounds_of(hits, r)
            eh = ehits_of(rounds, agi, e)
            per = per_of(eatk, pdef, agi, a)
            val = final_of(eh * per, f)
            # player counter-heal model: heal = 1.8*patk once when damage < 0
            if panel < 0:
                val = val - int(1.8 * patk * 1)  # counter heal
            err += abs(val - panel)
            ok += (abs(val - panel) <= 2)
        best.append((err, ok, h, r, e, a, f))
    best.sort()
    for b in best[:8]:
        print("err=%-4d within2=%-2d hits=%-6s rounds=%-5s ehits=%-5s armor=%-4s final=%s" % b)


if __name__ == "__main__":
    main()
