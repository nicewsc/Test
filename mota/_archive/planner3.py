"""planner3: unified candidates; every executed action must consume its target."""
import heapq
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import plan as P
import rules

OUT = os.path.join(HERE, "out")
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
ARROW = {(1, 0): "→", (-1, 0): "←", (0, 1): "↓", (0, -1): "↑"}

VAL = {"红宝石": 3.0, "蓝宝石": 2.0, "生命上限": 1.5, "黄钥匙": 1.5, "蓝钥匙": 3.0}
FORBIDDEN = {"红", "绿"}
EXIT_BASE = 4.0


class World:
    def __init__(self, mid, hp, maxhp, atk, dfn, keys):
        self.mid = mid
        self.d = macro.load(mid)
        doors, door_color, mons, items, pots = macro.scan(self.d)
        self.pos = None
        for t in macro.GATES["transfers"]:
            if t["to"] == mid and t.get("to_at"):
                self.pos = tuple(t["to_at"])
                break
        self.doors = set(doors)
        self.door_color = door_color
        self.alive = dict(mons)
        self.items = dict(items)
        self.pots = dict(pots)
        self.hp, self.maxhp, self.atk, self.dfn = hp, maxhp, atk, dfn
        self.keys = dict(keys)
        self.frag = {"atk": 0, "dfn": 0}
        self.log = []
        self.steps = 0

    # ---------------- pathing ----------------
    def path(self, target, avoid=None):
        if self.pos == target:
            return [target], []
        best = {self.pos: 0.0}
        prev = {self.pos: None}
        pq = [(0.0, self.pos)]
        opened = {}
        while pq:
            cost, cur = heapq.heappop(pq)
            if cost > best.get(cur, 1e18):
                continue
            if cur == target:
                seq = []
                c = cur
                while c is not None:
                    seq.append(c)
                    c = prev[c]
                seq.reverse()
                return seq, list(opened)
            for dx, dy in DIRS:
                n = (cur[0] + dx, cur[1] + dy)
                if n in (avoid or ()):
                    continue
                if n in self.doors:
                    c = self.door_color[n]
                    if c in FORBIDDEN or self.keys.get(c, 0) < 1:
                        continue
                    opened[n] = c
                elif n != target and not P.passable(self.mid, self.d, *n):
                    continue
                w = 1.0
                if n in self.alive:
                    w += 1000.0 * max(0, rules.damage(self.alive[n], self.atk, self.dfn))
                if n in self.doors:
                    w += 500.0
                nc = cost + w
                if nc >= best.get(n, 1e18):
                    continue
                best[n] = nc
                prev[n] = cur
                heapq.heappush(pq, (nc, n))
        return None, None

    def path_damage(self, seq):
        dmg, seen = 0, set()
        for p in seq:
            if p in self.alive and p not in seen:
                seen.add(p)
                dmg += max(0, rules.damage(self.alive[p], self.atk, self.dfn))
        return dmg

    # ---------------- candidates ----------------
    def candidates(self):
        out = []
        for p, name in self.items.items():
            seq, opened = self.path(p, avoid=set(self.pots))
            if seq is None:
                seq, opened = self.path(p)
            if seq is None:
                continue
            dmg = self.path_damage(seq)
            base = name.split(":")[0]
            v = VAL.get(base, 1.0)
            if base in ("红宝石", "蓝宝石"):
                f = self.frag.get("atk" if base == "红宝石" else "dfn", 0)
                if f == 2:
                    v *= 2.5
                elif f == 1:
                    v *= 1.2
            out.append({"kind": "item", "pos": p, "name": name, "value": v,
                        "dmg": dmg, "cost": dmg, "seq": seq, "doors": opened})
        if self.hp < 0.5 * self.maxhp:
            for p, v in self.pots.items():
                seq, opened = self.path(p)
                if seq is None:
                    continue
                dmg = self.path_damage(seq)
                out.append({"kind": "pot", "pos": p, "name": "血瓶+%d" % v,
                            "value": 1.0, "dmg": dmg, "cost": dmg, "seq": seq,
                            "doors": opened})
        for dpos, color in self.door_color.items():
            if dpos not in self.doors or color in FORBIDDEN:
                continue
            if self.keys.get(color, 0) < 1:
                continue
            seq, opened = self.path(dpos)
            if seq is None:
                continue
            dmg = self.path_damage(seq)
            behind = self.behind_value(dpos)
            out.append({"kind": "door", "pos": dpos, "name": "开门(%s)" % color,
                        "value": behind, "dmg": dmg, "cost": dmg + 1.0, "seq": seq,
                        "doors": opened, "color": color})
        for c in out:
            c["ratio"] = c["value"] / (c["cost"] + 1.0)
            c["feasible"] = c["dmg"] < self.hp
        out.sort(key=lambda c: -c["ratio"])
        return out

    def behind_value(self, door):
        """Value of resources whose shortest path uses this door."""
        total = 0.0
        for p, name in self.items.items():
            seq, opened = self.path(p)
            if seq and door in opened:
                total += VAL.get(name.split(":")[0], 1.0)
        for p, v in self.pots.items():
            seq, opened = self.path(p)
            if seq and door in opened:
                total += 0.5
        return total

    def exit_pos(self):
        for t in macro.GATES["transfers"]:
            if t["from"] == self.mid and t.get("at"):
                return tuple(t["at"])
        return None

    # ---------------- execution ----------------
    def execute(self, cand):
        seq = cand["seq"]
        seg = ""
        for i in range(1, len(seq)):
            a, b = seq[i - 1], seq[i]
            seg += ARROW[(b[0] - a[0], b[1] - a[1])]
            if b in self.alive:
                self.hp = max(0, self.hp - max(0, rules.damage(self.alive.pop(b), self.atk, self.dfn)))
            if b in self.doors and b != cand["pos"]:
                c = self.door_color[b]
                self.keys[c] -= 1
                self.doors.discard(b)
            if b in self.pots and b != cand["pos"]:
                v = self.pots.pop(b)
                self.hp = min(self.maxhp, self.hp + v)
                self.log.append(("血瓶+%d" % v, b, seg, self.hp, self.maxhp,
                                 self.atk, self.dfn))
                seg = ""
        self.pos = seq[-1]
        self.steps += len(seq) - 1

        kind = cand["kind"]
        if kind == "item":
            name = self.items.pop(cand["pos"], None)
            if name is None:
                return False
            base = name.split(":")[0]
            try:
                cnt = int(name.split(":")[1])
            except Exception:
                cnt = 1
            if base == "生命上限":
                self.maxhp += cnt
                self.hp = min(self.maxhp, self.hp + cnt)
            elif base in ("红宝石", "蓝宝石"):
                k = "atk" if base == "红宝石" else "dfn"
                self.frag[k] += cnt
                while self.frag[k] >= 3:
                    self.frag[k] -= 3
                    self.atk += 1 if k == "atk" else 0
                    self.dfn += 1 if k == "dfn" else 0
            else:
                k = "黄" if base.startswith("黄") else "蓝"
                self.keys[k] += cnt
            label = name
        elif kind == "pot":
            v = self.pots.pop(cand["pos"], None)
            if v is None:
                return False
            self.hp = min(self.maxhp, self.hp + v)
            label = "血瓶+%d" % v
        elif kind == "door":
            c = self.door_color[cand["pos"]]
            if cand["pos"] not in self.doors:
                return False
            self.keys[c] -= 1
            self.doors.discard(cand["pos"])
            label = cand["name"]
        else:
            label = cand["name"]
        self.log.append((label, self.pos, seg, self.hp, self.maxhp, self.atk, self.dfn))
        return True

    def run(self, max_actions=120):
        for _ in range(max_actions):
            cands = [c for c in self.candidates() if c["feasible"]]
            if not cands:
                break
            if not self.execute(cands[0]):
                break
        ex = self.exit_pos()
        if ex:
            seq, opened = self.path(ex)
            if seq is not None:
                self.execute({"kind": "exit", "pos": ex, "name": "出口", "seq": seq,
                              "doors": opened})
        return self

    def leftovers(self):
        return {
            "items": [{"pos": list(p), "name": n} for p, n in self.items.items()],
            "pots": [{"pos": list(p), "value": v} for p, v in self.pots.items()],
            "monsters": [{"pos": list(p), "eid": e,
                          "damage_now": rules.damage(e, self.atk, self.dfn)}
                         for p, e in self.alive.items()],
            "doors": [{"pos": list(p), "color": self.door_color[p]} for p in self.doors],
        }


def main():
    mid = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    w = World(mid, 200, 200, 2, 1, {"黄": 5, "蓝": 1, "红": 0, "绿": 0})
    w.run()
    for e in w.log:
        print("%-16s %-8s %-24s HP %d/%d 攻%d 防%d" % (e[0], e[1], e[2], e[3], e[4], e[5], e[6]))
    print("steps", w.steps, "hp", w.hp, "/", w.maxhp, "atk", w.atk, "dfn", w.dfn,
          "left", len(w.items), len(w.pots), len(w.alive), len(w.doors))


if __name__ == "__main__":
    main()
