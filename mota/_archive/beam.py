"""Beam-search planner: keeps the best N partial routes instead of one greedy line."""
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
VALUE = {"红宝石": 3.0, "蓝宝石": 2.0, "生命上限": 1.5, "黄钥匙": 1.5, "蓝钥匙": 3.0}


def load_map(mid):
    return json.load(open(os.path.join(OUT, "maps", "%03d.json" % mid), encoding="utf-8"))


def scan(d):
    doors, door_color, mons, items, pots = set(), {}, {}, {}, {}
    for e in d["events"].values():
        n, pos = e["name"], (e["x"], e["y"])
        for k, c in (("黄门", "黄"), ("蓝门", "蓝"), ("红门", "红"), ("绿门", "绿")):
            if n.startswith(k):
                doors.add(pos)
                door_color[pos] = c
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
        elif n.startswith(("红宝石", "蓝宝石", "生命上限", "黄钥匙", "蓝钥匙")):
            items[pos] = n
    return doors, door_color, mons, items, pots


def item_value(name):
    base = name.split(":")[0]
    v = VALUE.get(base, 1.0)
    try:
        cnt = int(name.split(":")[1])
    except Exception:
        cnt = 1
    if base in ("红宝石", "蓝宝石") and cnt < 3:
        v = v * cnt / 3.0
    return v


class State:
    __slots__ = ("hp", "maxhp", "atk", "dfn", "keys", "frag", "pos", "alive",
                 "items", "pots", "doors", "value", "steps", "log", "done")

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)

    def clone(self):
        return State(hp=self.hp, maxhp=self.maxhp, atk=self.atk, dfn=self.dfn,
                     keys=dict(self.keys), frag=dict(self.frag), pos=self.pos,
                     alive=dict(self.alive), items=dict(self.items), pots=dict(self.pots),
                     doors=set(self.doors), value=self.value, steps=self.steps,
                     log=list(self.log), done=self.done)

    def score(self):
        return self.value * 300 + self.hp - self.steps * 0.05


def advance(st, mid, d, door_color, mons, target, kind, label):
    s = st.clone()
    doors = set(s.doors)
    if target in doors:
        doors.discard(target)
    r = route2.route(mid, d, s.pos, target, doors, s.alive)
    opened = None
    if r is None:
        r = route2.route(mid, d, s.pos, target, set(), s.alive)
        if r is None:
            return None
        need = {}
        for t in r[1]:
            if t in s.doors:
                need[door_color[t]] = need.get(door_color[t], 0) + 1
        if any(s.keys.get(c, 0) < n for c, n in need.items()):
            return None
        opened = [t for t in r[1] if t in s.doors]
    seg = ""
    prev = s.pos
    for t in r[1]:
        for _k, (dx, dy, arr) in route2.DIRS.items():
            if (prev[0] + dx, prev[1] + dy) == t:
                seg += arr
                break
        if t in s.doors and (opened is None or t in opened):
            c = door_color[t]
            if s.keys.get(c, 0) <= 0:
                return None
            s.keys[c] -= 1
            s.doors.discard(t)
        if t in s.alive and t != target:
            dm = s.alive.pop(t)
            before = s.hp
            s.hp = max(0, s.hp - dm)
            s.log.append(("战斗 " + str(DB["Enemies"][mons[t]].get("name", t)).split(":")[0]
                          + (" -%d" % dm if dm >= 0 else " +%d" % -dm), t, seg, before, s.hp))
            seg = ""
        elif t in s.pots and t != target:
            v = s.pots[t]
            if s.hp < s.maxhp:
                before = s.hp
                s.hp = min(s.maxhp, s.hp + v)
                s.pots.pop(t)
                s.log.append(("血瓶+%d" % v, t, seg, before, s.hp))
                seg = ""
        prev = t
    s.steps += len(r[1])
    s.pos = target
    if s.hp <= 0:
        return None
    if kind == "pot":
        v = s.pots.pop(target, None)
        if v is not None:
            before = s.hp
            s.hp = min(s.maxhp, s.hp + v)
            s.log.append(("血瓶+%d" % v, target, seg, before, s.hp))
    elif kind == "item":
        name = s.items.pop(target, label)
        base = name.split(":")[0]
        try:
            cnt = int(name.split(":")[1])
        except Exception:
            cnt = 1
        if base == "生命上限":
            s.maxhp += cnt
            s.hp = min(s.maxhp, s.hp + cnt)
            s.value += VALUE["生命上限"]
        elif base in ("红宝石", "蓝宝石"):
            k = "atk" if base == "红宝石" else "dfn"
            s.frag[k] = s.frag.get(k, 0) + cnt
            s.value += item_value(name)
            while s.frag[k] >= 3:
                s.frag[k] -= 3
                if k == "atk":
                    s.atk += 1
                else:
                    s.dfn += 1
                s.alive = {p: rules.damage(e, s.atk, s.dfn) for p, e in mons.items() if p in s.alive}
        else:
            k = "黄" if base == "黄钥匙" else "蓝"
            s.keys[k] = s.keys.get(k, 0) + cnt
            s.value += VALUE.get(base, 1.0)
        s.log.append((name, target, seg, s.hp))
    elif kind == "mon":
        dm = s.alive.pop(target, 0)
        before = s.hp
        s.hp = max(0, s.hp - dm)
        s.value += 1.0
        s.log.append((label + (" -%d" % dm), target, seg, before, s.hp))
    return s


def plan(mid, start, hp, maxhp, atk, dfn, keys, beam=25, max_depth=16, exit_pos=None):
    d = load_map(mid)
    doors, door_color, mons, items, pots = scan(d)
    s0 = State(hp=hp, maxhp=maxhp, atk=atk, dfn=dfn, keys=dict(keys),
               frag={"atk": 0, "dfn": 0}, pos=start,
               alive={p: rules.damage(e, atk, dfn) for p, e in mons.items()},
               items=dict(items), pots=dict(pots), doors=set(doors),
               value=0.0, steps=0, log=[], done=False)
    beam_list = [s0]
    finished = []
    for depth in range(max_depth):
        nxt = []
        for st in beam_list:
            if st.hp <= 0 or st.done:
                continue
            if exit_pos:
                ne = advance(st, mid, d, door_color, mons, tuple(exit_pos), "exit", "出口")
                if ne:
                    ne.done = True
                    finished.append(ne)
            cands = [(p, "item", n) for p, n in st.items.items()]
            cands += [(p, "pot", "血瓶+%d" % v) for p, v in st.pots.items()]
            cands += [(p, "mon", str(DB["Enemies"][e].get("name", e)).split(":")[0])
                      for p, e in mons.items() if p in st.alive]
            for target, kind, label in cands:
                ns = advance(st, mid, d, door_color, mons, target, kind, label)
                if ns:
                    nxt.append(ns)
        if not nxt:
            break
        nxt.sort(key=lambda x: -x.score())
        beam_list = nxt[:beam]
    pool = [s for s in finished if s.hp > 0] + [s for s in beam_list if not s.done and s.hp > 0]
    pool.sort(key=lambda x: (-x.value, -x.hp))
    return pool[0] if pool else None


if __name__ == "__main__":
    best = plan(7, (7, 12), 200, 200, 2, 1, {"黄": 5, "蓝": 1}, exit_pos=(17, 0))
    if not best:
        print("no plan")
    else:
        print("steps", best.steps, "hp", best.hp, "/", best.maxhp, "atk", best.atk,
              "dfn", best.dfn, "value", round(best.value, 2))
        for e in best.log:
            print(e)
