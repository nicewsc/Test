"""Parse the shop tables ($goods[n]) out of 真实商店.rb."""
import ast
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SCRIPTS = os.path.join(OUT, "scripts")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))


def find_script():
    for fn in os.listdir(SCRIPTS):
        if "真实商店" in fn:
            return os.path.join(SCRIPTS, fn)
    raise FileNotFoundError


def main():
    src = open(find_script(), encoding="utf-8").read()
    shops = {}
    # $goods[N] = [ ... ] possibly spanning lines
    for m in re.finditer(r"\$goods\[(\d+)\]\s*=\s*(\[.*?\])\s*$", src, re.S | re.M):
        idx = int(m.group(1))
        body = m.group(2)
        try:
            shops[idx] = ast.literal_eval(body)
        except Exception:
            continue
    # fallback: concatenate until next assignment
    if not shops:
        blocks = re.split(r"\$goods\[(\d+)\]\s*=\s*", src)
        for i in range(1, len(blocks) - 1, 2):
            idx = int(blocks[i])
            body = blocks[i + 1]
            end = body.find("\n#")
            if end < 0:
                end = body.find("\n$goods")
            body = body[:end if end > 0 else len(body)]
            start = body.find("[")
            depth = 0
            for j in range(start, len(body)):
                if body[j] == "[":
                    depth += 1
                elif body[j] == "]":
                    depth -= 1
                    if depth == 0:
                        body = body[start:j + 1]
                        break
            try:
                shops[idx] = ast.literal_eval(body)
            except Exception:
                pass
    out = {}
    for shop, goods in sorted(shops.items()):
        rows = []
        for g in goods:
            if not isinstance(g, list) or len(g) < 2:
                continue
            kind, gid = g[0], g[1]
            stock = g[2] if len(g) > 2 else 1
            if kind == 1:
                name = str(DB["Weapons"][gid]["name"]) if gid < len(DB["Weapons"]) and DB["Weapons"][gid] else "?"
                price = DB["Weapons"][gid].get("price", 0) if DB["Weapons"][gid] else 0
                typ = "weapon"
            elif kind == 0:
                name = str(DB["Items"][gid]["name"]) if gid < len(DB["Items"]) and DB["Items"][gid] else "?"
                price = DB["Items"][gid].get("price", 0) if DB["Items"][gid] else 0
                typ = "item"
            elif kind == 2:
                name = str(DB["Armors"][gid]["name"]) if gid < len(DB["Armors"]) and DB["Armors"][gid] else "?"
                price = DB["Armors"][gid].get("price", 0) if DB["Armors"][gid] else 0
                typ = "armor"
            else:
                name, price, typ = "?", 0, str(kind)
            rows.append({"type": typ, "id": gid, "name": name, "price": price, "stock": stock})
        out[shop] = rows
    json.dump(out, open(os.path.join(OUT, "shops.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("shops", len(out))
    for s in sorted(out)[:3]:
        print("  shop", s, "items", len(out[s]))
        for r in out[s][:6]:
            print("    ", r["type"], r["id"], r["name"], r["price"])


if __name__ == "__main__":
    main()
