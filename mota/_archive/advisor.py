"""Equipment advisor: slots + availability + buy/craft decision."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import avail2
import equip
import slots as slot_mod

OUT = os.path.join(HERE, "out")
RECIPES = json.load(open(os.path.join(OUT, "recipes.json"), encoding="utf-8"))
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))


def craft_options(name):
    res = []
    for k, r in RECIPES.items():
        if r["result"]["name"].split(":")[0] == str(name).split(":")[0]:
            res.append((int(k), r))
    return res


def advise(eid, chapter, level, gold, base_atk=2, base_def=1, vampire=0.0, regen=0.0):
    n = slot_mod.slots(level)
    allowed = avail2.closure(chapter)
    pool = []
    for it in equip.catalogue():
        key = ("weapon" if it["id"] > 0 else "armor", abs(it["id"]) if it["id"] < 0 else it["id"])
        if it["id"] < 0:
            key = ("armor", -it["id"])
        else:
            key = ("weapon", it["id"])
        if key not in allowed:
            continue
        it = dict(it)
        it["price"] = allowed[key]
        pool.append(it)
    import story_mons
    mons = story_mons.chapter_monsters(chapter)
    chosen, atk, dfn, dmg = equip.best_loadout(base_atk, base_def, eid, slots=n,
                                               budget=gold, chapter=None, pool=pool,
                                               enemies=mons or None,
                                               vampire=vampire, regen=regen)
    buy_cost = sum(c["price"] for c in chosen)
    rows = []
    for c in chosen:
        base = c["name"].split(":")[0]
        opts = craft_options(base)
        craft = min((r["cost"] for _, r in opts), default=None)
        rows.append({"name": c["name"], "price": c["price"], "craft_cost": craft})
    return {
        "slots": n,
        "atk": atk,
        "def": dfn,
        "damage": dmg,
        "buy_cost": buy_cost,
        "items": rows,
    }


if __name__ == "__main__":
    argv = sys.argv[1:]
    nums = [x for x in argv if not x.startswith("--")]
    args = [int(x) for x in nums[:4]] if nums else [2, 1, 1, 500]
    eid, chapter, level, gold = args[:4]
    vampire = float(next((x.split("=")[1] for x in argv if x.startswith("--vampire=")), 0))
    regen = float(next((x.split("=")[1] for x in argv if x.startswith("--regen=")), 0))
    a = advise(eid, chapter, level, gold, vampire=vampire, regen=regen)
    print("vampire", vampire, "regen", regen)
    print("enemy", str(DB["Enemies"][eid]["name"]))
    print("chapter", chapter, "level", level, "gold", gold, "slots", a["slots"])
    print("result atk", a["atk"], "def", a["def"], "damage", a["damage"], "cost", a["buy_cost"])
    for it in a["items"]:
        print("  ", it["name"], "buy", it["price"], "craft", it["craft_cost"])
