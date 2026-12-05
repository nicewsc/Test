"""Global scheduler v2: doors, keys, monsters, cross-map travel."""
import heapq
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import plan as P
import rules

OUT = os.path.join(HERE, "out")
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
ARROW = {(1, 0): "→", (-1, 0): "←", (0, 1): "↓", (0, -1): "↑"}
VALUE = {"红宝石": 3.0, "蓝宝石": 2.0, "生命上限": 1.5, "黄钥匙": 1.5, "蓝钥匙": 3.0}


class MapState:
    def __init__(self, mid):
        self.mid = mid
        self.d = macro.load(mid)
        self.doors, self.door_color, self.mons, self.items, self.pots = macro.scan(self.d)
        self.entry = None
        for t in macro.GATES["transfers"]:
            if t["to"] == mid and t.get("to_at"):
                self.entry = tuple(t["to_at"])
                break
        self.pos = self.entry
        self.doors = set(self.doors)
        self.alive = dict(self.mons)
        self.items = dict(self.items)
        self.pots = dict(self.pots)

    def bfs(self, target, keys, allow_doors=True):
        """Cost-aware search: monster damage + small step penalty."""
        start = self.pos
        if start == target:
            return [start], []
        prev = {start: None}
        best = {start: 0.0}
        pq = [(0.0, start)]
        used = {}
        while pq:
            ccur, cur = heapq.heappop(pq)
            if ccur > best.get(cur, 1e18):
                continue
            for dx, dy in DIRS:
                n = (cur[0] + dx, cur[1] + dy)
                if n in prev and best.get(n, 1e18) <= ccur + 0.1:
                    continue
                if n in self.pots and n != target and st["hp"] >= 0.5 * st["maxhp"]:
                    continue
                if n in self.doors:
                    if not allow_doors:
                        continue
                    c = self.door_color[n]
                    if keys.get(c, 0) < 1:
                        continue
                elif n != target and not P.passable(self.mid, self.d, *n):
                    continue
                w = 1.0
                if n in self.alive:
                    w += 1000.0 * max(0, rules.damage(self.alive[n], st["atk"], st["dfn"]))
                nd = ccur + w
                if nd >= best.get(n, 1e18):
                    continue
                best[n] = nd
                prev[n] = cur
                if n in self.pots and n != target and st["hp"] >= 0.5 * st["maxhp"]:
                    continue
                if n in self.doors:
                    used[n] = self.door_color[n]
                heapq.heappush(pq, (nd, n))
                if n == target:
                    seq = []
                    cur2 = n
                    while cur2 is not None:
                        seq.append(cur2)
                        cur2 = prev[cur2]
                    seq.reverse()
                    return seq, list(used)
        return None, None

    def cost(self, seq):
        c = 0
        hit = set()
        for t in seq:
            if t in self.alive and t not in hit:
                hit.add(t)
                c += max(0, rules.damage(self.alive[t], st["atk"], st["dfn"]))
        return c

    def candidates(self, st):
        out = []
        for p, name in self.items.items():
            seq, doors = self.bfs(p, st["keys"])
            if not seq:
                continue
            c = self.cost(seq)
            base = name.split(":")[0]
            val = VALUE.get(base, 1.0)
            if base in ("红宝石", "蓝宝石"):
                k = "atk" if base == "红宝石" else "dfn"
                if st["frag"].get(k, 0) == 2:
                    val *= 2.5  # 这一颗能凑成 3 颗，优先级提高
            if c >= st["hp"] - 1:
                continue
            out.append((val / (c + 1), p, name, "item", seq, doors, c))
        for p, v in self.pots.items():
            if st["hp"] > 0.45 * st["maxhp"]:
                continue
            seq, doors = self.bfs(p, st["keys"])
            if not seq:
                continue
            c = self.cost(seq)
            if c >= st["hp"] - 1:
                continue
            out.append((1.5 / (c + 1), p, "血瓶+%d" % v, "pot", seq, doors, c))
        out.sort(key=lambda x: (-x[0], x[6], len(x[4])))
        return out


st = {"hp": 200, "maxhp": 200, "atk": 2, "dfn": 1,
      "keys": {"黄": 5, "蓝": 1, "红": 0, "绿": 0}, "frag": {"atk": 0, "dfn": 0}}


