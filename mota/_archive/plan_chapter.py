"""Chapter planner with explicit value/cost scoring for every target."""
import json
import re
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import avail2
import battle
import equip
import plan as P
import route2
import rules

OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
ENTRY = {7: (7, 12)}
CHAIN = [7, 9, 10, 12, 11, 15, 58, 13, 14, 23, 21, 16, 17, 22, 24, 20, 19, 18,
         25, 48, 26, 233, 27, 59, 60, 28, 61, 31, 32, 33]

ITEM_VALUE = {"红宝石": 3.0, "蓝宝石": 2.0, "生命上限": 1.5, "黄钥匙": 2.0, "蓝钥匙": 4.0}
KEY_COST = 2.0
STEP_COST = 0.05


def load(mid):
    p = os.path.join(MAPS, "%03d.json" % mid)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def ungated(pg):
    c = pg.get("cond") or {}
    return not (c.get("switch1_valid") or c.get("switch2_valid") or c.get("variable_valid"))


def transfer_targets(mid):
    d = load(mid)
    res = []
    for e in d["events"].values():
        for pg in e["pages"]:
            if not ungated(pg):
                continue
            for c in pg["commands"]:
                p = c.get("params") or []
                if c["code"] == 201 and len(p) > 3 and p[1]:
                    res.append((e["x"], e["y"], p[1], (p[2], p[3])))
    return res


def marginal_values(atk, dfn, sample):
    """HP saved per +1 atk / +1 def, averaged over sample monsters."""
    if not sample:
        return 0.0, 0.0
    va = vd = 0.0
    for eid in sample:
        cur = rules.damage(eid, atk, dfn)
        va += max(0.0, cur - rules.damage(eid, atk + 1, dfn))
        vd += max(0.0, cur - rules.damage(eid, atk, dfn + 1))
    return va / len(sample), vd / len(sample)


def potion_need_loss(pages):
    """Some flasks carry a condition like maxhp-hp>=50."""
    import re
    for pg in pages:
        for c in pg.get("commands") or []:
            pr = c.get("params") or []
            if c.get("code") == 111 and len(pr) > 1 and isinstance(pr[1], str):
                m = re.search(r">=\s*(\d+)", pr[1])
                if m and "maxhp" in pr[1]:
                    return int(m.group(1))
    return 0


def potion_usable(add, hp, maxhp, need=0):
    return (maxhp - hp) >= need


def item_value(name):
    base = name.split(":")[0]
    v = ITEM_VALUE.get(base, 1.0)
    try:
        val = int(name.split(":")[1])
    except Exception:
        val = 1
    if base in ("红宝石", "蓝宝石") and val < 3:
        v = v * val / 3.0
    return v


def remain_bonus(remain):
    return 1.0 + 0.05 * remain


def monster_value(eid):
    e = DB["Enemies"][eid]
    return 1.0 + (e.get("gold") or 0) * 0.4 + (e.get("exp") or 0) * 0.2


def adj_goals(mid, d, pos, doors):
    out = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = (pos[0] + dx, pos[1] + dy)
        if n in doors:
            continue
        if P.passable(mid, d, *n):
            out.append(n)
    return out or [pos]


def try_route(mid, d, cur, pos, doors, alive, keys, avoid=(), adjacent=True, allow_open=True, doorkey=None):
    """Returns (arrows, crossed, hp_cost, opened_door, goal) or None."""
    doorkey = doorkey or {}
    goals = adj_goals(mid, d, pos, doors) if adjacent else [pos]
    best = None
    for g in goals:
        r = route2.route(mid, d, cur, g, doors, alive, avoid)
        if r is None and avoid:
            r = route2.route(mid, d, cur, g, doors, alive, ())
        if r is None:
            continue
        cost = sum(max(0, alive.get(cp, 0)) for cp in r[2])
        if best is None or (cost, len(r[0])) < best[0]:
            best = ((cost, len(r[0])), r, g)
    if best is not None:
        r = best[1]
        cost = sum(max(0, alive.get(cp, 0)) for cp in r[2])
        return r[0], r[2], cost, None, best[2], r[1]
    r = route2.route(mid, d, cur, pos, doors, alive, avoid)
    opened = None
    if r is None and keys and allow_open:
        r2 = route2.route(mid, d, cur, pos, set(), alive, avoid)
        if r2 is not None:
            crossed_doors = [t for t in r2[1] if t in doors]
            need = {}
            for dd in crossed_doors:
                c = doorkey.get(dd)
                if c:
                    need[c] = need.get(c, 0) + 1
            ok_keys = all(keys.get(c, 0) >= n for c, n in need.items())
            if ok_keys:
                r = r2
                opened = crossed_doors
    if r is None:
        return None
    ar, seq, crossed = r
    cost = sum(max(0, alive.get(cp, 0)) for cp in crossed)
    return ar, crossed, cost, opened, pos, seq


