"""Attempt a full-story plan: walk the derived unlock chain and plan every map."""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan as P
import rules

OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))


def load(mid):
    p = os.path.join(MAPS, "%03d.json" % mid)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def ungated(pg):
    c = pg.get("cond") or {}
    return not (c.get("switch1_valid") or c.get("switch2_valid") or c.get("variable_valid"))


def transitions(mid):
    d = load(mid)
    if not d:
        return []
    res = []
    for e in d["events"].values():
        for pg in e["pages"]:
            if not ungated(pg):
                continue
            for c in pg["commands"]:
                p = c.get("params") or []
                if c["code"] == 201 and len(p) > 3 and isinstance(p[1], int) and p[1]:
                    res.append(((e["x"], e["y"]), p[1], (p[2], p[3])))
    return res


def main():
    gates = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
    setters = {int(k): v for k, v in gates["setters"].items()}
    edges = {}
    for t in gates["transfers"]:
        edges.setdefault(t["from"], []).append(t)
    names = {}
    for fn in os.listdir(MAPS):
        d = json.load(open(os.path.join(MAPS, fn), encoding="utf-8"))
        names[d["id"]] = d["name"]

    on = set()
    reach = [7]
    seen = {7}
    q = deque([7])
    order = []
    for _ in range(400):
        changed = False
        while q:
            m = q.popleft()
            order.append(m)
            for t in edges.get(m, []):
                need = set(t["need"]["switches"])
                if t["need"]["variables"]:
                    continue
                if need <= on and t["to"] not in seen:
                    seen.add(t["to"])
                    reach.append(t["to"])
                    q.append(t["to"])
                    changed = True
        for sw, lst in setters.items():
            if sw in on:
                continue
            for s in lst:
                if s.get("map") in seen:
                    on.add(sw)
                    changed = True
                    break
        if not changed:
            break

    st = dict(atk=2, dfn=1, hp=200, maxhp=200, sp=100, maxsp=100, keys=5)
    total = 0
    planned = 0
    skipped = 0
    cur_global = None
    detail = []
    prev_map = None
    prev_dst = None
    for mid in order:
        d = load(mid)
        if not d:
            continue
        tr = transitions(mid)
        entry = prev_dst if prev_dst and P.passable(mid, d, *prev_dst) else None
        if entry is None:
            for y in range(d["h"]):
                for x in range(d["w"]):
                    if P.passable(mid, d, x, y):
                        entry = (x, y)
                        break
                if entry:
                    break
        if entry is None:
            skipped += 1
            continue
        nxt = next((t for t in tr if t[1] != mid), None)
        doors = {(e["x"], e["y"]) for e in d["events"].values() if "门" in e["name"]}
        items, mons = [], []
        for e in d["events"].values():
            n = e["name"]
            pos = (e["x"], e["y"])
            if n.startswith(("生命上限", "红宝石", "蓝宝石", "黄钥匙", "蓝钥匙")):
                items.append((n, pos))
            elif n.startswith("怪物"):
                try:
                    mons.append((int(n[2:5]), pos))
                except ValueError:
                    pass
        cur = entry
        steps = 0
        while items:
            items.sort(key=lambda it: len(P.path(mid, d, doors, cur, it[1]) or "x" * 999))
            name, pos = items.pop(0)
            ar = P.path(mid, d, doors, cur, pos)
            if ar is None:
                continue
            steps += len(ar)
            cur = pos
            kind = name.split(":")[0]
            try:
                val = int(name.split(":")[1])
            except Exception:
                val = 1
            if kind in ("红宝石", "蓝宝石"):
                k = "atk" if kind == "红宝石" else "dfn"
                st[k] += val if val >= 3 else 0
                if val < 3:
                    st.setdefault("frag_" + k, 0)
                    st["frag_" + k] += val
                    while st["frag_" + k] >= 3:
                        st["frag_" + k] -= 3
                        st[k] += 1
            elif kind == "生命上限":
                st["maxhp"] += val
                st["hp"] = min(st["maxhp"], st["hp"] + val)
        for eid, pos in sorted(mons, key=lambda it: rules.damage(it[0], st["atk"], st["dfn"])):
            dm = rules.damage(eid, st["atk"], st["dfn"])
            if dm > 0.3 * st["maxhp"] or st["hp"] - dm < 0.25 * st["maxhp"]:
                continue
            ar = P.path(mid, d, doors, cur, pos)
            if ar is None:
                continue
            steps += len(ar)
            st["hp"] = min(st["maxhp"], st["hp"] - dm)
            cur = pos
        if nxt:
            ar = P.path(mid, d, doors, cur, nxt[0])
            if ar:
                steps += len(ar)
                cur = nxt[0]
                prev_dst = nxt[2]
            else:
                prev_dst = None
        total += steps
        planned += 1
        detail.append((mid, d["name"], steps, st["hp"], st["maxhp"], st["atk"], st["dfn"]))
    print("maps in order:", len(order), "planned:", planned, "skipped:", skipped)
    print("total steps:", total)
    print("final", {k: st[k] for k in ("atk", "dfn", "hp", "maxhp")})
    print("last 5:", detail[-5:])
    import io
    lines = ["# 全流程规划（自动）", "", "| 图 | 名称 | 步数 | 结束HP | 攻 | 防 |", "|---|---|---|---|---|---|"]
    for mid, name, steps, hp, mhp, atk, dfn in detail:
        lines.append("| %d | %s | %d | %d/%d | %d | %d |" % (mid, name, steps, hp, mhp, atk, dfn))
    open(os.path.join(OUT, "full_plan.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("written out/full_plan.md")


if __name__ == "__main__":
    main()