def apply_path(ms, seq, doors):
    ar = ""
    for a, b in zip(seq[:-1], seq[1:]):
        ar += ARROW[(b[0] - a[0], b[1] - a[1])]
    kills = []
    pickups = []
    for dpos in doors:
        c = ms.door_color[dpos]
        st["keys"][c] -= 1
        ms.doors.discard(dpos)
    pos = ms.pos
    for t in seq[1:]:
        if t in ms.alive:
            eid = ms.alive.pop(t)
            dmg = max(0, rules.damage(eid, st["atk"], st["dfn"]))
            st["hp"] = max(0, st["hp"] - dmg)
            kills.append((str(macro.DB["Enemies"][eid].get("name")).split(":")[0], dmg))
        if t in ms.pots:
            v = ms.pots.pop(t)
            st["hp"] = min(st["maxhp"], st["hp"] + v)
            pickups.append({"pos": t, "label": "血瓶+%d" % v, "hp": st["hp"],
                            "maxhp": st["maxhp"]})
        if t in ms.items:
            name = ms.items.pop(t)
            base = name.split(":")[0]
            try:
                cnt = int(name.split(":")[1])
            except Exception:
                cnt = 1
            if base == "生命上限":
                st["maxhp"] += cnt
                st["hp"] = min(st["maxhp"], st["hp"] + cnt)
            elif base in ("红宝石", "蓝宝石"):
                k = "atk" if base == "红宝石" else "dfn"
                st["frag"][k] += cnt
                while st["frag"][k] >= 3:
                    st["frag"][k] -= 3
                    st[k] += 1
            else:
                k = "黄" if base.startswith("黄") else "蓝"
                st["keys"][k] += cnt
        pos = t
    ms.pos = pos
    return ar, kills, pickups


def main():
    maps = [7, 9, 10]
    views = {m: MapState(m) for m in maps}
    log = []
    cur_map = 7
    for _ in range(80):
        best = None
        for m, ms in views.items():
            if m != cur_map:
                gate_ok = False
                cur_v = views[cur_map]
                for t in macro.GATES["transfers"]:
                    if t["from"] == cur_map and t["to"] == m and t.get("at"):
                        seq_t, _d = cur_v.bfs(tuple(t["at"]), st["keys"])
                        if seq_t:
                            gate_ok = True
                        break
                if not gate_ok:
                    continue
            for cand in ms.candidates(st)[:1]:
                if best is None or cand[0] > best[0][0]:
                    best = (cand, m)
        if not best:
            break
        cand, m = best
        ms = views[m]
        if m != cur_map:
            cur = views[cur_map]
            gate = None
            for t in macro.GATES["transfers"]:
                if t["from"] == cur_map and t["to"] == m and t.get("at"):
                    gate = t
                    break
            if gate is not None:
                gp = tuple(gate["at"])
                seq, _d = cur.bfs(gp, st["keys"])
                if seq:
                    ar_t, kills_t, pk_t = apply_path(cur, seq, _d)
                    for pk in pk_t:
                        log.append({"map": cur_map, "label": pk["label"], "pos": pk["pos"],
                                    "cost": 0, "ar": "", "kills": [], "hp": pk["hp"],
                                    "maxhp": pk["maxhp"], "atk": st["atk"], "dfn": st["dfn"]})
                    log.append({"map": cur_map, "label": "前往图%d" % m, "pos": gp,
                                "cost": 0, "ar": ar_t, "kills": kills_t,
                                "hp": st["hp"], "maxhp": st["maxhp"],
                                "atk": st["atk"], "dfn": st["dfn"]})
                ms.pos = tuple(gate.get("to_at") or ms.pos)
            cur_map = m
        ar, kills, pickups = apply_path(ms, cand[4], cand[5])
        for pk in pickups:
            if pk["pos"] == cand[1]:
                continue
            log.append({"map": m, "label": pk["label"], "pos": pk["pos"],
                        "cost": 0, "ar": "", "kills": [], "hp": pk["hp"],
                        "maxhp": pk["maxhp"], "atk": st["atk"], "dfn": st["dfn"]})
        log.append({"map": m, "label": cand[2], "pos": cand[1], "cost": cand[6],
                    "ar": ar, "kills": kills,
                    "hp": st["hp"], "maxhp": st["maxhp"], "atk": st["atk"],
                    "dfn": st["dfn"]})
    for e in log:
        print("图%-3d %-12s %-8s 路费%-4d HP %d/%d 攻%d 防%d" % (
            e["map"], e["label"], e["pos"], e["cost"], e["hp"], e["maxhp"], e["atk"], e["dfn"]))
    json.dump(log, open(os.path.join(OUT, "scheduler_log.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("targets", len(log), "final", st)


if __name__ == "__main__":
    main()
