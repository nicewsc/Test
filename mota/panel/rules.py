"""Battle damage model with measured-panel overrides."""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))

# (enemy_id, player_atk, player_def) -> measured damage (negative = heal)
ENEMY_SKILLS = json.load(open(os.path.join(OUT, "enemy_skills.json"), encoding="utf-8"))
SKILL_EFFECTS = json.load(open(os.path.join(OUT, "skill_effects.json"), encoding="utf-8"))
ENEMY_CATS = {}
for _eid, _ids in ENEMY_SKILLS.items():
    ENEMY_CATS[_eid] = {SKILL_EFFECTS.get(str(_i), {}).get("category") for _i in _ids}
    ENEMY_CATS[_eid].discard(None)
    ENEMY_CATS[_eid] = tuple(ENEMY_CATS[_eid])

MEASURED = {
    (2, 2, 1): 20,
    (2, 2, 0): 31,
    (2, 3, 0): 9,
    (2, 3, 1): 9,
    (6, 3, 1): 133, (4, 2, 1): 51, (3, 2, 1): 72, (5, 2, 1): 141,
    (2, 3, 2): 2, (4, 3, 2): 23, (2, 4, 2): -2, (2, 5, 2): -4,
    # panel readings at player atk2 / def1
    (6, 2, 1): 281,
    (5, 3, 1): 64,
    (5, 3, 2): 47,
    (6, 3, 2): 110,
    (6, 4, 2): 70,
    (5, 4, 2): 26,
    (7, 4, 2): 115,
    (10, 4, 2): 232,
    (4, 4, 2): 11,
    (4, 3, 1): 30,
    (3, 4, 2): 16,
    (3, 2, 0): 97,
    (3, 3, 2): 27,
}

# panel-derived multipliers: panel damage / formula damage at (atk2, def1)
MONSTER_MULT = {
    2: 20 / 23.0,    # 荷依米    rounds 15 dmg 20
    4: 51 / 42.0,    # 幽林鬼火  rounds 15 dmg 51
    3: 1.0,          # 软泥怪：毒伤已进公式，面板点用实测覆盖
    5: 141 / 144.0,  # 荷依米战士 rounds 41 dmg 141
    6: 281 / 252.0,  # 倍荷玛    rounds 57 dmg 281
}


def enemy(eid):
    return DB["Enemies"][eid]


def formula(eid, patk, pdef):
    e = enemy(eid)
    edef = e.get("pdef") or 0
    ehp = e.get("maxhp") or 1
    agi = e.get("agi") or 0
    per_hit = max(patk - edef, 1)
    rounds = max(math.ceil(ehp / per_hit) - 1, 0)
    ehits = math.ceil(rounds * agi / 100.0)
    base = max(e.get("atk") or 0 - pdef, 0)
    dmg = ehits * max((e.get("atk") or 0) - pdef, 0) * math.sqrt(agi) / 10.0
    cats = ENEMY_CATS.get(str(eid), ())
    if "poison" in cats:
        dmg += 2 * ehits
    if "frost" in cats:      # 减速：玩家出手变少
        dmg *= 1.20
    if "leech" in cats:      # 吸血：战斗被拖长
        dmg *= 1.15
    if "evade" in cats:      # 闪避：玩家会 miss
        dmg *= 1.10
    if "thunder" in cats:    # 轰雷：额外法术伤害
        dmg += 0.5 * ehits
    if "suppress" in cats:   # 威压：玩家攻防被削
        dmg *= 1.25
    return int(round(dmg))


def _old_formula(eid, patk, pdef):
    e = enemy(eid)
    ehp = e.get("maxhp") or 1
    agi = e.get("agi") or 0
    eatk = e.get("atk") or 0
    edef = e.get("pdef") or 0
    per_hit = max(patk - edef, 1)
    rounds = math.ceil(ehp / per_hit)
    ehits = math.ceil(rounds * agi / 100.0)
    per = max(eatk - pdef, 0) * math.sqrt(agi) / 10.0
    return int(round(ehits * per))


def _nearest_measured(eid, patk, pdef):
    best = None
    for (e, a, d), val in MEASURED.items():
        if e != eid:
            continue
        dist = abs(a - patk) * 3 + abs(d - pdef)
        if best is None or dist < best[0]:
            best = (dist, val)
    return None if best is None else best[1]



