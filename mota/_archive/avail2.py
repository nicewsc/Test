"""Availability closure: shops + chests + crafting chains."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
SHOPS = json.load(open(os.path.join(OUT, "shops.json"), encoding="utf-8"))
ACQ = json.load(open(os.path.join(OUT, "acquisition.json"), encoding="utf-8"))
RECIPES = json.load(open(os.path.join(OUT, "recipes.json"), encoding="utf-8"))

SHOP_CHAPTER = {1: 1, 2: 2, 3: 2, 4: 3, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9}
CHAPTER_MAPS = 25


def story_maps():
    from collections import deque
    gates = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
    setters = {int(k): v for k, v in gates["setters"].items()}
    edges = {}
    for t in gates["transfers"]:
        edges.setdefault(t["from"], []).append(t)
    on, seen, order, q = set(), {7}, [], deque([7])
    while True:
        ch = False
        while q:
            m = q.popleft()
            order.append(m)
            for t in edges.get(m, []):
                if t["need"]["variables"]:
                    continue
                if set(t["need"]["switches"]) <= on and t["to"] not in seen:
                    seen.add(t["to"])
                    q.append(t["to"])
                    ch = True
        for sw, lst in setters.items():
            if sw in on:
                continue
            for s2 in lst:
                if s2.get("map") in seen:
                    on.add(sw)
                    ch = True
                    break
        if not ch:
            break
    return order
TYPE_SETS = {"weapon": "Weapons", "armor": "Armors", "item": "Items"}


def price_of(t, i):
    arr = DB[TYPE_SETS[t]]
    if 0 <= i < len(arr) and arr[i]:
        return arr[i].get("price") or 0
    return 0


def base_available(chapter):
    """weapon/armor ids directly obtainable at this chapter -> cost."""
    avail = {}
    limit = chapter * CHAPTER_MAPS
    order = set(story_maps()[:limit])
    for sid, rows in SHOPS.items():
        if SHOP_CHAPTER.get(int(sid), 99) > chapter:
            continue
        for r in rows:
            if r["type"] in ("weapon", "armor"):
                avail[(r["type"], r["id"])] = r["price"]
    for key, places in ACQ["obtain"].items():
        kind, iid = key.split(":")
        if kind not in ("weapon", "armor"):
            continue
        if any(p["map"] in order for p in places):
            avail.setdefault((kind, int(iid)), price_of(kind, int(iid)))
    return avail


def closure(chapter, depth=6):
    avail = base_available(chapter)
    for _ in range(depth):
        changed = False
        for _, r in RECIPES.items():
            res = r["result"]
            if res["type"] not in ("weapon", "armor"):
                continue
            key = (res["type"], res["id"])
            if key in avail:
                continue
            if all((m["type"], m["id"]) in avail for m in r["materials"]):
                cost = sum(avail[(m["type"], m["id"])] * m["qty"] for m in r["materials"])
                avail[key] = min(cost, r["cost"] or cost)
                changed = True
        if not changed:
            break
    return avail


if __name__ == "__main__":
    for c in (1, 2, 3):
        a = closure(c)
        names = []
        for (t, i), cost in list(a.items())[:400]:
            arr = DB[TYPE_SETS[t]]
            if i < len(arr) and arr[i]:
                names.append("%s(%d)" % (str(arr[i]["name"]).split(":")[0], cost))
        print("chapter", c, "available", len(a))
        print("   ", " | ".join(names[:12]))
