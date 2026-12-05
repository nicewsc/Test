"""Single battle/movement simulator: every route goes through this.

All effects (fights, potions, max-HP gems, doors, key items) are applied here
exactly once, so no route variant can forget a flask again.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan as P
import route2
import rules

OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
DIRS = route2.DIRS
ARROW = {(1, 0): "→", (-1, 0): "←", (0, 1): "↓", (0, -1): "↑"}


class MapSim:
    def __init__(self, mid, hp, maxhp, atk, dfn, keys=None, frag=None):
        self.mid = mid
        self.d = json.load(open(os.path.join(OUT, "maps", "%03d.json" % mid), encoding="utf-8"))
        self.hp, self.maxhp, self.atk, self.dfn = hp, maxhp, atk, dfn
        self.keys = dict(keys or {"黄": 5, "蓝": 1, "红": 0, "绿": 0})
        self.frag = dict(frag or {"atk": 0, "dfn": 0})
        self.gold = 0
        self.doors = {p for p, c in self._door_colors().items()}
        self.door_color = self._door_colors()
        self.mons, self.items, self.pots = self._scan()
        self.alive = {p: self.dmg(eid) for p, eid in self.mons.items()}
        self.log = []
        self.steps = 0
        self.cur = None

    # ---------- setup ----------
    def _door_colors(self):
        out = {}
        for e in self.d["events"].values():
            for k, c in (("黄门", "黄"), ("蓝门", "蓝"), ("红门", "红"), ("绿门", "绿")):
                if e["name"].startswith(k):
                    out[(e["x"], e["y"])] = c
        return out

    def _scan(self):
        mons, items, pots = {}, {}, {}
        for e in self.d["events"].values():
            n, pos = e["name"], (e["x"], e["y"])
            if n.startswith("怪物"):
                try:
                    mons[pos] = int(n[2:5])
                except ValueError:
                    pass
            elif n.startswith("血瓶"):
                try:
                    v = int(n.split(":")[1])
                except Exception:
                    v = 50
                pots[pos] = v
            elif n.startswith(("红宝石", "蓝宝石", "生命上限", "黄钥匙", "蓝钥匙")):
                items[pos] = n
        return mons, items, pots

    def dmg(self, eid):
        return rules.damage(eid, self.atk, self.dfn)

    def refresh(self):
        self.alive = {p: self.dmg(eid) for p, eid in self.mons.items() if p in self.alive}

    # ---------- helpers ----------
    def _arrows(self, a, b):
        return ARROW.get((b[0] - a[0], b[1] - a[1]), "")

    def _route(self, target, allow_open=False, adjacent=False):
        doors = set(self.doors)
        if target in doors:
            doors.discard(target)
        r = route2.route(self.mid, self.d, self.cur, target, doors, self.alive)
        if r is None and allow_open:
            r = route2.route(self.mid, self.d, self.cur, target, set(), self.alive)
            if r is not None:
                need = {}
                for t in r[1]:
                    if t in doors:
                        c = self.door_color.get(t)
                        need[c] = need.get(c, 0) + 1
                if any(self.keys.get(c, 0) < n for c, n in need.items()):
                    return None
        if r is None:
            return None
        return r

    # ---------- movement ----------
    def move_to(self, target, label=None, adjacent=False, allow_open=False, item=False):
        r = self._route(target, allow_open=allow_open)
        if r is None:
            self.log.append(("无法到达 %s" % (label or target), target, "", self.hp))
            return False
        ar, seq, crossed = r
        seg = ""
        prev = self.cur
        for t in seq:
            seg += self._arrows(prev, t)
            if t in self.doors:
                c = self.door_color.get(t)
                if not c or self.keys.get(c, 0) <= 0:
                    self.log.append(("缺钥匙，无法开门", t, seg, self.hp))
                    return False
                self.keys[c] -= 1
                self.doors.discard(t)
                self.log.append(("开门(%s) 余%d" % (c, self.keys.get(c, 0)), t, seg, self.hp))
                seg = ""
            elif t in self.alive:
                dm = self.alive.pop(t)
                before = self.hp
                self.hp = max(0, self.hp - dm)
                eid = self.mons.get(t)
                nm = str(DB["Enemies"][eid].get("name", eid)).split(":")[0] if eid else "?"
                tag = ("-%d" % dm) if dm >= 0 else ("+%d" % -dm)
                self.log.append(("战斗 %s %s" % (nm, tag), t, seg, before, self.hp))
                seg = ""
            elif t in self.items and t != target:
                self._pickup(t, self.items[t], seg)
                seg = ""
            elif t in self.pots and t != target:
                v = self.pots[t]
                if self.hp < self.maxhp:
                    before = self.hp
                    self.hp = min(self.maxhp, self.hp + v)
                    self.pots.pop(t)
                    self.log.append(("血瓶+%d" % v, t, seg, before, self.hp))
                    seg = ""
            prev = t
        self.steps += len(seq)
        self.cur = target
        if label and label.startswith(("开门", "战斗", "出口")):
            if not label.startswith("开门"):
                self.log.append((label, target, seg, self.hp))
        elif label:
            self._pickup(target, label, seg, item=item)
        return self.hp > 0

    def _pickup(self, pos, label, seg, item=False):
        if label.startswith("血瓶"):
            v = self.pots.pop(pos, int(label.split("+")[1]))
            before = self.hp
            self.hp = min(self.maxhp, self.hp + v)
            self.log.append((label, pos, seg, before, self.hp))
        elif label.startswith("生命上限"):
            try:
                v = int(label.split(":")[1])
            except Exception:
                v = 20
            before = self.hp
            self.maxhp += v
            self.hp = min(self.maxhp, self.hp + v)
            self.log.append((label, pos, seg, before, self.hp))
        elif label.startswith(("黄钥匙", "蓝钥匙")):
            try:
                cnt = int(label.split(":")[1])
            except Exception:
                cnt = 1
            k = "黄" if label.startswith("黄钥匙") else "蓝"
            self.keys[k] = self.keys.get(k, 0) + cnt
            self.items.pop(pos, None)
            self.log.append((label, pos, seg, self.hp))
        elif label.startswith(("红宝石", "蓝宝石")):
            self.items.pop(pos, None)
            base = label.split(":")[0]
            try:
                cnt = int(label.split(":")[1])
            except Exception:
                cnt = 1
            k = "atk" if base == "红宝石" else "dfn"
            self.frag[k] += cnt
            while self.frag[k] >= 3:
                self.frag[k] -= 3
                if k == "atk":
                    self.atk += 1
                else:
                    self.dfn += 1
            self.refresh()
            self.log.append((label, pos, seg, self.hp))
        else:
            self.log.append((label, pos, seg, self.hp))

    # ---------- convenience ----------
    def drink_if_useful(self, max_steps=3):
        for _ in range(max_steps):
            if self.hp >= self.maxhp or not self.pots:
                break
            ok = [p for p, v in self.pots.items() if v <= self.maxhp - self.hp]
            if not ok:
                break
            best = min(ok, key=lambda p: abs(p[0] - self.cur[0]) + abs(p[1] - self.cur[1]))
            if not self.move_to(best, label="血瓶+%d" % self.pots[best]):
                break

    def to_md(self):
        lines = ["## 图%d（%d 步）" % (self.mid, self.steps)]
        for e in self.log:
            label, pos, ar = e[0], e[1], e[2]
            if len(e) >= 5:
                hp = "HP %d→%d" % (e[3], e[4])
            else:
                hp = "HP→%d" % (e[3] if len(e) > 3 else 0)
            lines.append("- %-18s %-8s %-20s %s" % (label, str(pos), ar, hp))
        kk = " ".join("%s%d" % (c, n) for c, n in self.keys.items())
        lines.append("- 结束 HP %d/%d 攻%d 防%d 钥匙 %s" % (self.hp, self.maxhp, self.atk, self.dfn, kk))
        return "\n".join(lines)
