# -*- coding: utf-8 -*-
"""跨图扫：用事件解释器扫 634 张地图的事件。

输出（stdout + mota/panel/out/event_scan.json）:
  * 命令 code 覆盖：handled / ignored / unknown
  * 传送边（201）数量、与 gates.json 对照
  * 跨图可达性：从图 1 出发（ جميع 边 / 只无条件边）
"""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import Counter, defaultdict, deque

from ..event_interp import (Env, HANDLED_CODES, IGNORED_CODES,
                            page_cond_ok, active_page, walk)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, "mota", "panel", "out")
MAPS = os.path.join(OUT, "maps")


def load_maps():
    out = {}
    for f in glob.glob(os.path.join(MAPS, "*.json")):
        mid = int(os.path.basename(f)[:-5])
        out[mid] = json.load(open(f, encoding="utf-8"))
    return out


def scan(maps=None):
    maps = maps if maps is not None else load_maps()
    codes = Counter()
    unknown = Counter()
    trans = []          # (from_map, event_id, to_map)
    tvar = []           # 变量目的地 201
    has_cond = 0
    for mid, j in maps.items():
        for evid, ev in (j.get("events") or {}).items():
            for pg in (ev.get("pages") or []):
                cmds = pg.get("commands") or []
                for c in cmds:
                    codes[c.get("code")] += 1
                if not any(c.get("code") == 201 for c in cmds):
                    continue
                # 用空格 Env 走（未知条件两支都走 → 全部潜在传送都收）
                env = Env()
                unc = []
                unk = []
                effs = walk(cmds, env, mid, evid, uncertain=unc, unknown=unk, symbolic=True)
                for u in unk:
                    unknown[u] += 1
                for e in effs:
                    if e.get("kind") == "transfer":
                        trans.append((mid, evid, e["map"], e["x"], e["y"]))
                    elif e.get("kind") == "transfer_var":
                        tvar.append((mid, evid, e.get("map_var")))
                        cond = pg.get("cond") or {}
                        if (cond.get("switch1_valid") or cond.get("switch2_valid")
                                or cond.get("variable_valid")
                                or cond.get("self_switch_valid") or unc):
                            has_cond += 1
    return {"codes": codes, "unknown": unknown, "transfers": trans,
            "transfers_cond": has_cond, "maps": len(maps),
            "transfer_var": tvar}


def reach(edges, start=1, allmaps=None):
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
    seen = set()
    q = deque([start])
    while q:
        m = q.popleft()
        if m in seen:
            continue
        seen.add(m)
        for x in adj.get(m, ()):
            if x not in seen:
                q.append(x)
    if allmaps is None:
        return seen
    return seen & set(allmaps)


def main(argv=None):
    maps = load_maps()
    allmaps = set(maps)
    res = scan(maps)
    codes = res["codes"]
    known = set(HANDLED_CODES) | set(IGNORED_CODES)
    unk_codes = {c: n for c, n in codes.items() if c not in known}

    print("地图 %d 张" % len(maps))
    print("命令 code: %d 种 / %d 条" % (len(codes), sum(codes.values())))
    print("  handled: %s" % sorted(c for c in codes if c in HANDLED_CODES))
    print("  ignored: %d 种" % len([c for c in codes if c in IGNORED_CODES]))
    print("  unknown: %s" % unk_codes)
    print("  walk 未知: %s" % res["unknown"].most_common(10))

    tr = res["transfers"]
    print("传送 201: %d 条（直接 %d + 变量目的地 %d，带条件 %d）" % (len(tr) + len(res["transfer_var"]), len(tr), len(res["transfer_var"]), res["transfers_cond"]))
    # 和 gates.json 对照
    try:
        g = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
        gs = {(t["from"], t["to"]) for t in g["transfers"]}
        ls = {(a, c) for a, _, c, _, _ in tr}
        print("  与 gates.json 比: gates %d / 本次 %d / gates-本次 %d / 本次-gates %d"
              % (len(gs), len(ls), len(gs - ls), len(ls - gs)))
    except Exception as exc:                                # noqa: BLE001
        print("  gates.json 对照失败:", exc)

    r_all = reach({(a, c) for a, _, c, _, _ in tr}, 1, allmaps)
    print("从图 1 全边走: 可达 %d / %d（未达 %d）" % (len(r_all), len(allmaps), len(allmaps) - len(r_all)))
    un = sorted(allmaps - r_all)
    print("  未达:", un[:40])

    out = {
        "maps": len(maps),
        "codes": dict(codes),
        "unknown_codes": unk_codes,
        "transfers": len(tr),
        "transfer_var": len(res["transfer_var"]),
        "transfers_cond": res["transfers_cond"],
        "reachable_all_edges": len(r_all),
        "unreachable": un,
    }
    p = os.path.join(OUT, "event_scan.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    print("wrote", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
