"""What equipment is obtainable at a given story point."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
SHOPS = json.load(open(os.path.join(OUT, "shops.json"), encoding="utf-8"))
ACQ = json.load(open(os.path.join(OUT, "acquisition.json"), encoding="utf-8"))

# shop id -> story chapter it belongs to (from the comments in 真实商店.rb)
SHOP_CHAPTER = {1: 1, 2: 2, 3: 2, 4: 3, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9}


def shop_items(chapter):
    out = set()
    for sid, rows in SHOPS.items():
        if SHOP_CHAPTER.get(int(sid), 99) > chapter:
            continue
        for r in rows:
            if r["type"] == "weapon":
                out.add(r["id"])
    return out


def chest_items(chapter, chapter_maps):
    out = set()
    for key, places in ACQ["obtain"].items():
        kind, iid = key.split(":")
        if kind != "weapon":
            continue
        for p in places:
            if p["map"] in chapter_maps:
                out.add(int(iid))
                break
    return out


def available_weapons(chapter, chapter_maps=()):
    return shop_items(chapter) | chest_items(chapter, set(chapter_maps))


if __name__ == "__main__":
    for c in (1, 2, 3):
        ids = available_weapons(c)
        names = [str(DB["Weapons"][i]["name"]) for i in sorted(ids) if i < len(DB["Weapons"]) and DB["Weapons"][i]]
        print("chapter", c, "weapons", len(ids))
        print("   ", " | ".join(names[:10]))
