"""Key economy: pickups vs doors per map."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")
KEY_IDS = {1: "黄", 2: "蓝", 3: "红", 41: "绿"}
DOOR_NAME = {"黄门": "黄", "蓝门": "蓝", "红门": "红", "绿门": "绿"}


def scan(mid):
    d = json.load(open(os.path.join(MAPS, "%03d.json" % mid), encoding="utf-8"))
    gain = {"黄": 0, "蓝": 0, "红": 0, "绿": 0}
    bulk = {"黄": 0, "蓝": 0, "红": 0, "绿": 0}
    door = {"黄": 0, "蓝": 0, "红": 0, "绿": 0}
    for e in d["events"].values():
        n = e["name"]
        for k, color in DOOR_NAME.items():
            if n.startswith(k):
                door[color] += 1
        for k, color in (("黄钥匙", "黄"), ("蓝钥匙", "蓝"), ("红钥匙", "红"), ("绿钥匙", "绿")):
            if n.startswith(k):
                try:
                    gain[color] += int(n.split(":")[1]) if ":" in n else 1
                except Exception:
                    gain[color] += 1
        seen = set()
        for pg in e["pages"]:
            for c in pg["commands"]:
                p = c.get("params") or []
                if c["code"] == 126 and len(p) >= 4 and p[0] in KEY_IDS:
                    key = (p[0], p[3])
                    if key in seen:
                        continue
                    seen.add(key)
                    amount = p[3]
                    normal = amount <= 5 and "挑战" not in n and "调整" not in n
                    if normal:
                        gain[KEY_IDS[p[0]]] += amount
                    else:
                        bulk[KEY_IDS[p[0]]] += amount
    return gain, door, d["name"], bulk


def main():
    rows = {}
    for fn in sorted(os.listdir(MAPS)):
        mid = int(fn[:-5])
        g, dr, name, bulk = scan(mid)
        if any(g.values()) or any(dr.values()):
            rows[mid] = {"g": g, "d": dr, "name": name, "bulk": bulk}
    json.dump(rows, open(os.path.join(OUT, "keys.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    tot_g = {c: 0 for c in "黄蓝红绿"}
    tot_d = {c: 0 for c in "黄蓝红绿"}
    for r in rows.values():
        for c in tot_g:
            tot_g[c] += r["g"][c]
            tot_d[c] += r["d"][c]
    print("maps with keys/doors:", len(rows))
    print("total pickups:", tot_g)
    print("total doors:", tot_d)
    for mid in sorted(rows)[:12]:
        r = rows[mid]
        print("  图%-3d %-10s 得%s 门%s" % (mid, r["name"][:10], r["g"], r["d"]))


if __name__ == "__main__":
    main()