def main():
    argv = sys.argv[1:]
    chain = CHAIN
    nums = [a for a in argv if not a.startswith("--")]
    if len(nums) >= 2:
        order = avail2.story_maps()
        chain = order[int(nums[0]):int(nums[0]) + int(nums[1])]
    print("chain", len(chain), chain[:6], flush=True)
    st = dict(atk=2, dfn=1, hp=200, maxhp=200, sp=100, maxsp=100, gold=0, exp=0,
              keys={"黄": 5, "蓝": 1, "红": 0, "绿": 0})
    for a in argv:
        for k, f in (("--atk=", "atk"), ("--def=", "dfn"), ("--hp=", "hp"),
                     ("--maxhp=", "maxhp"), ("--gold=", "gold")):
            if a.startswith(k):
                st[f] = int(a.split("=")[1])
    maxcost = 150
    maxfight = 150
    stopatk = 99
    stopdef = 99
    keep = 1.0
    for a in argv:
        if a.startswith("--maxcost="):
            maxcost = int(a.split("=")[1])
        if a.startswith("--maxfight="):
            maxfight = int(a.split("=")[1])
        if a.startswith("--stopatk="):
            stopatk = int(a.split("=")[1])
        if a.startswith("--stopdef="):
            stopdef = int(a.split("=")[1])
        if a.startswith("--keep="):
            keep = float(a.split("=")[1])
    frag = {"atk": 0, "dfn": 0}
    detail = []
    LEFTOVER = []
    total = 0
    prev_dst = None
    for midx, mid in enumerate(chain):
        d = load(mid)
        if not d:
            continue
        doors = {(e["x"], e["y"]) for e in d["events"].values() if ("门" in e["name"]) and ("机关" not in e["name"])}
        door_color = {}
        for e in d["events"].values():
            for k, c in (("黄门", "黄"), ("蓝门", "蓝"), ("红门", "红"), ("绿门", "绿")):
                if e["name"].startswith(k):
                    door_color[(e["x"], e["y"])] = c
        items, mons, pots, mpots = [], [], [], []
        for e in d["events"].values():
            n, pos = e["name"], (e["x"], e["y"])
            if n.startswith(("生命上限", "红宝石", "蓝宝石", "黄钥匙", "蓝钥匙")):
                items.append((n, pos))
            elif n.startswith("血瓶"):
                try:
                    v = int(n.split(":")[1])
                except Exception:
                    v = 50
                pots.append((v, pos, potion_need_loss(e["pages"])))
            elif n.startswith("魔法瓶"):
                try:
                    v = int(n.split(":")[1])
                except Exception:
                    v = 30
                mpots.append((v, pos))
            elif n.startswith("怪物"):
                try:
                    mons.append((int(n[2:5]), pos))
                except ValueError:
                    pass
        nxt = transfer_targets(mid)
        nxt = nxt[0] if nxt else None
        start = ENTRY.get(mid) or prev_dst
        if start is None:
            for tt in transfer_targets(mid):
                pass
            import gates as _g
            try:
                _G = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
                for tt in _G["transfers"]:
                    if tt["to"] == mid and tt.get("to_at"):
                        start = tuple(tt["to_at"])
                        break
            except Exception:
                pass
        if not start or not P.passable(mid, d, *start):
            start = (1, 1)
            for y in range(d["h"]):
                for x in range(d["w"]):
                    if P.passable(mid, d, x, y):
                        start = (x, y)
                        break
                else:
                    continue
                break
        init_hp, init_maxhp = st["hp"], st["maxhp"]
        cur, steps, log = start, 0, []
        pot_pos = {p: (v, need) for v, p, need in pots}
        inv = []
        alive = {pos: rules.damage(eid, st["atk"], st["dfn"]) for eid, pos in mons}
        eid_at = {pos: eid for eid, pos in mons}

        def commit(ar, crossed, opened, target=None, pot_pos=None, purpose=None):
            nonlocal cur, steps
            for _dd in (opened if isinstance(opened, list) else ([opened] if opened else [])):
                c = door_color.get(_dd)
                if c and st["keys"].get(c, 0) > 0:
                    st["keys"][c] -= 1
                    doors.discard(_dd)
                    log.append(("开门(%s)%s" % (c, (" 为" + purpose) if purpose else ""), _dd, "", st["hp"]))
            for cp in crossed:
                if pot_pos and cp in pot_pos:
                    add_p, need_p = pot_pos[cp]
                    if not potion_usable(add_p, st["hp"], st["maxhp"], need_p):
                        continue
                    if st["hp"] + add_p > st["maxhp"]:
                        continue
                    pot_pos.pop(cp)
                    before_p = st["hp"]
                    st["hp"] = min(st["maxhp"], st["hp"] + add_p)
                    log.append(("踩血瓶+%d" % add_p, cp, "", before_p, st["hp"]))
                    pots[:] = [it for it in pots if it[1] != cp]
                dm = alive.pop(cp, 0)
                before = st["hp"]
                st["hp"] = min(st["maxhp"], st["hp"] - dm)
                eid = eid_at.get(cp)
                if eid is not None:
                    st["gold"] += DB["Enemies"][eid].get("gold") or 0
                    if cp == target:
                        continue
                    log.append(("途中战斗 " + str(DB["Enemies"][eid].get("name", eid)).split(":")[0] + " -%d" % dm,
                                cp, "", before, st["hp"]))
            steps += len(ar)

        for _ in range(400):
            stopping = st["atk"] >= stopatk and st["dfn"] >= stopdef
            if stopping and (st["hp"] >= 0.6 * st["maxhp"] or not pots):
                log.append(("=== 到此可收工：属性达标，直接进下一图 ===", (0, 0), "", st["hp"]))
                break
            cands = []
            goal_list = [] if stopping else [(n, p, "item") for n, p in items]
            goal_list += [("血瓶+%d" % v, p, "pot") for v, p, _n in pots]
            goal_list += [("战斗 " + str(DB["Enemies"][eid].get("name", eid)).split(":")[0], p, "mon") for eid, p in mons if p in alive]
            if not goal_list:
                break
            for name, pos, kind in goal_list:
                avoid = {p for v, p, _n in pots if p != pos}
                _completes = False
                if kind == "item" and name.startswith(("红宝石", "蓝宝石")):
                    _base = name.split(":")[0]
                    try:
                        _cnt = int(name.split(":")[1])
                    except Exception:
                        _cnt = 1
                    _k = "atk" if _base == "红宝石" else "dfn"
                    _completes = frag[_k] + _cnt >= 3
                alive_pf = {p: (10 ** 9 if v > maxfight else v) for p, v in alive.items()}
                if kind == "mon" or _completes:
                    alive_pf = alive
                _open_ok = kind == "item" and name.split(":")[0] in (
                    "红宝石", "蓝宝石", "生命上限", "黄钥匙", "蓝钥匙")
                r = try_route(mid, d, cur, pos, doors, alive_pf, st["keys"], avoid,
                              adjacent=(kind in ("item", "pot")), allow_open=_open_ok,
                              doorkey=door_color)
                if not r:
                    continue
                ar, crossed, cost, opened, goal, seq = r
                if opened:
                    cost += KEY_COST
                if kind == "pot":
                    if st["hp"] >= keep * st["maxhp"]:
                        continue
                    add = int(name.split("+")[1])
                    if not potion_usable(add, st["hp"], st["maxhp"]):
                        continue
                    useful = min(add, st["maxhp"] - st["hp"])
                    if useful <= 0 or useful < 0.5 * add:
                        continue
                    val = 4.0 * useful / st["maxhp"]
                elif kind == "mon":
                    eid = eid_at.get(pos)
                    val = monster_value(eid) if eid else 1.0
                    cost += max(0, alive.get(pos, 0))
                else:
                    base_val = item_value(name)
                    if name.startswith(("红宝石", "蓝宝石")):
                        va, vd = marginal_values(st["atk"], st["dfn"],
                                                 [e for e, p in mons][:8] or [2])
                        per = va if name.startswith("红宝石") else vd
                        try:
                            cnt = int(name.split(":")[1])
                        except Exception:
                            cnt = 1
                        future = max(1, (len(chain) - midx) * 8)
                        val = per * cnt / 3.0 * future
                        kk = "atk" if name.startswith("红宝石") else "dfn"
                        if frag[kk] + cnt >= 3:
                            val *= 3.0  # completes a stat point: worth much more
                    else:
                        val = base_val * remain_bonus(len(chain) - midx)
                if kind == "item" and cost > maxcost:
                    _base = name.split(":")[0]
                    if _base not in ("红宝石", "蓝宝石"):
                        continue
                    try:
                        _cnt = int(name.split(":")[1])
                    except Exception:
                        _cnt = 1
                    _k = "atk" if _base == "红宝石" else "dfn"
                    if frag[_k] + _cnt < 3:
                        continue
                if cost >= st["hp"] - 0.05 * st["maxhp"]:
                    continue

                score = val / (cost + len(ar) * STEP_COST + 0.1)
                if cost > 0.25 * st["maxhp"]:
                    score *= 0.45
                cands.append((score, name, pos, kind, ar, crossed, opened, goal, seq))
            if not cands:
                break
            cands.sort(reverse=True)
            chosen = None
            for cd in cands:
                hp_sim = st["hp"]
                okd = True
                for t in cd[6] if False else cd[8]:
                    if t in alive:
                        hp_sim -= max(0, alive[t])
                        if hp_sim <= 0:
                            okd = False
                            break
                if okd:
                    chosen = cd
                    break
            if chosen is None:
                break
            score, name, pos, kind, ar, crossed, opened, goal, seq = chosen
            hp0 = st["hp"]
            steps += len(seq)
            if opened:
                for dd in (opened if isinstance(opened, list) else [opened]):
                    c = door_color.get(dd)
                    if c and st["keys"].get(c, 0) > 0:
                        st["keys"][c] -= 1
                        doors.discard(dd)
                        log.append(("开门(%s) 为%s" % (c, name), dd, "", st["hp"]))
            prev_t = cur
            seg = ""
            target_before = None

            def arrow_between(a, b):
                for _k, (_dx, _dy, _arr) in route2.DIRS.items():
                    if (a[0] + _dx, a[1] + _dy) == b:
                        return _arr
                return ""

            for t in seq:
                arr = arrow_between(prev_t, t)
                if not arr:
                    continue
                seg += arr
                if t in alive:
                    if t == pos and kind == "mon":
                        target_before = st["hp"]
                    else:
                        before = st["hp"]
                        dm = alive.pop(t)
                        st["hp"] = min(st["maxhp"], st["hp"] - dm)
                        eid = eid_at.get(t)
                        if eid is not None:
                            st["gold"] += DB["Enemies"][eid].get("gold") or 0
                            st["exp"] = st.get("exp", 0) + (DB["Enemies"][eid].get("exp") or 0)
                            log.append(("战斗 " + str(DB["Enemies"][eid].get("name", eid)).split(":")[0]
                                        + " -%d" % dm, t, seg, before, st["hp"]))
                            seg = ""
                if t in pot_pos and t != pos and st["hp"] + pot_pos[t][0] <= st["maxhp"]:
                    add_w, need_w = pot_pos[t]
                    if potion_usable(add_w, st["hp"], st["maxhp"], need_w) and st["hp"] < st["maxhp"]:
                        before = st["hp"]
                        pot_pos.pop(t)
                        pots[:] = [it for it in pots if it[1] != t]
                        st["hp"] = min(st["maxhp"], st["hp"] + add_w)
                        print("POTCROSS", t, add_w, before, st["hp"], flush=True)
                        log.append(("血瓶+%d" % add_w, t, seg, before, st["hp"]))
                        seg = ""
                prev_t = t
            final_seg = seg
            if kind == "mon":
                dm = alive.pop(pos, 0)
                before = target_before if target_before is not None else st["hp"]
                st["hp"] = min(st["maxhp"], st["hp"] - dm)
                eid = eid_at.get(pos)
                if eid is not None:
                    st["gold"] += DB["Enemies"][eid].get("gold") or 0
                log.append((name + (" -%d" % dm if dm >= 0 else " +%d" % (-dm)), pos, final_seg, before, st["hp"]))
            elif kind == "pot":
                add_p, need_p = pot_pos.pop(pos, (0, 0))
                if add_p and potion_usable(add_p, st["hp"], st["maxhp"], need_p) and st["hp"] < st["maxhp"]:
                    before = st["hp"]
                    st["hp"] = min(st["maxhp"], st["hp"] + add_p)
                    log.append(("血瓶+%d" % add_p, pos, final_seg, before, st["hp"]))
                    pots[:] = [it for it in pots if it[1] != pos]
                else:
                    pot_pos[pos] = (add_p, need_p)
            else:
                if name.startswith("血瓶"):
                    add_p, need_p = pot_pos.pop(pos, (0, 0))
                    if add_p and potion_usable(add_p, st["hp"], st["maxhp"], need_p) and st["hp"] < st["maxhp"]:
                        before = st["hp"]
                        st["hp"] = min(st["maxhp"], st["hp"] + add_p)
                        log.append(("血瓶+%d" % add_p, pos, final_seg, before, st["hp"]))
                    pots[:] = [it for it in pots if it[1] != pos]
                else:
                    log.append((name, pos, final_seg, st["hp"]))
            cur = goal
            if kind == "item":
                items = [it for it in items if it[1] != pos]
                base = name.split(":")[0]
                try:
                    val = int(name.split(":")[1])
                except Exception:
                    val = 1
                if base in ("红宝石", "蓝宝石"):
                    k = "atk" if base == "红宝石" else "dfn"
                    frag[k] += val
                    while frag[k] >= 3:
                        frag[k] -= 3
                        st[k] += 1
                elif base == "生命上限":
                    st["maxhp"] += val
                    st["hp"] = min(st["maxhp"], st["hp"] + val)
                elif base in ("黄钥匙", "蓝钥匙"):
                    st["keys"]["黄" if base == "黄钥匙" else "蓝"] += val
                alive = {p: rules.damage(eid_at[p], st["atk"], st["dfn"]) for p in list(alive)}
            elif kind == "pot":
                pots = [it for it in pots if it[1] != pos]
                pot_pos.pop(pos, None)
                add = int(name.split("+")[1])
                st["hp"] = min(st["maxhp"], st["hp"] + add)
            log[-1] = (log[-1][0], log[-1][1], log[-1][2], st["hp"])
        for _ in range(2):
            if not pots or st["hp"] >= st["maxhp"]:
                break
            pots.sort(key=lambda it: abs(it[1][0] - cur[0]) + abs(it[1][1] - cur[1]))
            v, pp, need = pots[0]
            if not potion_usable(v, st["hp"], st["maxhp"], need):
                break
            rr = try_route(mid, d, cur, pp, doors, alive, st["keys"], adjacent=True)
            if not rr:
                break
            a2, c2, cost2, op2, goal2, seq2 = rr
            if st["hp"] - cost2 <= 0:
                break
            st["hp"] = min(st["maxhp"], st["hp"] - cost2)
            for cp in c2:
                alive.pop(cp, None)
            before_p = st["hp"]
            st["hp"] = min(st["maxhp"], st["hp"] + v)
            pot_pos.pop(pp, None)
            pots[:] = [it for it in pots if it[1] != pp]
            log.append(("血瓶+%d" % v, pp, a2, before_p, st["hp"]))
            cur = goal2
            steps += len(a2)
        # grab a remaining flask right before leaving, if it heals
        if pots and st["hp"] < st["maxhp"]:
            pot = max(pots, key=lambda it: it[0])
            if potion_usable(pot[0], st["hp"], st["maxhp"], pot[2]):
                before_e = st["hp"]
                st["hp"] = min(st["maxhp"], st["hp"] + pot[0])
                log.append(("血瓶+%d" % pot[0], pot[1], "", before_e, st["hp"]))
                pots[:] = [it for it in pots if it[1] != pot[1]]
        if nxt:
            r = try_route(mid, d, cur, (nxt[0], nxt[1]), doors, alive, st["keys"], adjacent=False)
            if r is None or st["hp"] - r[2] <= 0:
                doors_nm = set(doors) | set(alive)
                r2 = route2.route(mid, d, cur, (nxt[0], nxt[1]), doors_nm, {})
                r = (r2[0], r2[1], 0, None, (nxt[0], nxt[1])) if r2 else None
            if r and st["hp"] - r[2] > 0:
                ar, crossed, cost, opened, goal, seq = r
                wx, wy = cur
                seg_e = ""
                for ch in ar:
                    if ch not in "←→↑↓":
                        continue
                    dx, dy = {"←": (-1, 0), "→": (1, 0), "↑": (0, -1), "↓": (0, 1)}[ch]
                    wx, wy = wx + dx, wy + dy
                    if (wx, wy) in pot_pos:
                        add_e, need_e = pot_pos[(wx, wy)]
                        if potion_usable(add_e, st["hp"], st["maxhp"], need_e) and st["hp"] < st["maxhp"]:
                            pot_pos.pop((wx, wy))
                            before_e = st["hp"]
                            st["hp"] = min(st["maxhp"], st["hp"] + add_e)
                            if before_e < st["maxhp"]:
                                log.append(("血瓶+%d" % add_e, (wx, wy), seg_e, before_e, st["hp"]))
                                seg_e = ""
                        pots[:] = [it for it in pots if it[1] != (wx, wy)]
                    seg_e += ch
                commit(ar, crossed, opened)
                log.append(("出口→图%d" % nxt[2], (nxt[0], nxt[1]), ar, st["hp"]))
                prev_dst = nxt[3]
        st["hp"] = max(0, st["hp"])
        left = []
        for nm, ppos in items:
            left.append({"kind": "item", "name": nm, "pos": ppos})
        for v, ppos, _n in pots:
            left.append({"kind": "pot", "name": "血瓶+%d" % v, "pos": ppos})
        for ppos, dm in alive.items():
            eid = eid_at.get(ppos)
            left.append({"kind": "mon", "name": str(DB["Enemies"][eid].get("name", eid)).split(":")[0],
                         "pos": ppos, "damage": dm, "eid": eid})
        LEFTOVER.append({"map": mid, "name": d["name"], "left": left,
                         "atk": st["atk"], "dfn": st["dfn"]})
        total += steps
        detail.append((mid, d["name"], steps, log, st["hp"], st["maxhp"], st["atk"], st["dfn"], init_hp, init_maxhp))
        print("图%-3d %-12s 步数%-4d HP %d/%d 攻%d 防%d 金%d 经验%d 钥匙%s" % (
            mid, d["name"][:10], steps, st["hp"], st["maxhp"], st["atk"], st["dfn"],
            st["gold"], st.get("exp", 0), st["keys"]))
    print("总步数", total, "结束", {k: st[k] for k in ("atk", "dfn", "hp", "maxhp", "gold")})
    tag = "%d-%d" % (detail[0][0], detail[-1][0]) if detail else "route"
    ROUTES = os.path.join(OUT, "routes")
    os.makedirs(ROUTES, exist_ok=True)
    lines = ["# 路线明细", ""]
    hp_run = None
    for mid, name, steps, log, hp, mhp, atk, dfn, init_hp, init_maxhp in detail:
        lines.append("## 图%d %s（%d 步）" % (mid, name, steps))
        if hp_run is None:
            hp_run = init_hp
        cur_max = init_maxhp
        for entry in log:
            label, pos, ar = entry[0], entry[1], entry[2]
            before = hp_run
            mp = re.search(r"血瓶\+(\d+)", label)
            mb = re.search(r"战斗.*?-(\d+)", label)
            mM = re.search(r"生命上限:(\d+)", label)
            if mp:
                hp_run = min(cur_max, hp_run + int(mp.group(1)))
            elif mb:
                hp_run = max(0, hp_run - int(mb.group(1)))
            elif mM:
                v = int(mM.group(1))
                cur_max += v
                hp_run = min(cur_max, hp_run + v)
            if hp_run == before:
                hp_txt = "HP→%d/%d" % (hp_run, cur_max)
            else:
                hp_txt = "HP %d/%d→%d/%d" % (before, cur_max, hp_run, cur_max)
            lines.append("- %-18s %-8s %-20s %s" % (label, str(pos), ar, hp_txt))
        lines.append("- 结束 HP %d/%d 攻%d 防%d" % (hp, mhp, atk, dfn))
        lines.append("")
    open(os.path.join(ROUTES, "route_%s.md" % tag), "w", encoding="utf-8").write("\n".join(lines))
    open(os.path.join(OUT, "chapter1_detail.md"), "w", encoding="utf-8").write("\n".join(lines))
    color = [("红宝石", "#ff6b6b"), ("蓝宝石", "#6bb6ff"), ("生命上限", "#6be08a"),
             ("钥匙", "#ffd166"), ("血瓶", "#ff8fd1"), ("魔法瓶", "#8fd3ff"),
             ("战斗", "#ffa94d"), ("打", "#ffa94d"), ("开门", "#ffe066"),
             ("出口", "#b197fc")]
    def col(label):
        for k, c in color:
            if label.startswith(k) or k in label[:3]:
                return c
        return "#e8ecf4"
    h = ["<!doctype html><meta charset='utf-8'>",
         "<title>路线明细</title>",
         "<style>body{background:#12151c;color:#e8ecf4;font:14px/1.7 system-ui;padding:14px}",
         "h2{color:#8fd3ff;font-size:16px;margin:18px 0 6px}",
         "table{border-collapse:collapse;width:100%}",
         "td{border-bottom:1px solid #232a38;padding:3px 6px;vertical-align:top}",
         ".ar{font-family:monospace;color:#9aa7bd;letter-spacing:1px}",
         ".hp{color:#7fe0a0;white-space:nowrap}</style>"]
    for mid, name, steps, log, hp, mhp, atk, dfn, init_hp, init_maxhp in detail:
        h.append("<h2>图%d %s（%d 步）</h2><table>" % (mid, name, steps))
        run2 = None
        for entry in log:
            label, ar = entry[0], entry[2]
            if run2 is None:
                run2 = entry[3] if len(entry) > 3 else hp
            before2 = run2
            mb2 = re.search(r"战斗.*?-(\d+)", label)
            mp2 = re.search(r"血瓶\+(\d+)", label)
            if mp2:
                run2 = min(mhp, run2 + int(mp2.group(1)))
            elif mb2:
                run2 = max(0, run2 - int(mb2.group(1)))
            hp_txt = ("→ %d" % run2) if run2 == before2 else ("%d → %d" % (before2, run2))
            h.append("<tr><td style='color:%s'>%s</td><td class='ar'>%s</td><td class='hp'>%s</td></tr>"
                     % (col(label), label, ar, hp_txt))
        h.append("<tr><td colspan='3' class='hp'>结束 HP %d/%d　攻 %d　防 %d</td></tr></table>" % (hp, mhp, atk, dfn))
    open(os.path.join(ROUTES, "route_%s.html" % tag), "w", encoding="utf-8").write("\n".join(h))
    open(os.path.join(OUT, "chapter1_detail.html"), "w", encoding="utf-8").write("\n".join(h))
    for rec in LEFTOVER:
        for x in rec["left"]:
            if x["kind"] == "mon" and x.get("eid") is not None:
                x["damage_now"] = rules.damage(x["eid"], st["atk"], st["dfn"])
    lo_dir = os.path.join(OUT, "leftovers")
    os.makedirs(lo_dir, exist_ok=True)
    for rec in LEFTOVER:
        with open(os.path.join(lo_dir, "map%03d.json" % rec["map"]), "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "leftovers.json"), "w", encoding="utf-8") as fh:
        json.dump(LEFTOVER, fh, ensure_ascii=False, indent=1)
    print("leftovers written")
    print("detail written")


if __name__ == "__main__":
    main()
