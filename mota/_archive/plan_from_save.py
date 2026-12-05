"""Plan the current map starting from the real save state."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan as P
import rules
import save2

OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")


def load(mid):
    return json.load(open(os.path.join(MAPS, "%03d.json" % mid), encoding="utf-8"))


def main():
    save = sys.argv[1] if len(sys.argv) > 1 else None
    if not save:
        import glob
        files = sorted(glob.glob(r"C:\Users\wsc\Desktop\永不复苏2.0正式版\AutoSave\*.rxdata"),
                       key=os.path.getmtime)
        save = files[-1]
    st = save2.parse(save)
    mid = st["map_id"]
    a = st["actor"] or {}
    atk = (a.get("str") or 2)
    dfn = (a.get("dex") or 1)
    hp = a.get("hp") or 100
    maxhp = a.get("maxhp") or 200
    gold = st["gold"] or 0
    cur = st["pos"]
    print("save", os.path.basename(save), "map", mid, "pos", cur,
          "hp", hp, "/", maxhp, "atk", atk, "def", dfn, "gold", gold)
    d = load(mid)
    doors = {(e["x"], e["y"]) for e in d["events"].values() if "门" in e["name"]}
    items, mons, pots = [], [], []
    for e in d["events"].values():
        n = e["name"]
        pos = (e["x"], e["y"])
        if n.startswith(("生命上限", "红宝石", "蓝宝石", "黄钥匙", "蓝钥匙")):
            items.append((n, pos))
        elif n.startswith("血瓶"):
            try:
                pv = int(n.split(":")[1])
            except Exception:
                pv = 50
            pots.append((pv, pos))
        elif n.startswith("怪物"):
            try:
                mons.append((int(n[2:5]), pos))
            except ValueError:
                pass
    steps = 0
    while items:
        items.sort(key=lambda it: len(P.path(mid, d, doors, cur, it[1]) or "x" * 999))
        name, pos = items.pop(0)
        ar = P.path(mid, d, doors, cur, pos)
        if ar is None:
            print("  !! unreachable", name, pos)
            continue
        print("  %-12s %-8s %s" % (name, pos, ar))
        steps += len(ar)
        cur = pos
        if name.startswith("生命上限"):
            try:
                v = int(name.split(":")[1])
            except Exception:
                v = 20
            maxhp += v
            hp = min(maxhp, hp + v)
    while hp < 0.5 * maxhp and pots:
        pots.sort(key=lambda it: len(P.path(mid, d, doors, cur, it[1]) or "x" * 999))
        pv, pos = pots.pop(0)
        ar = P.path(mid, d, doors, cur, pos)
        if ar is None:
            continue
        print("  %-12s %-8s %s" % ("血瓶+%d" % pv, pos, ar))
        steps += len(ar)
        hp = min(maxhp, hp + pv)
        cur = pos
    mons.sort(key=lambda it: rules.damage(it[0], atk, dfn))
    for eid, pos in mons:
        dm = rules.damage(eid, atk, dfn)
        if dm > 0.25 * maxhp or hp - dm < 0.3 * maxhp:
            continue
        ar = P.path(mid, d, doors, cur, pos)
        if ar is None:
            continue
        print("  %-12s %-8s %s" % ("怪%03d(-%d)" % (eid, dm), pos, ar))
        steps += len(ar)
        hp -= dm
        cur = pos
    print("steps", steps, "hp", hp, "/", maxhp)


if __name__ == "__main__":
    main()
