"""Clean planner: one state machine, one potion rule, per-map routes."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan as P
import route2
import rules

OUT = os.path.join(HERE, "out")
ROUTES = os.path.join(OUT, "routes")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
GATES = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
ARROW = {(1, 0): "→", (-1, 0): "←", (0, 1): "↓", (0, -1): "↑"}
VALUE = {"红宝石": 3.0, "蓝宝石": 2.0, "生命上限": 1.5, "黄钥匙": 1.5, "蓝钥匙": 3.0}
DRINK_BELOW = 0.55  # drink when below this share of max HP


class MapPlanner:
    def __init__(self, mid, hp, maxhp, atk, dfn, keys):
        self.mid = mid
        self.d = json.load(open(os.path.join(OUT, "maps", "%03d.json" % mid), encoding="utf-8"))
        self.hp, self.maxhp, self.atk, self.dfn = hp, maxhp, atk, dfn
        self.keys = dict(keys)
        self.frag = {"atk": 0, "dfn": 0}
        self.exp = 0
        self.gold = 0
        self.doors, self.door_color = set(), {}
        self.mons, self.items, self.pots = {}, {}, {}
        for e in self.d["events"].values():
            n, pos = e["name"], (e["x"], e["y"])
            for k, c in (("黄门", "黄"), ("蓝门", "蓝"), ("红门", "红"), ("绿门", "绿")):
                if n.startswith(k):
                    self.doors.add(pos)
                    self.door_color[pos] = c
            if n.startswith("怪物"):
                try:
                    self.mons[pos] = int(n[2:5])
                except ValueError:
                    pass
            elif n.startswith("血瓶"):
                try:
                    self.pots[pos] = int(n.split(":")[1])
                except Exception:
                    self.pots[pos] = 50
            elif n.startswith(("红宝石", "蓝宝石", "生命上限", "黄钥匙", "蓝钥匙")):
                self.items[pos] = n
        self.alive = {p: rules.damage(e, atk, dfn) for p, e in self.mons.items()}
        self.pos = None
        self.log = []
        self.steps = 0

    # ---------- single potion rule ----------
    def take_potion(self, pos):
        if pos not in self.pots:
            return None
        amount = self.pots[pos]
        if self.hp >= self.maxhp:
            return None
        if self.hp + amount > self.maxhp and self.hp > DRINK_BELOW * self.maxhp:
            return None
        before = self.hp
        del self.pots[pos]
        self.hp = min(self.maxhp, self.hp + amount)
        return amount, before, self.hp

    # ---------- routing ----------
    def route_to(self, target, allow_open=True):
        if not P.passable(self.mid, self.d, *target):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (target[0] + dx, target[1] + dy)
                if P.passable(self.mid, self.d, *n) and n not in self.doors:
                    target = n
                    break
        doors = self.doors - ({target} if target in self.doors else set())
        r = route2.route(self.mid, self.d, self.pos, target, doors, self.alive)
        opened = []
        if r is None and allow_open:
            r = route2.route(self.mid, self.d, self.pos, target, set(), self.alive)
            if r is None:
                return None
            need = {}
            for t in r[1]:
                if t in self.doors:
                    c = self.door_color[t]
                    need[c] = need.get(c, 0) + 1
            if any(self.keys.get(c, 0) < n for c, n in need.items()):
                return None
            opened = [t for t in r[1] if t in self.doors]
        return r, opened

    def cost_of(self, r):
        return sum(max(0, self.alive.get(p, 0)) for p in r[2])

    def min_hp_on(self, r):
        h = self.hp
        low = h
        for t in r[1]:
            if t in self.alive:
                h -= max(0, self.alive[t])
                low = min(low, h)
        return low

    def execute(self, target, kind, label, allow_open=True):
        res = self.route_to(target, allow_open=allow_open)
        if not res:
            return False
        r, opened = res
        seg = ""
        prev = self.pos
        before = self.hp
        for t in r[1]:
            seg += ARROW.get((t[0] - prev[0], t[1] - prev[1]), "")
            if t in self.doors:
                c = self.door_color[t]
                if self.keys.get(c, 0) <= 0:
                    return False
                self.keys[c] -= 1
                self.doors.discard(t)
                self.log.append(("开门(%s) 余%d" % (c, self.keys[c]), t, seg, self.hp, self.maxhp))
                seg = ""
            elif t in self.alive and t != target:
                dm = self.alive.pop(t)
                b = self.hp
                self.hp = max(0, self.hp - dm)
                self.exp += DB["Enemies"][self.mons[t]].get("exp") or 0
                self.gold += DB["Enemies"][self.mons[t]].get("gold") or 0
                nm = str(DB["Enemies"][self.mons[t]].get("name")).split(":")[0]
                self.log.append(("战斗 %s %s" % (nm, "-%d" % dm if dm >= 0 else "+%d" % -dm),
                                 t, seg, b, self.hp, self.maxhp))
                seg = ""
            elif t in self.pots and t != target:
                got = self.take_potion(t)
                if got:
                    a, b, _ = got
                    self.log.append(("血瓶+%d" % a, t, seg, b, self.hp, self.maxhp))
                    seg = ""
            prev = t
        self.steps += len(r[1])
        self.pos = target
        if self.hp <= 0:
            return False
        if kind == "mon":
            dm = self.alive.pop(target, 0)
            b = self.hp
            self.hp = max(0, self.hp - dm)
            eid = self.mons[target]
            self.exp += DB["Enemies"][eid].get("exp") or 0
            self.gold += DB["Enemies"][eid].get("gold") or 0
            self.log.append((label + (" -%d" % dm if dm >= 0 else " +%d" % -dm), target, seg, b, self.hp, self.maxhp))
        elif kind == "pot":
            got = self.take_potion(target)
            if not got:
                self.log.append((label + "(未喝)", target, seg, self.hp, self.hp, self.maxhp))
            else:
                a, b, _ = got
                self.log.append(("血瓶+%d" % a, target, seg, b, self.hp, self.maxhp))
        elif kind == "item":
            name = self.items.pop(target, label)
            base = name.split(":")[0]
            try:
                cnt = int(name.split(":")[1])
            except Exception:
                cnt = 1
            b = self.hp
            if base == "生命上限":
                self.maxhp += cnt
                self.hp = min(self.maxhp, self.hp + cnt)
            elif base in ("红宝石", "蓝宝石"):
                k = "atk" if base == "红宝石" else "dfn"
                self.frag[k] += cnt
                while self.frag[k] >= 3:
                    self.frag[k] -= 3
                    if k == "atk":
                        self.atk += 1
                    else:
                        self.dfn += 1
                    self.alive = {p: rules.damage(e, self.atk, self.dfn)
                                  for p, e in self.mons.items() if p in self.alive}
            else:
                k = "黄" if base.startswith("黄") else "蓝"
                self.keys[k] = self.keys.get(k, 0) + cnt
            self.log.append((name, target, seg, b, self.hp, self.maxhp))
        elif kind == "exit":
            self.log.append((label, target, seg, self.hp, self.hp, self.maxhp))
        return self.hp > 0

    def run(self, exit_pos, stopatk=99, stopdef=99, maxfight=120):
        for _ in range(300):
            stopping = self.atk >= stopatk and self.dfn >= stopdef
            cands = []
            if not stopping:
                for p, n in list(self.items.items()):
                    res = self.route_to(p)
                    if not res:
                        continue
                    cost = self.cost_of(res[0])
                    if any(self.alive.get(q, 0) > maxfight for q in res[0][2]):
                        continue
                    if self.min_hp_on(res[0]) < 0.20 * self.maxhp:
                        continue
                    val = VALUE.get(n.split(":")[0], 1.0)
                    cands.append((val / (cost + 0.1), p, "item", n))
            for p, v in list(self.pots.items()):
                if self.hp > DRINK_BELOW * self.maxhp:
                    continue
                res = self.route_to(p)
                if not res:
                    continue
                cost = self.cost_of(res[0])
                if self.min_hp_on(res[0]) < 0.20 * self.maxhp:
                    continue
                cands.append((3.0 / (cost + 0.1), p, "pot", "血瓶+%d" % v))
            for p, e in list(self.mons.items()):
                if p not in self.alive:
                    continue
                if self.alive[p] > 0:
                    continue  # 只清免费怪
                nm = str(DB["Enemies"][e].get("name")).split(":")[0]
                cands.append((1.0, p, "mon", "战斗 " + nm))
            if not cands:
                break
            cands.sort(reverse=True)
            score, target, kind, label = cands[0]
            if not self.execute(target, kind, label):
                break
        if exit_pos:
            exit_pos = tuple(exit_pos)
            for _ in range(3):
                res = self.route_to(exit_pos)
                if not res:
                    break
                if self.min_hp_on(res[0]) > 0:
                    self.execute(exit_pos, "exit", "出口", allow_open=True)
                    break
                healed = False
                for p, v in sorted(self.pots.items(), key=lambda x: x[1]):
                    r2 = self.route_to(p)
                    if r2 and self.min_hp_on(r2[0]) > 0.1 * self.maxhp:
                        if self.execute(p, "pot", "血瓶+%d" % v):
                            healed = True
                            break
                        continue
                if not healed:
                    self.log.append(("出口暂不可行（血量不足）", (0, 0), "", self.hp, self.hp, self.maxhp))
                    break
        return self

    def to_md(self):
        lines = ["## 图%d（%d 步）" % (self.mid, self.steps)]
        for e in self.log:
            label, pos, ar, before, after, mx = e
            if before == after:
                hp = "HP→%d/%d" % (after, mx)
            else:
                hp = "HP %d/%d→%d/%d" % (before, mx, after, mx)
            lines.append("- %-18s %-8s %-20s %s" % (label, str(pos), ar, hp))
        lines.append("- 结束 HP %d/%d 攻%d 防%d 金%d 经验%d 钥匙%s" % (
            self.hp, self.maxhp, self.atk, self.dfn, self.gold, self.exp, self.keys))
        return "\n".join(lines)


def entry_of(mid):
    for t in GATES["transfers"]:
        if t["to"] == mid and t.get("to_at"):
            return tuple(t["to_at"])
    return None


def main():
    argv = sys.argv[1:]
    nums = [a for a in argv if not a.startswith("--")]
    mid = int(nums[0]) if nums else 7
    opt = lambda n, d: next((int(a.split("=")[1]) for a in argv if a.startswith("--%s=" % n)), d)
    hp, maxhp = opt("hp", 200), opt("maxhp", 200)
    atk, dfn = opt("atk", 2), opt("dfn", 1)
    gold = opt("gold", 0)
    pl = MapPlanner(mid, hp, maxhp, atk, dfn, {"黄": 5, "蓝": 1, "红": 0, "绿": 0})
    pl.pos = entry_of(mid)
    pl.gold = gold
    ex = next((tuple(a.split("=")[1].split(",")) for a in argv if a.startswith("--exit=")), None)
    exit_pos = (int(ex[0]), int(ex[1])) if ex else None
    pl.run(exit_pos, stopatk=opt("stopatk", 99), stopdef=opt("stopdef", 99),
           maxfight=opt("maxfight", 120))
    md = pl.to_md()
    os.makedirs(ROUTES, exist_ok=True)
    open(os.path.join(ROUTES, "route_%d-%d.md" % (mid, mid)), "w", encoding="utf-8").write(md)
    print(md)
    print("SUMMARY", {"atk": pl.atk, "dfn": pl.dfn, "hp": pl.hp, "maxhp": pl.maxhp,
                      "gold": pl.gold, "exp": pl.exp, "steps": pl.steps})


if __name__ == "__main__":
    main()
