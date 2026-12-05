"""Equipment tags + greedy 6-slot loadout (slots unlock with story progress)."""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))

TAG = re.compile(r"^([A-Z]+)(-?\d+)$")


def parse_name(name):
    """Map equipment name tags to stats.

    Single letters: A atk, C attack speed, D defence.
    Two letters: MH maxhp, MS maxsp, ST str, PT dex, BL lifesteal,
                 SR mp regen, MA magic atk, MD magic def, GD defence, MI hit.
    """
    st = {"atk": 0, "def": 0, "spd": 0, "matk": 0, "mdef": 0, "hp": 0,
          "vampire": 0.0, "mp_regen": 0.0}
    for p in str(name).split(":")[1:]:
        m = TAG.match(p)
        if not m:
            continue
        tag, val = m.group(1), float(m.group(2))
        if tag == "A":
            st["atk"] += val
        elif tag == "C":
            st["spd"] += val
        elif tag == "D":
            st["def"] += val
        elif tag == "MH":
            st["hp"] += val
        elif tag == "MS":
            st["mp"] = st.get("mp", 0) + val
        elif tag == "ST":
            st["atk"] += val
        elif tag == "PT":
            st["def"] += val
        elif tag == "BL":
            st["vampire"] += val
        elif tag == "SR":
            st["mp_regen"] += val
        elif tag == "MA":
            st["matk"] += val
        elif tag == "MD":
            st["mdef"] += val
        elif tag == "GD":
            st["def"] += val
    return st


def effects_for(item):
    import equip_effects
    e = equip_effects.by_id(item["id"]) if item["id"] > 0 else None
    if not e:
        for k, v in equip_effects.EFFECTS.items():
            if v["name"] == item["name"].split(":")[0]:
                e = v
                break
    e = e or {}
    return (e.get("vampire", 0.0), e.get("regen_hp", 0.0))


def catalogue():
    res = []
    for i, w in enumerate(DB["Weapons"]):
        if not w or not w.get("name"):
            continue
        st = parse_name(w["name"])
        st["atk"] += (w.get("atk") or 0)
        st["def"] += (w.get("pdef") or 0)
        st["id"] = i
        st["name"] = w["name"]
        st["price"] = w.get("price") or 0
        res.append(st)
    for i, a in enumerate(DB["Armors"]):
        if not a or not a.get("name"):
            continue
        st = parse_name(a["name"])
        st["atk"] += (a.get("atk") or 0)
        st["def"] += (a.get("pdef") or 0)
        st["id"] = -i - 1
        st["name"] = a["name"]
        st["price"] = a.get("price") or 0
        res.append(st)
    return res


def damage(patk, pdef, e):
    ehp = e.get("maxhp") or 1
    agi = e.get("agi") or 0
    eatk = e.get("atk") or 0
    hits = math.ceil(ehp / max(patk, 1))
    rounds = max(hits - 1, 0)
    ehits = math.ceil(rounds * agi / 100.0)
    per = max(eatk - pdef, 0) * math.sqrt(agi) / 10.0
    return int(math.ceil(ehits * per))


def rounds_of(patk, e):
    ehp = e.get("maxhp") or 1
    return math.ceil(ehp / max(patk, 1))


def score(dmg, rounds):
    return dmg + 3.0 * rounds


def best_loadout(base_atk, base_def, eid, slots=6, budget=None, pool=None, chapter=None,
                 enemies=None, vampire=0.0, regen=0.0):
    e = DB["Enemies"][eid]
    eids = enemies or [eid]
    cands = pool if pool is not None else catalogue()
    if chapter is not None:
        import avail
        allowed = avail.available_weapons(chapter)
        cands = [c for c in cands if c["id"] > 0 and c["id"] in allowed]
    BLACK = ("赤练天盘",)
    cands = [c for c in cands if not any(b in c["name"] for b in BLACK)]
    cands = [c for c in cands if budget is None or (c["price"] or 0) <= budget]
    chosen = []
    used = set()
    atk, dfn = base_atk, base_def
    import battle

    def total_score(a, d, vamp, reg):
        total = 0.0
        for x in eids:
            f = battle.fight(x, a, d, vampire=vamp, regen=reg)
            total += f["net"] + 0.5 * f["rounds"]
        return total

    vamp_acc, regen_acc = vampire, regen
    cur = total_score(atk, dfn, vamp_acc, regen_acc)
    for _ in range(slots):
        best = None
        for c in cands:
            if c["id"] in used:
                continue
            a2, d2 = atk + c["atk"], dfn + c["def"]
            cv, cr = effects_for(c)
            key = (total_score(a2, d2, vamp_acc + cv, regen_acc + cr), -a2, -d2)
            if best is None or key < best[0]:
                best = (key, c, a2, d2)
        if not best or best[0][0] >= cur:
            break
        _, c, atk, dfn = best
        cv, cr = effects_for(c)
        vamp_acc += cv
        regen_acc += cr
        cur = best[0][0]
        used.add(c["id"])
        chosen.append(c)
    return chosen, atk, dfn, cur


if __name__ == "__main__":
    import sys
    eid = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    slots = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    base_atk = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    base_def = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    budget = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
    chapter = int(sys.argv[6]) if len(sys.argv) > 6 else None
    chosen, atk, dfn, d = best_loadout(base_atk, base_def, eid, slots, budget, chapter=chapter)
    print("enemy", str(DB["Enemies"][eid]["name"]), "slots", slots)
    print("result atk", atk, "def", dfn, "damage", d)
    for c in chosen:
        print("  ", c["name"], "price", c["price"])
