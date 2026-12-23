"""Micro planner: one map, items + safe monsters + exit, with HP simulation."""
import json
import math
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")
DIRS = {37: (-1, 0, "←"), 39: (1, 0, "→"), 38: (0, -1, "↑"), 40: (0, 1, "↓")}

_CACHE = {}
PASS_OVERRIDE = {9: {(10, 8)}}
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
PRI = json.load(open(os.path.join(OUT, "priorities.json"), encoding="utf-8"))
PASS = json.load(open(os.path.join(OUT, "passages.json"), encoding="utf-8"))


def load(mid):
    return json.load(open(os.path.join(MAPS, "%03d.json" % mid), encoding="utf-8"))


_EVBLOCK = {}


def event_blocked(mid, d):
    key = mid
    if key in _EVBLOCK:
        return _EVBLOCK[key]
    ps_tbl = PASS.get(str(d["tileset"]), {}).get("passages") or []
    blocked = set()
    skip_prefix = ("怪物", "血瓶", "魔法瓶", "红宝石", "蓝宝石", "生命上限", "黄钥匙", "蓝钥匙", "门")
    for e in d["events"].values():
        if e["name"].startswith(skip_prefix):
            continue
        if ("牌" in e["name"]) or ("碑" in e["name"]):
            blocked.add((e["x"], e["y"]))
            continue
        tid = e.get("tile_id") or 0
        if tid <= 0:
            continue
        ps = ps_tbl[tid] if tid < len(ps_tbl) else 0
        if ps & 0x0F:
            blocked.add((e["x"], e["y"]))
    _EVBLOCK[key] = blocked
    return blocked


def passage_bits(mid, d, x, y):
    if not (0 <= x < d["w"] and 0 <= y < d["h"]):
        return 0x0F
    ps_tbl = PASS.get(str(d["tileset"]), {}).get("passages") or []
    n = d["w"] * d["h"]
    bits = 0
    for layer in (2, 1, 0):
        idx = layer * n + y * d["w"] + x
        if idx >= len(d["tiles"]):
            continue
        tid = d["tiles"][idx] & 0x3FF
        if tid == 0:
            continue
        bits |= ps_tbl[tid] if tid < len(ps_tbl) else 0
    return bits


def passable_step(mid, d, cur, nxt):
    dx, dy = nxt[0] - cur[0], nxt[1] - cur[1]
    bit = {(1, 0): 0x04, (-1, 0): 0x02, (0, 1): 0x01, (0, -1): 0x08}.get((dx, dy))
    if bit is None:
        return False
    if not (0 <= nxt[0] < d["w"] and 0 <= nxt[1] < d["h"]):
        return False
    if passage_bits(mid, d, *nxt) & bit:
        return False
    opp = {(1, 0): 0x02, (-1, 0): 0x04, (0, 1): 0x08, (0, -1): 0x01}[(dx, dy)]
    if passage_bits(mid, d, *cur) & opp:
        return False
    return True


def passable(mid, d, x, y):
    """Replicates Game_Map#passable? layer loop (top layer first)."""
    key = (mid, x, y)
    if key in _CACHE:
        return _CACHE[key]
    ok = _passable_raw(mid, d, x, y)
    _CACHE[key] = ok
    return ok


def _passable_raw(mid, d, x, y):
    if not (0 <= x < d["w"] and 0 <= y < d["h"]):
        return False
    if (x, y) in event_blocked(mid, d):
        return False
    ps_tbl = PASS.get(str(d["tileset"]), {}).get("passages") or []
    pr_tbl = PRI.get(str(d["tileset"]), {}).get("priorities") or []
    n = d["w"] * d["h"]
    for layer in (2, 1, 0):
        idx = layer * n + y * d["w"] + x
        if idx >= len(d["tiles"]):
            return False
        tid = d["tiles"][idx] & 0x3FF
        ps = ps_tbl[tid] if tid < len(ps_tbl) else 0
        if ps & 0x0F:
            return False
        pr = pr_tbl[tid] if tid < len(pr_tbl) else 0
        if pr == 0:
            return True
    return True


def path(mid, d, doors, a, b):
    prev = {a: None}
    q = deque([a])
    while q:
        c = q.popleft()
        if c == b:
            break
        x, y = c
        for k, (dx, dy, _) in DIRS.items():
            n = (x + dx, y + dy)
            if n in prev:
                continue
            if not passable(mid, d, *n):
                continue
            if n in doors and n != b:
                continue
            prev[n] = c
            q.append(n)
    if b not in prev:
        return None
    p = []
    c = b
    while prev[c]:
        p.append(c)
        c = prev[c]
    p.reverse()
    ar = ""
    for (ax, ay), (bx, by) in zip([a] + p[:-1], p):
        for k, (dx, dy, A) in DIRS.items():
            if (ax + dx, ay + dy) == (bx, by):
                ar += A
    return ar


def monster_damage(eid, patk, pdef, hp, php):
    return rules.damage(eid, patk, pdef)


# ---------------------------------------------------------------------------
# L1：精确核（mota.core）接入
#   原来 monster_damage 走 rules.damage 的经验模型；下面这些函数走 core
#   （EnemyProperty → 和 Ruby 逐值对齐的那套）。只在调用时 import，不影响原流程。
# ---------------------------------------------------------------------------

def _core_ready():
    """把仓库根加进 sys.path（panel 里运行时通常没有）。"""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if root not in sys.path:
        sys.path.insert(0, root)


