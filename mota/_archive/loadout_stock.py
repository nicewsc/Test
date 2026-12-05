"""Stock-aware loadout: crafting consumes materials, so two items may compete."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import battle
import equip
import equip_effects
import slots as slot_mod

OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
SHOPS = json.load(open(os.path.join(OUT, "shops.json"), encoding="utf-8"))
RECIPES = json.load(open(os.path.join(OUT, "recipes.json"), encoding="utf-8"))
SHOP_CHAPTER = {1: 1, 2: 2, 3: 2, 4: 3, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9}


def stock_at(chapter):
    st = {}
    for sid, rows in SHOPS.items():
        if SHOP_CHAPTER.get(int(sid), 99) > chapter:
            continue
        for r in rows:
            key = (r["type"], r["id"])
            st[key] = st.get(key, 0) + (r["stock"] or 1)
    return st


def recipe_for(kind, iid):
    for k, r in RECIPES.items():
        res = r["result"]
        if res["type"] == kind and res["id"] == iid:
            return r
    return None


def make_pool(chapter):
    st = stock_at(chapter)
    pool = []
    for it in equip.catalogue():
        kind = "weapon" if it["id"] > 0 else "armor"
        iid = it["id"] if it["id"] > 0 else -it["id"]
        if (kind, iid) in st:
            item = dict(it)
            item["_kind"] = kind
            item["_id"] = iid
            item["_craft"] = None
            pool.append(item)
            continue
        r = recipe_for(kind, iid)
        if r and all((m["type"], m["id"]) in st for m in r["materials"]):
            item = dict(it)
            item["_kind"] = kind
            item["_id"] = iid
            item["_craft"] = r
            pool.append(item)
    return pool, st


def can_afford(item, st):
    r = item["_craft"]
    if not r:
        return True
    need = {}
    for m in r["materials"]:
        need[(m["type"], m["id"])] = need.get((m["type"], m["id"]), 0) + m["qty"]
    return all(st.get(k, 0) >= v for k, v in need.items())


def consume(item, st):
    r = item["_craft"]
    if not r:
        return
    for m in r["materials"]:
        st[(m["type"], m["id"])] = st.get((m["type"], m["id"]), 0) - m["qty"]


def choose(eid, chapter, level, gold, base_atk=2, base_def=1, enemies=None):
    n = slot_mod.slots(level)
    pool, st = make_pool(chapter)
    if not pool:
        return [], base_atk, base_def, None
    eids = enemies or [eid]

    def score(a, d, vamp=0.0, reg=0.0):
        total = 0.0
        for x in eids:
            f = battle.fight(x, a, d, vampire=vamp, regen=reg)
            total += f["net"] + 0.5 * f["rounds"]
        return total

    atk, dfn = base_atk, base_def
    vamp, reg = 0.0, 0.0
    chosen = []
    for _ in range(n):
        best = None
        for it in pool:
            if it in chosen:
                continue
            if not can_afford(it, st):
                continue
            if it.get("price", 0) > gold - sum(c.get("price", 0) for c in chosen):
                continue
            a2, d2 = atk + it["atk"], dfn + it["def"]
            ev, er = equip_effects.by_id(it["_id"]) or {}, {}
            v2 = vamp + (ev.get("vampire", 0) if ev else 0)
            r2 = reg + (ev.get("regen_hp", 0) if ev else 0)
            key = (score(a2, d2, v2, r2), -a2, -d2)
            if best is None or key < best[0]:
                best = (key, it, a2, d2, v2, r2)
        if not best:
            break
        _, it, atk, dfn, vamp, reg = best
        consume(it, st)
        chosen.append(it)
    return chosen, atk, dfn, score(atk, dfn, vamp, reg)


if __name__ == "__main__":
    eid = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    chapter = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    level = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    gold = int(sys.argv[4]) if len(sys.argv) > 4 else 3000
    chosen, atk, dfn, sc = choose(eid, chapter, level, gold)
    print("enemy", str(DB["Enemies"][eid]["name"]), "chapter", chapter, "gold", gold)
    print("atk", atk, "def", dfn, "score", sc)
    for c in chosen:
        kind = c["_craft"] and "craft" or "buy"
        print("  ", c["name"], kind, c["price"])
