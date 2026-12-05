"""Compute story progression: which switches unlock which maps, in order."""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")


def main():
    gates = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
    names = {}
    for fn in os.listdir(MAPS):
        d = json.load(open(os.path.join(MAPS, fn), encoding="utf-8"))
        names[d["id"]] = d["name"]

    edges = {}
    for t in gates["transfers"]:
        edges.setdefault(t["from"], []).append(t)
    setters = {}
    for sw, lst in gates["setters"].items():
        setters[int(sw)] = lst

    ont = set()          # switches on
    reach = {7}
    queue = deque([7])
    log = []
    for _ in range(200):
        changed = False
        # traverse ungated / satisfied transfers
        while queue:
            m = queue.popleft()
            for t in edges.get(m, []):
                need = set(t["need"]["switches"])
                var = t["need"]["variables"]
                if var:
                    continue
                if need <= ont and t["to"] not in reach:
                    reach.add(t["to"])
                    queue.append(t["to"])
                    log.append(("map", t["to"], names.get(t["to"], ""), m))
                    changed = True
        # try to fire switch setters whose map is reachable
        for sw, lst in setters.items():
            if sw in ont:
                continue
            for s in lst:
                if s.get("map") in reach:
                    ont.add(sw)
                    log.append(("switch", sw, s.get("event"), s.get("map")))
                    changed = True
                    break
        if not changed:
            break

    print("reachable maps:", len(reach))
    print("switches on:", len(ont))
    for kind, a, b, c in log[:40]:
        if kind == "map":
            print("  解锁地图 %-4d %-14s (来自图 %s)" % (a, b, c))
        else:
            print("  开关 %-4d ON  ← 图 %s / %s" % (a, c, b))


if __name__ == "__main__":
    main()