def core_state(path):
    """存档 (.rxdata) 或世界快照 (.bin) → mota.core.state.State"""
    _core_ready()
    from mota.core.state import State
    if path.lower().endswith(".bin"):
        return State.from_world(path)
    return State.from_save(path)


def core_monster_damage(state, eid, evid, equips=None):
    """core 精确算一只怪 → (damage, spcost, turncount)"""
    _core_ready()
    from mota.core.game_actor import GameActor
    from mota.core.enemy_property import EnemyProperty
    from mota.core.optimizer import actor_view
    import mota.core.optimizer as _opt
    actor = GameActor(state, equips=list(equips) if equips else None)
    prop = EnemyProperty(state, eid, evid, battlesw=True,
                         actor=actor_view(actor))
    prop.cal_enemy()
    return prop.got_damage(), prop.got_spcost(), prop.turncount


def core_map_monsters(state):
    """当前地图的怪 [(evid, eid)]（和 scan_saves 同一套判定）"""
    out = []
    for evid in sorted(state.map_events, key=lambda x: int(x)):
        label = state.event_name(int(evid))
        if not label.startswith("怪物"):
            continue
        digits = "".join(ch for ch in label[2:] if ch.isdigit())
        if digits:
            out.append((int(evid), int(digits)))
    return out


def core_report(path):
    """用 core 的精确核打印当前地图（存档/快照）每只怪的 damage。"""
    if not path:
        _core_ready()
        from mota.core.state import DEFAULT_GAME_DIR
        path = os.path.join(DEFAULT_GAME_DIR, "helper", "io", "dsh_world.bin")
    state = core_state(path)
    _core_ready()
    from mota.core.game_actor import GameActor
    actor = GameActor(state)
    print("快照：%s" % path)
    print("地图 %s  装备 %s" % (state.map_id, list(actor.equip_id)))
    print()
    for evid, eid in core_map_monsters(state):
        try:
            dmg, spc, tc = core_monster_damage(state, eid, evid)
            extra = ""
            try:
                from mota.core.enemy_property import attr_of
                extra = str(attr_of(state.enemy_data(eid), "name", ""))
            except Exception:
                pass
            print("  evid=%-4d eid=%-4d %-28s damage=%-12s spcost=%-8s turn=%s"
                  % (evid, eid, extra[:28], dmg, spc, tc))
        except NotImplementedError as exc:
            print("  evid=%-4d eid=%-4d 未实现：%s" % (evid, eid, str(exc)[:80]))


def main():
    mid = 7
    d = load(mid)
    doors = {(e["x"], e["y"]) for e in d["events"].values() if "门" in e["name"]}
    items = []
    mons = []
    for e in d["events"].values():
        n = e["name"]
        if n.startswith(("生命上限", "红宝石", "蓝宝石", "黄钥匙", "蓝钥匙")):
            items.append((n, (e["x"], e["y"])))
        elif n.startswith("怪物"):
            try:
                eid = int(n[2:5])
            except ValueError:
                continue
            mons.append((eid, (e["x"], e["y"])))
    st = dict(atk=2, dfn=1, hp=200, maxhp=200, keys=5)
    cur = (7, 12)
    rows = []

    def go(target, label):
        nonlocal cur
        ar = path(mid, d, doors, cur, target)
        if ar is None:
            return False
        rows.append([label, target, ar, st["hp"], st["maxhp"]])
        cur = target
        return True

    frag = {"atk": 0, "def": 0}
    while items:
        items.sort(key=lambda it: len(path(mid, d, doors, cur, it[1]) or "x" * 99))
        name, pos = items.pop(0)
        if not go(pos, name):
            continue
        kind = name.split(":")[0]
        val = 1
        if ":" in name:
            try:
                val = int(name.split(":")[1])
            except ValueError:
                val = 1
        if kind in ("红宝石", "蓝宝石"):
            key = "atk" if kind == "红宝石" else "def"
            frag[key] += val
            while frag[key] >= 3:
                frag[key] -= 3
                if key == "atk":
                    st["atk"] += 1
                else:
                    st["dfn"] += 1
        elif kind == "生命上限":
            st["maxhp"] += val
            st["hp"] += val
    # safe monsters only
    safe = []
    for eid, pos in mons:
        dmg = monster_damage(eid, st["atk"], st["dfn"], 0, st["hp"])
        if dmg < st["hp"] * 0.5:
            safe.append((dmg, eid, pos))
    safe.sort()
    for dmg, eid, pos in safe:
        ar = path(mid, d, doors, cur, pos)
        if ar is None:
            continue
        rows.append(["怪物%03d(-%d)" % (eid, dmg), pos, ar, st["hp"], st["maxhp"]])
        st["hp"] -= dmg
        cur = pos
    # exit
    exits = []
    for (m, pos), outs in []:
        pass
    for e in d["events"].values():
        for pg in e["pages"]:
            for c in pg["commands"]:
                p = c.get("params") or []
                if c["code"] == 201 and len(p) > 3 and p[1] == 9:
                    exits.append((e["x"], e["y"]))
    if exits:
        go(exits[0], "出口→图9")

    for label, pos, ar, hp, mhp in rows:
        print("%-14s %-8s %-30s hp=%d/%d" % (label, str(pos), ar, hp, mhp))


if __name__ == "__main__":
    if "--core" in sys.argv:
        _i = sys.argv.index("--core")
        core_report(sys.argv[_i + 1] if _i + 1 < len(sys.argv) else None)
    else:
        main()
