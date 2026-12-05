"""Parse the crafting recipe list from ★物品合成.rb."""
import ast
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SCRIPTS = os.path.join(OUT, "scripts")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))

TYPE_NAME = {0: "item", 1: "armor", 2: "weapon"}


def name_of(t, i):
    arr = {"item": DB["Items"], "weapon": DB["Weapons"], "armor": DB["Armors"]}[t]
    if 0 <= i < len(arr) and arr[i]:
        return str(arr[i].get("name", "?"))
    return "?"


def price_of(t, i):
    arr = {"item": DB["Items"], "weapon": DB["Weapons"], "armor": DB["Armors"]}[t]
    if 0 <= i < len(arr) and arr[i]:
        return arr[i].get("price", 0) or 0
    return 0


def main():
    src = None
    for fn in os.listdir(SCRIPTS):
        if "物品合成" in fn:
            src = open(os.path.join(SCRIPTS, fn), encoding="utf-8").read()
            break
    assert src
    recipes = {}
    for m in re.finditer(r"@recipe_list\[(\d+)\]\s*=\s*Game_Recipe\.new\((.*?)\)", src, re.S):
        idx = int(m.group(1))
        args_src = m.group(2)
        # find the five assignments preceding this line
        start = src.rfind("材料 =", 0, m.start())
        block = src[start:m.start()]
        def arr(tag):
            mm = re.search(tag + r"\s*=\s*(\[[^\]]*\])", block)
            return ast.literal_eval(mm.group(1)) if mm else []
        mats = arr("材料")
        types = arr("材料种类")
        qty = arr("材料数量")
        res = re.search(r"成品\s*=\s*(-?\d+)", block)
        rest = re.search(r"成品种类\s*=\s*(-?\d+)", block)
        if not (mats and types and qty and res and rest):
            continue
        rid, rtype = int(res.group(1)), int(rest.group(1))
        rows = []
        for i in range(min(len(mats), len(types), len(qty))):
            t = TYPE_NAME.get(types[i], "item")
            rows.append({"type": t, "id": mats[i], "name": name_of(t, mats[i]),
                         "qty": qty[i], "price": price_of(t, mats[i])})
        rtn = TYPE_NAME.get(rtype, "item")
        recipes[str(idx)] = {
            "result": {"type": rtn, "id": rid, "name": name_of(rtn, rid),
                       "price": price_of(rtn, rid)},
            "materials": rows,
            "cost": sum(r["price"] * r["qty"] for r in rows),
        }
    json.dump(recipes, open(os.path.join(OUT, "recipes.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("recipes", len(recipes))
    for k in sorted(recipes, key=int)[:4]:
        r = recipes[k]
        print(" ", k, r["result"]["name"], "cost", r["cost"], "result price", r["result"]["price"])
        print("     ", [(x["name"], x["qty"]) for x in r["materials"]])


if __name__ == "__main__":
    main()
