"""Global target ranking across maps, including leftovers."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import avail2
import plan as P
import route2
import rules

OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
VALUE = {"红宝石": 6.0, "蓝宝石": 4.0, "生命上限": 3.0, "黄钥匙": 2.0, "蓝钥匙": 4.0, "血瓶": 1.0}


def map_targets(mid):
    d = json.load(open(os.path.join(OUT, "maps", "%03d.json" % mid), encoding="utf-8"))
    doors = {(e["x"], e["y"]) for e in d["events"].values() if ("门" in e["name"]) and ("机关" not in e["name"])}
    pots, items, mons = {}, {}, {}
    for e in d["events"].values():
        n, pos = e["name"], (e["x"], e["y"])
        if n.startswith("怪物"):
            try:
                mons[pos] = int(n[2:5])
            except ValueError:
                pass
        elif n.startswith("血瓶"):
            try:
                pots[pos] = int(n.split(":")[1])
            except Exception:
                pots[pos] = 50
        elif n.startswith(("红宝石", "蓝宝石", "生命上限", "黄钥匙", "蓝钥匙")):
            items[pos] = n
    return d, doors, items, pots, mons


def main(atk=4, dfn=2, limit_maps=12):
    lo_dir = os.path.join(OUT, "leftovers")
    files = sorted(os.listdir(lo_dir)) if os.path.isdir(lo_dir) else []
    order = [int(f[3:6]) for f in files if f.startswith("map") and f.endswith(".json")]
    rows = []
    for mid in order:
        d, doors, items, pots, mons = map_targets(mid)
        leftover = json.load(open(os.path.join(lo_dir, "map%03d.json" % mid), encoding="utf-8"))
        left_items = {(tuple(x["pos"])): x["name"] for x in leftover["left"] if x["kind"] == "item"}
        left_mons = {tuple(x["pos"]): x["eid"] for x in leftover["left"] if x["kind"] == "mon" and x.get("eid")}
        items = left_items
        mons = left_mons
        # entry: use first transfer destination into this map
        gates = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
        entry = None
        for t in gates["transfers"]:
            if t["to"] == mid:
                entry = tuple(t["to_at"])
                break
        if not entry or not P.passable(mid, d, *entry):
            continue
        alive = {p: rules.damage(e, atk, dfn) for p, e in mons.items()}
        for pos, name in items.items():
            base = name.split(":")[0]
            val = VALUE.get(base, 1.0)
            try:
                cnt = int(name.split(":")[1])
            except Exception:
                cnt = 1
            if base in ("红宝石", "蓝宝石"):
                val = val * cnt / 3.0
            r = route2.route(mid, d, entry, pos, doors, alive)
            if not r:
                continue
            cost = sum(max(0, alive.get(p, 0)) for p in r[2])
            rows.append({"map": mid, "kind": base, "pos": pos, "value": round(val, 2),
                         "cost": cost, "steps": len(r[0]),
                         "ratio": round(val / (cost + 0.1), 3)})
        for pos, dm in alive.items():
            val = 1.0 + (DB["Enemies"][mons[pos]].get("gold") or 0) * 0.4
            if dm <= 0:
                continue
            rows.append({"map": mid, "kind": "monster",
                         "name": str(DB["Enemies"][mons[pos]].get("name")).split(":")[0],
                         "pos": pos, "value": round(val, 2), "cost": dm, "steps": 0,
                         "ratio": round(val / (dm + 0.1), 3)})
    rows.sort(key=lambda x: -x["ratio"])
    json.dump(rows, open(os.path.join(OUT, "global_targets.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("targets", len(rows))
    for r in rows[:15]:
        print("%-6s map%-3d %-10s 值%.1f 代价%-4d 比%.2f" % (
            r["kind"], r["map"], r.get("name", ""), r["value"], r["cost"], r["ratio"]))


if __name__ == "__main__":
    main()