def formula2(eid, patk, pdef, armor=0.0, miss=0.0, regen=0.0, hitrate=1.0):
    e = enemy(eid) or {}
    edef = e.get("pdef") or 0
    ehp = e.get("maxhp") or 1
    eatk = e.get("atk") or 0
    per = max(patk - edef, 0) * (hitrate if hitrate and hitrate > 0 else 1.0)
    if per <= 0:
        return 0.0
    rounds = math.ceil(ehp / per)
    red = armor * 0.06
    red = red / (1.0 + red) if red > 0 else red
    taken = max(eatk - pdef, 0) * (1.0 - red) * (1.0 - miss)
    return max(rounds * (taken - regen), 0.0)

AUTO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "measured_auto.json")
try:
    for _k, _v in json.load(open(AUTO_FILE, encoding="utf-8")).items():
        _parts = _k.split(",")
        MEASURED[(int(_parts[0]), int(_parts[1]), int(_parts[2]))] = _v
except Exception:
    pass
_AUTO = {}


def remember(eid, atk, dfn, dmg):
    key = "%d,%d,%d" % (eid, atk, dfn)
    if MEASURED.get((eid, atk, dfn)) == dmg:
        return
    MEASURED[(eid, atk, dfn)] = dmg
    _AUTO[key] = dmg
    if len(_AUTO) % 10 == 1:
        try:
            json.dump(_AUTO, open(AUTO_FILE, "w", encoding="utf-8"))
        except Exception:
            pass


FIT = {}
try:
    import json as _json
    import os as _os
    _p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "out", "damage_fit.json")
    FIT = _json.load(open(_p, encoding="utf-8"))
except Exception:
    AUTO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "measured_auto.json")
try:
    for _k, _v in json.load(open(AUTO_FILE, encoding="utf-8")).items():
        _parts = _k.split(",")
        MEASURED[(int(_parts[0]), int(_parts[1]), int(_parts[2]))] = _v
except Exception:
    pass
_AUTO = {}


def remember(eid, atk, dfn, dmg):
    key = "%d,%d,%d" % (eid, atk, dfn)
    if MEASURED.get((eid, atk, dfn)) == dmg:
        return
    MEASURED[(eid, atk, dfn)] = dmg
    _AUTO[key] = dmg
    if len(_AUTO) % 10 == 1:
        try:
            json.dump(_AUTO, open(AUTO_FILE, "w", encoding="utf-8"))
        except Exception:
            pass


FIT = {}


def fitted(eid, patk, pdef):
    row = FIT.get(str(eid))
    if not row:
        return None
    e = enemy(eid) or {}
    edef = e.get("pdef") or 0
    ehp = e.get("maxhp") or 1
    eatk = e.get("atk") or 0
    per_hit = max(patk - edef, 0)
    if per_hit <= 0:
        return None
    rounds = math.ceil(ehp / per_hit)
    val = row["k"] * rounds * max(eatk - pdef, 0) + row["c"] * rounds
    return int(round(max(val, 0)))


def raw(eid, patk, pdef, armor=0.0, miss=0.0, regen=0.0, hitrate=1.0):
    f = fitted(eid, patk, pdef)
    if f is not None:
        return f
    return int(round(formula2(eid, patk, pdef, armor, miss, regen, hitrate)))


def damage(eid, patk, pdef, armor=0.0, miss=0.0, regen=0.0, hitrate=1.0):
    key = (eid, patk, pdef)
    if key in MEASURED:
        return int(round(MEASURED[key]))
    pts = [k for k in MEASURED if k[0] == eid]
    if pts:
        key = min(pts, key=lambda k: abs(k[1]-patk)*3 + abs(k[2]-pdef))
        base = formula2(*key)
        cur = formula2(eid, patk, pdef, armor, miss, regen, hitrate)
        if abs(base) > 1e-6:
            return int(round(cur * MEASURED[key] / base))
        return int(round(MEASURED[key]))
    return int(round(formula2(eid, patk, pdef, armor, miss, regen, hitrate)))
    d = formula(eid, patk, pdef) * MONSTER_MULT.get(eid, 1.0)
    # counter-heal at high attack (empirical: ~1.8 * atk once, when attack is high)
    if patk >= 4:
        d -= int(1.8 * patk)
    return int(round(max(d, -int(1.8 * patk))))


if __name__ == "__main__":
    for k, v in MEASURED.items():
        print(k, "measured", v, "formula", formula(*k))
