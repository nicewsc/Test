"""Fit per-monster damage coefficients from the measured table."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import rules

DB = macro.DB
OUT = os.path.join(HERE, "out", "damage_fit.json")


def base(eid, patk, pdef):
    e = DB["Enemies"][eid] or {}
    edef = e.get("pdef") or 0
    ehp = e.get("maxhp") or 1
    eatk = e.get("atk") or 0
    per_hit = max(patk - edef, 0)
    if per_hit <= 0:
        return 0.0, 0.0
    rounds = math.ceil(ehp / per_hit)
    return rounds * max(eatk - pdef, 0), rounds


def fit(points):
    """points: list of ((eid, atk, def), damage). Solve damage = A*per + B*rounds."""
    per_sum = 0.0
    rnd_sum = 0.0
    pp = pr = rr = py = ry = 0.0
    n = 0
    for (eid, atk, dfn), dmg in points:
        per, rnd = base(eid, atk, dfn)
        if per == 0 and rnd == 0:
            continue
        pp += per * per
        pr += per * rnd
        rr += rnd * rnd
        py += per * dmg
        ry += rnd * dmg
        n += 1
    det = pp * rr - pr * pr
    if n < 2 or abs(det) < 1e-9:
        if pp > 1e-9:
            a = py / pp
            return a, 0.0, n
        return None, None, n
    a = (py * rr - ry * pr) / det
    b = (ry * pp - py * pr) / det
    return a, b, n


def main():
    groups = {}
    for (eid, atk, dfn), dmg in rules.MEASURED.items():
        groups.setdefault(eid, []).append(((eid, atk, dfn), dmg))
    res = {}
    for eid, pts in groups.items():
        a, b, n = fit(pts)
        if a is None:
            continue
        errs = []
        for (e2, atk, dfn), dmg in pts:
            per, rnd = base(e2, atk, dfn)
            pred = a * per + b * rnd
            errs.append(round(pred - dmg, 1))
        name = str((DB["Enemies"][eid] or {}).get("name") or eid).split(":")[0]
        res[str(eid)] = {"name": name, "k": round(a, 4), "c": round(b, 4), "n": n,
                         "err": errs,
                         "pts": [[atk, dfn, dmg] for (_, atk, dfn), dmg in pts]}
        print("%-8s n=%d k=%.3f c=%+.2f err=%s" % (name, n, a, b, errs))
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", OUT)


if __name__ == "__main__":
    main()
