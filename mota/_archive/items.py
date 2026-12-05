"""Where each weapon/armor can be obtained (chest events, shop goods)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")


def main():
    obtain = {}
    shops = {}
    for fn in sorted(os.listdir(MAPS)):
        d = json.load(open(os.path.join(MAPS, fn), encoding="utf-8"))
        mid = d["id"]
        for ev in d["events"].values():
            for pg in ev["pages"]:
                for c in pg["commands"]:
                    p = c.get("params") or []
                    code = c["code"]
                    if code in (126, 127, 128) and len(p) >= 4 and isinstance(p[0], int):
                        kind = {126: "item", 127: "weapon", 128: "armor"}[code]
                        obtain.setdefault((kind, p[0]), []).append(
                            {"map": mid, "at": [ev["x"], ev["y"]], "event": ev["name"]})
                    elif code in (302, 605) and len(p) >= 2:
                        kind_id = p[0]
                        goods = p[1] if isinstance(p[1], list) else (p[0] if isinstance(p[0], list) else [])
                        for g in goods:
                            if isinstance(g, list) and len(g) >= 2:
                                t = {0: "item", 1: "weapon", 2: "armor"}.get(g[0])
                                if t:
                                    shops.setdefault((t, g[1]), []).append(
                                        {"map": mid, "at": [ev["x"], ev["y"]], "shop": kind_id})
    json.dump({"obtain": {("%s:%d" % k): v for k, v in obtain.items()},
               "shops": {("%s:%d" % k): v for k, v in shops.items()}},
              open(os.path.join(OUT, "acquisition.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print("obtain entries", len(obtain), "shop entries", len(shops))


if __name__ == "__main__":
    main()
