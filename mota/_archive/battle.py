"""Battle model including lifesteal / manasteal per round.

Late game you may deliberately lower damage to lengthen fights and drain more
HP/MP from the monster, so the objective is net resource change, not raw kills.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))

MEASURED = {
    (2, 2, 1): 20, (4, 2, 1): 51, (3, 2, 1): 72, (5, 2, 1): 141,
    (2, 3, 2): 2, (4, 3, 2): 23, (2, 4, 2): -2, (2, 5, 2): -4,
}


def enemy(eid):
    return DB["Enemies"][eid]


def rounds_of(eid, patk):
    e = enemy(eid)
    ehp = e.get("maxhp") or 1
    edef = e.get("pdef") or 0
    hits = math.ceil(ehp / max(patk - edef, 1))
    return max(hits - 1, 0)


def damage_taken(eid, patk, pdef):
    key = (eid, patk, pdef)
    if key in MEASURED:
        return MEASURED[key]
    e = enemy(eid)
    agi = e.get("agi") or 0
    eatk = e.get("atk") or 0
    r = rounds_of(eid, patk)
    ehits = math.ceil(r * agi / 100.0)
    per = max(eatk - pdef, 0) * math.sqrt(agi) / 10.0
    return int(round(ehits * per))


def fight(eid, patk, pdef, vampire=0.0, regen=0.0, mana_regen=0.0):
    """vampire = fraction of damage dealt healed (total is ~constant).

    regen / mana_regen are per-round, so longer fights do pay off with those.
    """
    e = enemy(eid)
    ehp = e.get("maxhp") or 1
    r = rounds_of(eid, patk)
    taken = damage_taken(eid, patk, pdef)
    heal = vampire * ehp + regen * r
    mana = mana_regen * r
    return {"rounds": r, "taken": taken, "heal": heal, "mana": mana,
            "net": taken - heal}


def best_attack(eid, pdef, vampire=0.0, regen=0.0, max_atk=400):
    """Pick the attack value that maximises net drain (min net taken)."""
    best = None
    for patk in range(1, max_atk + 1):
        d = fight(eid, patk, pdef, vampire=vampire, regen=regen)
        key = (d["net"], d["rounds"])
        if best is None or key < best[0]:
            best = (key, patk, d)
    return best


if __name__ == "__main__":
    # demo: lifesteal per round vs a weak monster
    print("vampire 0.3:", fight(2, 4, 2, vampire=0.3))
    print("regen +2/round:", fight(2, 1, 2, regen=2))
    print("best attack vampire=0.3:", best_attack(2, 2, vampire=0.3)[1:])
    print("best attack regen=2:", best_attack(2, 2, regen=2)[1:])
