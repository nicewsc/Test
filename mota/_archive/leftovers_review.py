"""Review leftovers: short route + cost for every remaining target."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan as P
import route2
import rules

OUT = os.path.join(HERE, "out")
LO = os.path.join(OUT, "leftovers")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
GATES = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))


def entry_of(mid):
    for t in GATES["transfers"]:
        if t["to"] == mid and t.get("to_at"):
            return tuple(t["to_at"])
    return None


def map_events(mid):
    d = json.load(open(os.path.join(OUT, "maps", "%03d.json" % mid), encoding="utf-8"))
    doors = {(e["x"], e["y"]) for e in d["events"].values() if ("门" in e["name"]) and ("机关" not in e["name"])}
    mons, pots = {}, {}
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
    return d, doors, mons, pots


def arrows_between(a, b):
    for _k, (dx, dy, arr) in route2.DIRS.items():
        if (a[0] + dx, a[1] + dy) == b:
            return arr
    return ""


def main(atk=4, dfn=2):
    lines = ["# 遗留资源回顾", "",
             "> 当前属性：攻%d / 防%d；每条给出「从本图入口出发的短路线 + 路费」" % (atk, dfn), ""]
    files = sorted(f for f in os.listdir(LO) if f.endswith(".json")) if os.path.isdir(LO) else []
    total = 0
    for fn in files:
        mid = int(fn[3:6])
        rec = json.load(open(os.path.join(LO, fn), encoding="utf-8"))
        d, doors, mons, pots = map_events(mid)
        alive = {p: rules.damage(e, atk, dfn) for p, e in mons.items()}
        entry = entry_of(mid)
        if not entry or not P.passable(mid, d, *entry):
            continue
        lines.append("## 图%d %s" % (mid, rec.get("name", "")))
        for item in rec["left"]:
            pos = tuple(item["pos"])
            best = None
            for g in (pos,):
                r = route2.route(mid, d, entry, g, doors, alive)
                if r is None:
                    r = route2.route(mid, d, entry, g, set(), alive)
                    if r is not None:
                        r = (r[0], r[1], r[2])
                if r:
                    cost = sum(max(0, alive.get(p, 0)) for p in r[2])
                    best = (r, cost)
                    break
            if not best:
                lines.append("- %-14s (%s)  无路（需开门或绕行）" % (item.get("name"), pos))
                continue
            r, cost = best
            seg = ""
            prev = entry
            path = ""
            for t in r[1]:
                path += arrows_between(prev, t)
                prev = t
            fights = [str(DB["Enemies"][mons[p]].get("name")).split(":")[0] for p in r[2] if p in mons]
            lines.append("- %-14s (%s)  路费 %-4d 步数 %-3d %s%s" % (
                item.get("name"), pos, cost, len(r[0]),
                path, ("  途经：" + "/".join(fights)) if fights else ""))
            total += 1
        lines.append("")
    lines.append("共 %d 条遗留" % total)
    md = "\n".join(lines)
    open(os.path.join(OUT, "leftovers_review.md"), "w", encoding="utf-8").write(md)
    print(md[:1200])


if __name__ == "__main__":
    main()
