"""Region-macro DFS with Pareto pruning (prototype for one map)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan as P
import rules

OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
GATES = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
ARROW = {(1, 0): "→", (-1, 0): "←", (0, 1): "↓", (0, -1): "↑"}
MAX_STATES = 400


def _apply_overrides():
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "enemy_overrides.json")
        ov = json.load(open(path, encoding="utf-8"))
    except Exception:
        return
    for eid, row in ov.items():
        try:
            e = DB["Enemies"][int(eid)]
        except Exception:
            continue
        if not e:
            continue
        for key in ("maxhp", "atk", "pdef"):
            if key in row:
                e[key] = row[key]
        if "armor" in row:
            e["armor"] = row["armor"]
        if "atkspeed" in row:
            e["atkspeed"] = row["atkspeed"]


_apply_overrides()


_MAP_CACHE = {}


def load(mid):
    if mid in _MAP_CACHE:
        return _MAP_CACHE[mid]
    data = json.load(open(os.path.join(MAPS, "%03d.json" % mid), encoding="utf-8"))
    _MAP_CACHE[mid] = data
    return data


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


class State:
    __slots__ = ("pos", "hp", "maxhp", "atk", "dfn", "keys", "frag", "taken",
                 "doors", "alive", "steps", "log", "value", "items", "pots", "wasted", "done")

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)

    def snap(self):
        return (self.atk, self.dfn, dict(self.keys), dict(self.frag), round(self.value, 1))

    def score(self):
        return self.value * 100 + self.hp * 3.0 - self.steps * 2.0 - self.wasted * 20.0

    def clone(self):
        return State(pos=self.pos, hp=self.hp, maxhp=self.maxhp, atk=self.atk, dfn=self.dfn,
                     keys=dict(self.keys), frag=dict(self.frag), taken=set(self.taken),
                     doors=set(self.doors), alive=dict(self.alive), steps=self.steps,
                     log=list(self.log), value=self.value, items=dict(self.items),
                     pots=dict(self.pots), wasted=self.wasted, done=getattr(self, "done", False))


def bfs_region(mid, d, start, doors, alive):
    seen = {start}
    q = [start]
    order = [start]
    while q:
        x, y = q.pop()
        for dx, dy in DIRS:
            n = (x + dx, y + dy)
            if n in seen or n in doors or n in alive:
                continue
            if not P.passable(mid, d, *n):
                continue
            seen.add(n)
            q.append(n)
            order.append(n)
    return seen


def avoid_pots(st, ratio=0.6, overflow_ratio=0.2):
    """Avoid potions we do not want: full-ish health, or overflow above 20% of max."""
    out = set()
    for p, v in st.pots.items():
        if st.hp >= ratio * st.maxhp:
            out.add(p)
        elif st.hp + v > st.maxhp and (st.hp + v - st.maxhp) > overflow_ratio * st.maxhp:
            out.add(p)
    return out


def path_arrows_seq(mid, d, start, goal, doors, alive, avoid=None):
    prev = {start: None}
    q = [start]
    while q:
        x, y = q.pop(0)
        if (x, y) == goal:
            break
        for dx, dy in DIRS:
            n = (x + dx, y + dy)
            if n in prev or n in doors or n in alive or n in (avoid or ()):
                continue
            if not P.passable(mid, d, *n):
                continue
            prev[n] = (x, y)
            q.append(n)
    if goal not in prev:
        return None, 0, None
    seq = []
    cur = goal
    while cur is not None:
        seq.append(cur)
        cur = prev[cur]
    seq.reverse()
    return path_seq(seq), len(seq) - 1, seq


def path_arrows(mid, d, start, goal, doors, alive, avoid=None):
    """BFS shortest path avoiding doors/monsters."""
    prev = {start: None}
    q = [start]
    while q:
        x, y = q.pop(0)
        if (x, y) == goal:
            break
        for dx, dy in DIRS:
            n = (x + dx, y + dy)
            if n in prev or n in doors or n in alive or n in (avoid or ()):
                continue
            if not P.passable(mid, d, *n):
                continue
            prev[n] = (x, y)
            q.append(n)
    if goal not in prev:
        return None, 0
    seq = []
    cur = goal
    while cur is not None:
        seq.append(cur)
        cur = prev[cur]
    seq.reverse()
    ar = ""
    for a, b in zip(seq[:-1], seq[1:]):
        ar += ARROW[(b[0] - a[0], b[1] - a[1])]
    return ar, len(seq) - 1


def sweep_path(st, mid, d, doors, path):
    """Collect potions/items standing on a planned walking path."""
    for tile in path[1:]:
        if tile in st.pots or tile in st.items:
            ar, n = path_arrows(mid, d, st.pos, tile, st.doors, st.alive)
            if ar is None:
                continue
            st.steps += n
            before = st.hp
            if tile in st.pots:
                v = st.pots[tile]
                del st.pots[tile]
                st.hp = min(st.maxhp, st.hp + v)
                st.log.append(("血瓶+%d" % v, tile, ar, before, st.hp, st.maxhp, st.snap()))
            else:
                name = st.items.pop(tile)
                base = name.split(":")[0]
                try:
                    cnt = int(name.split(":")[1])
                except Exception:
                    cnt = 1
                if base == "生命上限":
                    st.maxhp += cnt
                    st.hp = min(st.maxhp, st.hp + cnt)
                    st.value += 1.5
                elif base in ("红宝石", "蓝宝石"):
                    k = "atk" if base == "红宝石" else "dfn"
                    st.frag[k] += cnt
                    st.value += 3.0 if k == "atk" else 2.0
                    while st.frag[k] >= 3:
                        st.frag[k] -= 3
                        if k == "atk":
                            st.atk += 1
                        else:
                            st.dfn += 1
                else:
                    k = "黄" if base.startswith("黄") else "蓝"
                    st.keys[k] = st.keys.get(k, 0) + cnt
                    st.value += 1.5
                st.log.append((name, tile, ar, before, st.hp, st.maxhp, st.snap()))
            st.pos = tile


def consume_tile(st, tile, ar):
    """Auto-consume whatever stands on a walked-on tile (potions auto-drink)."""
    before = st.hp
    if tile in st.pots:
        v = st.pots.pop(tile)
        _h0 = st.hp
        st.hp = min(st.maxhp, st.hp + v)
        st.wasted += v - (st.hp - _h0)
        st.log.append(("血瓶+%d" % v, tile, ar, before, st.hp, st.maxhp, st.snap()))
        return True
    if tile in st.items:
        name = st.items.pop(tile)
        base = name.split(":")[0]
        try:
            cnt = int(name.split(":")[1])
        except Exception:
            cnt = 1
        if base == "生命上限":
            st.maxhp += cnt
            st.hp = min(st.maxhp, st.hp + cnt)
            st.value += 1.5
        elif base in ("红宝石", "蓝宝石"):
            k = "atk" if base == "红宝石" else "dfn"
            st.frag[k] += cnt
            st.value += 3.0 if k == "atk" else 2.0
            while st.frag[k] >= 3:
                st.frag[k] -= 3
                if k == "atk":
                    st.atk += 1
                else:
                    st.dfn += 1
        else:
            k = "黄" if base.startswith("黄") else "蓝"
            st.keys[k] = st.keys.get(k, 0) + cnt
            st.value += 1.5
        st.log.append((name, tile, ar, before, st.hp, st.maxhp, st.snap()))
        return True
    return False


def walk_consume(st, mid, d, dest):
    """Walk to dest, auto-consuming everything stepped on, return arrows of last leg."""
    for _ in range(50):
        av = avoid_pots(st)
        ar, n, seq = path_arrows_seq(mid, d, st.pos, dest, st.doors, st.alive, avoid=av)
        if seq is None and av:
            ar, n, seq = path_arrows_seq(mid, d, st.pos, dest, st.doors, st.alive)
        if seq is None:
            return None
        hit = next((t for t in seq[1:-1] if t in st.pots or t in st.items), None)
        if hit is None:
            return ar
        part, _ = path_arrows(mid, d, st.pos, hit, st.doors, st.alive, avoid=avoid_pots(st))
        if part is None:
            part, _ = path_arrows(mid, d, st.pos, hit, st.doors, st.alive)
        if part is None:
            return None
        st.steps += len(part)
        consume_tile(st, hit, part)
        st.pos = hit
    return None


def path_seq(seq):
    ar = ""
    for a, b in zip(seq[:-1], seq[1:]):
        ar += ARROW[(b[0] - a[0], b[1] - a[1])]
    return ar


def collect_region(st, mid, d, doors, door_color, mons, items, pots):
    """Pick up every free item reachable without crossing doors/monsters."""
    gained = True
    while gained:
        gained = False
        region = bfs_region(mid, d, st.pos, st.doors, st.alive)
        targets = [p for p in region if p in st.items or (p in st.pots and st.hp < 0.45 * st.maxhp)]
        if not targets:
            break
        def dist_of(p):
            ar, n = path_arrows(mid, d, st.pos, p, st.doors, st.alive)
            return n if ar is not None else 10 ** 6
        targets.sort(key=dist_of)
        for t in targets:
            ar = walk_consume(st, mid, d, t)
            if ar is None and t != st.pos:
                continue
            st.steps += len(ar)
            if t not in st.pots and t not in st.items:
                st.pos = t
                gained = True
                break
            before = st.hp
            if t in st.pots:
                v = st.pots[t]
                if st.hp + v > st.maxhp:
                    continue
                del st.pots[t]
                _h0 = st.hp
                st.hp = min(st.maxhp, st.hp + v)
                st.wasted += v - (st.hp - _h0)
                st.log.append(("血瓶+%d" % v, t, ar, before, st.hp, st.maxhp, st.snap()))
            else:
                name = st.items.pop(t)
                base = name.split(":")[0]
                try:
                    cnt = int(name.split(":")[1])
                except Exception:
                    cnt = 1
                if base == "生命上限":
                    st.maxhp += cnt
                    st.hp = min(st.maxhp, st.hp + cnt)
                    st.value += 1.5
                elif base in ("红宝石", "蓝宝石"):
                    k = "atk" if base == "红宝石" else "dfn"
                    st.frag[k] += cnt
                    st.value += 3.0 if k == "atk" else 2.0
                    while st.frag[k] >= 3:
                        st.frag[k] -= 3
                        if k == "atk":
                            st.atk += 1
                        else:
                            st.dfn += 1

                else:
                    k = "黄" if base.startswith("黄") else "蓝"
                    st.keys[k] = st.keys.get(k, 0) + cnt
                    st.value += 1.5
                st.log.append((name, t, ar, before, st.hp, st.maxhp, st.snap()))
            st.pos = t
            gained = True
            break


def dominated(st, others):
    for o in others:
        if o.atk >= st.atk and o.dfn >= st.dfn and o.hp >= st.hp and o.maxhp >= st.maxhp \
                and all(o.keys.get(k, 0) >= st.keys.get(k, 0) for k in ("黄", "蓝", "红", "绿")) \
                and st.taken <= o.taken:
            return True
    return False


def solve(mid, exit_pos, hp=200, maxhp=200, atk=2, dfn=1, keys=None, max_kill=9999, exit_ratio=0.25):
    d = load(mid)
    doors, door_color, mons, items, pots = scan(d)
    start = None
    for t in GATES["transfers"]:
        if t["to"] == mid and t.get("to_at"):
            start = tuple(t["to_at"])
            break
    s0 = State(pos=start, hp=hp, maxhp=maxhp, atk=atk, dfn=dfn,
               keys=dict(keys or {"黄": 5, "蓝": 1, "红": 0, "绿": 0}),
               frag={"atk": 0, "dfn": 0}, taken=frozenset(),
               doors=set(doors), alive=dict(mons),
               steps=0, log=[], value=0.0, items=dict(items), pots=dict(pots), wasted=0, done=False)
    best = None
    partial = None
    expansions = 0
    stack = [s0]
    seen = {}
    while stack and expansions < 20000:
        expansions += 1
        st = stack.pop()
        if st.hp <= 0:
            continue
        collect_region(st, mid, d, doors, door_color, mons, items, pots)
        sig = (frozenset(st.doors), frozenset(st.alive), st.pos)
        bucket = seen.setdefault(sig, [])
        if dominated(st, bucket):
            continue
        bucket.append(st)
        if partial is None or st.score() > partial.score():
            partial = st
        if len(bucket) > 8:
            bucket.sort(key=lambda s: -(s.atk * 1000 + s.dfn * 500 + s.hp))
            del bucket[8:]
        if exit_pos:
            ear, en = path_arrows(mid, d, st.pos, tuple(exit_pos), st.doors, st.alive)
            if ear is not None:
                ecost = sum(max(0, rules.damage(st.alive[p], st.atk, st.dfn))
                            for p in st.alive if False)
                # damage along the exit path
                seq_ok = path_arrows_seq(mid, d, st.pos, tuple(exit_pos), st.doors, st.alive)[2] or []
                ecost = sum(max(0, rules.damage(st.alive[p], st.atk, st.dfn))
                            for p in dict.fromkeys(seq_ok) if p in st.alive)
                if ecost <= exit_ratio * st.maxhp:
                    fin = st.clone()
                    fin.steps += en
                    fin.hp = max(1, fin.hp - ecost)
                    fin.log.append(("出口", tuple(exit_pos), ear, fin.hp, fin.hp, fin.maxhp, fin.snap()))
                    fin.done = True
                    if best is None or fin.score() > best.score():
                        best = fin
                    continue
        # exit?
        region = bfs_region(mid, d, st.pos, st.doors, st.alive)
        if exit_pos in region or exit_pos == st.pos:
            ar, n = path_arrows(mid, d, st.pos, tuple(exit_pos), st.doors, st.alive)
            if ar is not None:
                cand = st.clone()
                cand.steps += n
                cand.log.append(("出口", tuple(exit_pos), ar, cand.hp, cand.hp, cand.maxhp, cand.snap()))
                if best is None or cand.score() > best.score():
                    best = cand
        # branch: monsters adjacent to region
        for p, e in list(st.alive.items()):
            adj = any((p[0] + dx, p[1] + dy) in region for dx, dy in DIRS)
            if not adj:
                continue
            dm = rules.damage(st.alive[p], st.atk, st.dfn)
            if dm >= st.hp - 1:
                continue
            if dm > max_kill:
                continue
            cand = st.clone()
            ar, n = path_arrows(mid, d, st.pos, (p[0], p[1]), st.doors, st.alive)
            # walk to a neighbour then into the monster
            ar2 = None
            passes = [[d for d in DIRS if (p[0] + d[0], p[1] + d[1]) not in st.pots],
                      list(DIRS)] if avoid_pots(st) else [list(DIRS)]
            for dlist in passes:
              for dx, dy in dlist:
                nb = (p[0] + dx, p[1] + dy)
                if nb not in st.doors and nb not in st.alive:
                    ar2 = walk_consume(cand, mid, d, nb)
                    if ar2 is not None:
                        if nb in cand.pots or nb in cand.items:
                            consume_tile(cand, nb, ar2)
                            cand.pos = nb
                            ar2, n2 = "", 0
                        else:
                            n2 = len(ar2)
                        ar = ar2 + ARROW[(-dx, -dy)]
                        n += n2 + 1
                        break
              if ar2 is not None:
                  break
            if ar2 is None:
                continue
            cand.steps += n
            cand.pos = p
            b = cand.hp
            cand.hp = max(0, cand.hp - dm)
            cand.log.append(("战斗 " + str(DB["Enemies"][e].get("name")).split(":")[0],
                             p, ar, b, cand.hp, cand.maxhp, cand.snap()))
            cand.taken = st.taken | {p}
            del cand.alive[p]
            stack.append(cand)
        # branch: doors adjacent to region
        for p in list(st.doors):
            if p not in door_color:
                continue
            adj = any((p[0] + dx, p[1] + dy) in region for dx, dy in DIRS)
            if not adj:
                continue
            c = door_color[p]
            if st.keys.get(c, 0) <= 0:
                continue
            cand = st.clone()
            ar2 = None
            passes = [[d for d in DIRS if (p[0] + d[0], p[1] + d[1]) not in st.pots],
                      list(DIRS)] if avoid_pots(st) else [list(DIRS)]
            for dlist in passes:
              for dx, dy in dlist:
                nb = (p[0] + dx, p[1] + dy)
                if nb not in st.doors and nb not in st.alive:
                    ar2 = walk_consume(cand, mid, d, nb)
                    if ar2 is not None:
                        n2 = len(ar2)
                        ar = ar2 + ARROW[(-dx, -dy)]
                        cand.steps += n2 + 1
                        break
            if ar2 is None:
                continue
            cand.keys[c] -= 1
            cand.doors.discard(p)
            cand.pos = p
            cand.log.append(("开门(%s)" % c, p, ar, cand.hp, cand.hp, cand.maxhp, cand.snap()))
            stack.append(cand)
        if len(stack) > MAX_STATES:
            stack.sort(key=lambda s: -s.score())
            del stack[MAX_STATES:]
    if best is None:
        best = partial
    if best is not None:
        best.steps = sum(len(e[2] or "") for e in best.log)
    return best


if __name__ == "__main__":
    mid = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    ex = (17, 0) if mid == 7 else None
    best = solve(mid, ex)
    if not best:
        print("no solution")
    else:
        print("steps", best.steps, "hp", best.hp, "/", best.maxhp,
              "atk", best.atk, "dfn", best.dfn, "value", round(best.value, 1))
        for e in best.log:
            print(e)
