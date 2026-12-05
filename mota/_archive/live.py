"""Combat advisor: reachable monsters on current and adjacent maps."""
import json
import os
import sys
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import plan as P
import rules

def _find_game():
    env = os.environ.get("DSH_GAME_DIR")
    cands = []
    if env:
        cands.append(env)
    bases = [os.getcwd(), HERE]
    exe = getattr(sys, "executable", "")
    if exe:
        bases.append(os.path.dirname(exe))
    for base in bases:
        cfg = os.path.join(base, "config.json")
        if os.path.exists(cfg):
            try:
                with open(cfg, "r", encoding="utf-8") as f:
                    c = json.load(f)
                if c.get("game_dir"):
                    cands.append(str(c["game_dir"]))
            except Exception:
                pass
    cands.append(r"C:\Users\wsc\Desktop\永不复苏2.0正式版")
    for c in cands:
        try:
            if os.path.exists(os.path.join(c, "Game.exe")):
                return c
        except Exception:
            pass
    return cands[-1]


GAME = _find_game()
SHOW_BEST = False
STATE = os.path.join(GAME, "dsh_state.json")
NEXT = os.path.join(GAME, "dsh_next.txt")

ARROW = {(1, 0): "→", (-1, 0): "←", (0, 1): "↓", (0, -1): "↑"}
DB = macro.DB
GATES = json.load(open(os.path.join(HERE, "out", "gates.json"), encoding="utf-8"))["transfers"]
CACHE_FILE = os.path.join(HERE, "out", "map_monsters_cache.json")
try:
    CACHE = json.load(open(CACHE_FILE, encoding="utf-8"))
except Exception:
    CACHE = {}
OPEN_DOORS = set()
BLOCKED = set()
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
SLOT_NAME = ["1", "2", "3", "4", "5", "6"]

SKILLS = {}
try:
    _es = json.load(open(os.path.join(HERE, "out", "enemy_skills.json"), encoding="utf-8"))
    _se = json.load(open(os.path.join(HERE, "out", "skill_effects.json"), encoding="utf-8"))
    for _eid, _ids in _es.items():
        _names = []
        for _sid in _ids:
            _row = _se.get(str(_sid)) or {}
            _nm = str(_row.get("name") or "").split(":")[0]
            if _nm:
                _names.append(_nm)
        if _names:
            SKILLS[_eid] = _names
except Exception:
    SKILLS = {}


def read_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return None


def dwidth(s):
    n = 0
    for ch in str(s):
        n += 2 if ord(ch) > 127 else 1
    return n


def pad(s, width):
    s = str(s)
    return s + " " * max(0, width - dwidth(s))


def keys_of(st):
    ks = st.get("keys") or st.get("items") or {}
    out = {"黄": 0, "蓝": 0, "红": 0, "绿": 0}
    for name, n in ks.items():
        nm = str(name)
        if "钥匙" not in nm:
            continue
        for c in ("黄", "蓝", "红", "绿"):
            if c in nm:
                out[c] = n
    return out


COMP_FILE = os.path.join(HERE, "out", "monster_comp.json")
try:
    COMP = json.load(open(COMP_FILE, encoding="utf-8"))
except Exception:
    COMP = {}


def armor_red(armor):
    r = (armor or 0) * 0.06
    return r / (1.0 + r) if r > 0 else r


def learn_comp(st):
    atk = int(st.get("atk", 0))
    dfn = int(st.get("defv", 0))
    armor = float(st.get("armor") or 0)
    ms = 1.0 - armor_red(armor)
    for row in (st.get("mobdmg") or []):
        try:
            eid = int(row.get("eid", -1))
            times = int(row.get("times", 0))
            dmg = int(row.get("dmg", 0))
            ea = int(row.get("ea", 0))
            em = float(row.get("em") or 1)
            mp = float(row.get("mp") or 1)
        except Exception:
            continue
        if eid <= 0 or times <= 0 or dmg < 0:
            continue
        phys = max(ea - dfn, 0) * ms * mp * em
        poison = dmg / float(times) - phys
        ent = DB["Enemies"][eid] or {}
        edf0 = int(ent.get("pdef") or 0)
        ehp0 = int(ent.get("maxhp") or 1)
        rounds0 = max(1, int(-(-ehp0 // max(atk - edf0, 1))))
        COMP[str(eid)] = {"ea": ea, "edf": edf0, "ehp": ehp0,
                          "em": em, "mp": mp, "poison": poison,
                          "times0": times, "rounds0": rounds0, "dmg0": dmg}
    try:
        json.dump(COMP, open(COMP_FILE, "w", encoding="utf-8"))
    except Exception:
        pass


def comp_damage(eid, atk, defv, armor, hitrate, hp, maxhp):
    c = COMP.get(str(eid))
    if not c:
        return None
    edf = c.get("edf") or 0
    ehp = c.get("ehp") or 1
    per = max(atk - edf, 1) * (hitrate if hitrate and hitrate > 0 else 1.0)
    rounds = max(1, int(-(-ehp // per)))
    ms = 1.0 - armor_red(armor)
    phys = max(c.get("ea", 0) - defv, 0) * ms * (c.get("mp") or 1) * (c.get("em") or 1)
    poison = c.get("poison") or 0
    t0 = c.get("times0") or rounds
    r0 = c.get("rounds0") or rounds
    times = max(1.0, t0 * rounds / float(r0))
    return int(round(times * (phys + poison)))


def monster_id(name):
    tail = str(name)[-3:]
    return int(tail) if tail.isdigit() else None


def verdict_of(dmg, hp, maxhp, eatk=None, pdef=None):
    if dmg is None or dmg >= 9999999999999 or dmg <= -9999999999999:
        return ("破不了防", "????", 4)
    if eatk is not None and pdef is not None and eatk <= pdef and dmg <= 0:
        return ("未破防", ("+%d" % (-dmg)) if dmg < 0 else "0", 5)
    ratio = float(dmg) / hp if hp else 0
    if ratio <= 0:
        return ("无伤", ("+%d" % (-dmg)) if dmg < 0 else "0", 0)
    if ratio < 1.0 / 3.0:
        return ("可杀", str(dmg), 1)
    if ratio < 2.0 / 3.0:
        return ("警告", str(dmg), 2)
    if ratio < 1.0:
        return ("危险", str(dmg), 3)
    return ("无法战胜", str(dmg), 4)


def reach_map(mid, start, keys):
    """Flood fill from start; return (map data, monsters dict, dist dict)."""
    d = macro.load(mid)
    doors, door_color, mons, items, pots = macro.scan(d)
    locked = set(p for p, c in door_color.items() if keys.get(c, 0) <= 0) - OPEN_DOORS
    dist = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        for dx, dy in DIRS:
            n = (cur[0] + dx, cur[1] + dy)
            if n in dist or n in locked or n in BLOCKED:
                continue
            if not P.passable(mid, d, *n):
                continue
            dist[n] = dist[cur] + 1
            q.append(n)
    return d, mons, dist


def monster_lines(mid, start, mons, dist, keys, atk, dfn, armor, miss, hp, maxhp, regen=0.0, hitrate=1.0):
    d = macro.load(mid)
    doors, color, _m, _i, _p = macro.scan(d)
    locked = set(p2 for p2, c in color.items() if keys.get(c, 0) <= 0) - OPEN_DOORS
    blocks = set(mons)
    seen = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        for dx, dy in DIRS:
            nb = (cur[0] + dx, cur[1] + dy)
            if nb in seen or nb in locked or nb in blocks or nb == start:
                continue
            if not P.passable(mid, d, *nb):
                continue
            seen[nb] = seen[cur] + 1
            q.append(nb)
    out = []
    for pos, eid in mons.items():
        if eid is None or eid >= len(DB["Enemies"]) or not DB["Enemies"][eid]:
            continue
        best = None
        for dx, dy in DIRS:
            nb = (pos[0] + dx, pos[1] + dy)
            dd = seen.get(nb)
            if dd is None:
                continue
            if best is None or dd < best:
                best = dd
        if best is None:
            continue
        edef = (DB["Enemies"][eid] or {}).get("pdef") or 0
        dmg = None if atk <= edef else rules.damage(eid, atk, dfn, armor, miss, regen, hitrate)
        out.append((best + 1, pos, eid, dmg))
    out.sort(key=lambda x: x[0])
    return out


def gear_row(gid):
    if 0 < gid < len(DB["Weapons"]) and DB["Weapons"][gid]:
        return DB["Weapons"][gid]
    return None


def gear_name(gid):
    row = gear_row(gid)
    return str((row or {}).get("name") or gid).split(":")[0]


LEARN_FILE = os.path.join(HERE, "out", "gear_stats.json")
try:
    LEARN = json.load(open(LEARN_FILE, encoding="utf-8"))
except Exception:
    LEARN = {}


def save_learn():
    try:
        json.dump(LEARN, open(LEARN_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass


def learn_from(st):
    last = LEARN.get("last_equips")
    equips = st.get("equips") or []
    atk = int(st.get("atk", 0))
    dfn = int(st.get("defv", 0))
    if last:
        pe = last.get("equips") or []
        pa, pd = last.get("atk"), last.get("def")
        diff = [i for i in range(min(len(pe), len(equips))) if pe[i] != equips[i]]
        if len(diff) == 1 and pa is not None and pd is not None:
            i = diff[0]
            old = pe[i] if pe[i] and pe[i] > 0 else 0
            new = equips[i] if equips[i] and equips[i] > 0 else 0
            da, dd = atk - pa, dfn - pd
            if new and not old and (da or dd):
                LEARN[str(new)] = {"atk": da, "def": dd}
            elif old and not new and (da or dd):
                LEARN[str(old)] = {"atk": -da, "def": -dd}
            save_learn()
    LEARN["last_equips"] = {"equips": equips, "atk": atk, "def": dfn}
    save_learn()


def tag_value(gid, tags):
    row = gear_row(gid)
    if not row:
        return 0
    total = row.get("atk") or 0
    for part in str(row.get("name") or "").split(":")[1:]:
        letter = part[0].upper() if part else ""
        if letter in tags:
            try:
                total += int(float(part[1:]))
            except ValueError:
                pass
    return total


def gear_atk(gid):
    v = LEARN.get(str(gid), {}).get("atk")
    return v if v is not None else 0


def gear_taken(gid):
    row = gear_row(gid)
    if not row:
        return 0.0
    for part in str(row.get("name") or "").split(":")[1:]:
        if part[:2].upper() == "SR":
            try:
                return float(part[2:])
            except ValueError:
                return 0.0
    return 0.0


def gear_pdef(gid):
    v = LEARN.get(str(gid), {}).get("def")
    return v if v is not None else 0


def gear_speed(gid):
    row = gear_row(gid)
    if not row:
        return 0
    for part in str(row.get("name") or "").split(":")[1:]:
        if part[:1].upper() == "C":
            try:
                return int(float(part[1:]))
            except ValueError:
                return 0
    return 0


def rounds_for(eid, atk, hitrate=1.0):
    e = DB["Enemies"][eid] or {}
    edef = e.get("pdef") or 0
    ehp = e.get("maxhp") or 1
    per = max(atk - edef, 1) * (hitrate if hitrate and hitrate > 0 else 1.0)
    return max(1, int(-(-ehp // per)))


def suggest(st, eid, atk, dfn, hp, actual=None, hitrate=1.0):
    equips = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
    slots = int(st.get("slots") or 2)
    owned = [g for g in ((st.get("weapons") or []) + (st.get("armors") or [])) if gear_row(g)]
    used = set(equips)
    r0 = rounds_for(eid, atk, hitrate)
    base = float(actual) if actual is not None else float(rules.raw(eid, atk, dfn))
    empty = [i for i in range(len(equips)) if i < slots and equips[i] == 0]
    if empty:
        best = None
        for g in owned:
            if g in used or not gear_row(g):
                continue
            n_atk = atk + gear_atk(g)
            dmg = base * rounds_for(eid, n_atk, hitrate) / r0

            if best is None or dmg < best[0]:
                best = (dmg, g)
        if best and best[0] < base:
            return "%d 装 %s 损%d" % (empty[0] + 1, gear_name(best[1]), int(round(best[0])))
        return "装备无需调整"
    worst = None
    for i, g in enumerate(equips):
        if i >= slots or g == 0:
            continue
        score = gear_atk(g) + gear_pdef(g)
        if worst is None or score < worst[0]:
            worst = (score, i, g)
    if worst:
        _, slot, cur = worst
        b_atk = atk - gear_atk(cur)
        b_def = dfn - gear_pdef(cur)
        best = None
        for g in owned:
            if g in used:
                continue
            dmg = base * rounds_for(eid, b_atk + gear_atk(g), hitrate) / r0

            if best is None or dmg < best[0]:
                best = (dmg, g)
        if best and best[0] < base:
            return "%d 换 %s 损%d" % (slot + 1, gear_name(best[1]), int(round(best[0])))
    return "装备无需调整"


def comp_advice(st, eid, atk, dfn, armor, hitrate, hp, base):
    if base is None or str(eid) not in COMP:
        return None
    equips = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
    slots = int(st.get("slots") or 2)
    owned = [g for g in ((st.get("weapons") or []) + (st.get("armors") or [])) if gear_row(g)]
    used = set(equips)
    best = None
    for slot in range(min(slots, len(equips))):
        old = equips[slot]
        for gid in owned:
            if gid == old:
                continue
            if gid in used:
                continue
            n_atk = atk - gear_atk(old) + gear_atk(gid) if old else atk + gear_atk(gid)
            n_def = dfn - gear_pdef(old) + gear_pdef(gid) if old else dfn + gear_pdef(gid)
            dmg = comp_damage(eid, n_atk, n_def, armor, hitrate, hp, hp)

            if dmg is None or dmg >= base:
                continue
            if best is None or dmg < best[0]:
                best = (dmg, gid, slot)
    if best:
        return "%d 换 %s 损%d" % (best[2] + 1, gear_name(best[1]), int(round(best[0])))
    return None


ADV_FILE = os.path.join(HERE, "out", "advice_cache.json")
try:
    ADV = json.load(open(ADV_FILE, encoding="utf-8"))
except Exception:
    ADV = {}


def adv_key(st, eid):
    eq = ",".join(str(e) for e in (st.get("equips") or []))
    return "%d|%s|%s|%s|%s" % (int(eid), eq, int(st.get("atk", 0)), int(st.get("defv", 0)),
                               int(float(st.get("atkspeed") or 100)))


def trial_advice(st, pos, eid=None):
    rows = st.get("geartrial") or []
    for row in rows:
        if eid is not None:
            if int(row.get("eid", -1)) != int(eid):
                continue
        elif (int(row.get("x", -1)), int(row.get("y", -1))) != tuple(pos):
            continue
        base = int(row.get("base", -1))
        if base <= -1000000:
            return None
        equips = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
        slots = int(st.get("slots") or 2)
        if not (row.get("items") or []):
            return None
        best = None
        for it in (row.get("items") or []):
            dmg = int(it.get("dmg", -1))
            if dmg <= -1000000 or dmg >= 10000000000000 or dmg >= base:
                continue
            if best is None or dmg < best[0]:
                best = (dmg, int(it.get("id", 0)), int(it.get("slot", 0)))
        if best:
            if equips[best[2] - 1] == 0:
                return "%d 装 %s 损%d" % (best[2], gear_name(best[1]), best[0])
            return "%d 换 %s 损%d" % (best[2], gear_name(best[1]), best[0])
        return "装备无需调整"
    return None


def candidates_line(st, eid):
    rows = st.get("geartrial") or []
    cur = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
    for row in rows:
        if int(row.get("eid", -1)) != int(eid):
            continue
        vals = {}
        cbase = int(row.get("base", -1))
        cest = int(row.get("cur", -1))
        if cbase > 0 and cest > 0:
            scale = float(cbase) / cest
        for it in (row.get("items") or []):
            d = int(it.get("dmg", -1))
            if d <= -1000000 or d >= 9999999999999:
                continue
            gid = int(it.get("id", 0))
            slot = int(it.get("slot", 0)) - 1
            eq2 = list(cur)
            if 0 <= slot < len(eq2):
                eq2[slot] = gid
            name = "空" if gid == 0 else gear_name(gid)
            vals[name] = min(vals.get(name, 999999999999), d)
        if not vals:
            return None
        top = sorted(vals.items(), key=lambda kv: kv[1])[:3]
        parts2 = []
        for name, d in top:
            txt = ("回%d" % (-d)) if d < 0 else ("损%d" % d)
            parts2.append("%s %s" % (name, txt))
        return "候选: " + " ".join(parts2)
    return None


def spark_for_eid(st, eid):
    for row in (st.get("bestgear") or []):
        if int(row.get("eid", -1)) == int(eid):
            return spark_of(row)
    return ""


def spark_of(row):
    sp = int(row.get("sp", -1))
    if sp > 0:
        return "(-%d)" % sp
    if sp < 0:
        return "(+%d)" % (-sp)
    return "(0)"


def mana_suffix(exact, eid):
    ex = exact.get(eid)
    if not ex or len(ex) < 3:
        return ""
    sp = ex[2]
    if sp > 0:
        return "(-%d)" % sp
    if sp < 0:
        return "(+%d)" % (-sp)
    return "(0)"


def defbreak_best(st, eid):
    ent = DB["Enemies"][eid] or {}
    eatk = ent.get("atk") or 0
    dfn = int(st.get("defv") or 0)
    if eatk <= dfn:
        return None
    equips = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
    slots = int(st.get("slots") or 2)
    owned = [g for g in ((st.get("weapons") or []) + (st.get("armors") or [])) if gear_row(g)]
    used = set(equips)
    for slot in range(min(slots, len(equips))):
        old = equips[slot]
        for gid in owned:
            if gid in used:
                continue
            nd = dfn - gear_pdef(old) + gear_pdef(gid) if old else dfn + gear_pdef(gid)
            if nd >= eatk:
                return (gid, slot)
    return None


def counter_heal(atk, edef):
    return 1.8 * max(atk - (edef or 0), 0)


def model_best(st, eid):
    atk = int(st.get("atk") or 0)
    dfn = int(st.get("defv") or 0)
    hp = int(st.get("hp") or 1)
    armor = float(st.get("armor") or 0)
    miss = float(st.get("miss") or 0)
    regen = float(st.get("hprecover") or 0)
    hitrate = float(st.get("hitrate") or 1.0)
    if hitrate > 1:
        hitrate = hitrate / 100.0
    equips = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
    slots = int(st.get("slots") or 2)
    owned = [g for g in ((st.get("weapons") or []) + (st.get("armors") or [])) if gear_row(g)]
    used = set(equips)
    best = None
    for slot in range(min(slots, len(equips))):
        old = equips[slot]
        for gid in owned:
            if gid in used:
                continue
            n_atk = atk - gear_atk(old) + gear_atk(gid) if old else atk + gear_atk(gid)
            n_def = dfn - gear_pdef(old) + gear_pdef(gid) if old else dfn + gear_pdef(gid)
            d = comp_damage(eid, n_atk, n_def, armor, hitrate, hp, hp)
            if d is None:
                d = rules.damage(eid, n_atk, n_def, armor, miss, regen, hitrate)
            d = int(round(d))
            if best is None or d < best[0]:
                best = (d, gid, slot)
    return best


def trial_best(st, eid, ref):
    rows = st.get("geartrial") or []
    scale = 1.0
    cur = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
    best = None
    for row in rows:
        if int(row.get("eid", -1)) != int(eid):
            continue
        cbase = int(row.get("base", -1))
        cest = int(row.get("cur", -1))
        if cbase > 0 and cest > 0:
            scale = float(cbase) / cest
        for it in (row.get("items") or []):
            d = int(it.get("dmg", -1))
            if d <= -1000000 or d >= 9999999999999:
                continue
            slot = int(it.get("slot", 0)) - 1
            gid = int(it.get("id", 0))
            if 0 <= slot < len(cur) and cur[slot] == gid:
                continue
            d = int(round(d * scale))
            if best is None or d < best[0]:
                best = (d, gid, slot)
    return best


def ci_for(st, d):
    try:
        hp = int(st.get("hp") or 1)
        mh = int(st.get("maxhp") or 1)
        dfn = int(st.get("defv") or 0)
        ent = DB["Enemies"][int(st.get("eid") or 0)] if False else None
    except Exception:
        hp, mh, dfn = 1, 1, 0
    v, dt, ci = verdict_of(d, hp, mh, None, None)
    return ci



def gear_file_line(st, eid, cur_dmg):
    path = os.path.join(GAME, "dsh_gear.txt")
    try:
        if not os.path.exists(path):
            return None
        if time.time() - os.path.getmtime(path) > 120:
            return None
        rows = {}
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) != 4 or parts[0] == "":
                    continue
                try:
                    rows[int(parts[0])] = (int(parts[1]), [int(x) for x in parts[2].split(",") if x != ""], int(parts[3]))
                except Exception:
                    continue
    except Exception:
        return None
    rec = rows.get(int(eid))
    if rec is None:
        return (0, "最优: 计算中...", "", "", 0)
    base, ids, d = rec
    if d == -1 or d >= 9999999999999:
        return (0, "最优: 无法计算", "", "", 0)
    if cur_dmg is not None and d >= cur_dmg:
        return (0, "最优: 当前已最优", "", "", 0)
    slots = int(st.get("slots") or len(ids))
    parts5 = []
    for g in ids[:slots]:
        parts5.append(gear_name(g) if g else "空")
    return (1, "最优: " + "  ".join(parts5), str(d), "", ci_for(st, d))


def bestgear_line(st, eid, cur_dmg=None):
    tb = trial_best(st, eid, cur_dmg)
    if tb is not None and cur_dmg is not None and tb[0] < cur_dmg:
        d, gid, slot = tb
        eq2 = [e if e and e > 0 else 0 for e in (st.get("equips") or [])]
        if 0 <= slot < len(eq2):
            eq2[slot] = gid
        parts5 = []
        for g in eq2[:int(st.get("slots") or 2)]:
            parts5.append(gear_name(g) if g else "空")
        return (1, "最优: " + "  ".join(parts5), str(d), spark_for_eid(st, eid), ci_for(st, d))
    has_row = any(int(r.get("eid", -1)) == int(eid) for r in (st.get("bestgear") or []))
    if not has_row:
        return (0, "最优: 当前已最优", "", "", 0)
    rows = st.get("bestgear") or []
    for row in rows:
        if int(row.get("eid", -1)) != int(eid):
            continue
        best = row.get("best") or []
        cur = st.get("equips") or []
        slots = int(st.get("slots") or 2)
        norm = []
        for i in range(slots):
            v = best[i] if i < len(best) else 0
            norm.append(v if v else 0)
        curn = []
        for i in range(slots):
            v = cur[i] if i < len(cur) else 0
            curn.append(v if v and v > 0 else 0)
        bdmg = int(row.get("dmg", 0))
        spb = int(row.get("sp", -1))
        spark = ""
        if spb > 0:
            spark = "-%d" % spb
        elif spb < 0:
            spark = "+%d" % (-spb)
        if bdmg >= 9999999999999 or bdmg <= -9999999999999:
            return (0, "最优: 无法计算", "", "", 0)
        base0 = int(row.get("base", -1))
        ref = cur_dmg if cur_dmg is not None else (base0 if base0 >= 0 else None)
        if (ref is not None and bdmg >= ref) or norm == curn:
            mb = None if (ref is not None and ref < 0) else model_best(st, eid)
            if mb and ref is not None and mb[0] < ref:
                gid, slot = mb[1], mb[2]
                eq2 = list(curn)
                eq2[slot] = gid
                parts4 = []
                for g in eq2:
                    parts4.append(gear_name(g) if g else "空")
                vtxt = ("回%d" % (-mb[0])) if mb[0] < 0 else ("损%d" % mb[0])
                return (1, "最优: " + "  ".join(parts4), str(mb[0]), "", ci_for(st, mb[0]))
            db = defbreak_best(st, eid)
            if db:
                gid, slot = db
                eq2 = list(curn)
                eq2[slot] = gid
                parts3 = []
                for g in eq2:
                    parts3.append(gear_name(g) if g else "空")
                return (1, "最优: " + "  ".join(parts3), "0", "", 5)
            return (0, "最优: 当前已最优", "", "", 0)
        parts2 = []
        for gid in norm[:slots]:
            parts2.append(gear_name(gid) if gid else "空")
        val = int(row.get("dmg", 0))
        return (1, "最优: " + "  ".join(parts2), str(val), spark, ci_for(st, val))
    return None


def slots_lines(st):
    equips = st.get("equips") or []
    slots = int(st.get("slots") or 2)
    cells = []
    for i in range(len(equips)):
        gid = equips[i]
        if i >= slots or gid is None or gid <= 0:
            cells.append(("", "空"))
        else:
            cells.append(("", gear_name(gid)))
    lines = []
    for r in range(0, len(cells), 3):
        tri = cells[r:r + 3]
        while len(tri) < 3:
            tri.append(("", ""))
        lines.append("E|%s|%s|%s|%s|%s|%s" % (tri[0][0], tri[0][1], tri[1][0], tri[1][1], tri[2][0], tri[2][1]))
    return lines


def analyse(st):
    learn_from(st)
    mid = int(st.get("map", 7))
    pos = (int(st.get("x", 0)), int(st.get("y", 0)))
    hp = int(st.get("hp", 200))
    maxhp = int(st.get("maxhp", 200))
    atk = int(st.get("atk", 2))
    dfn = int(st.get("defv", 0))
    armor = float(st.get("armor") or 0)
    miss = float(st.get("miss") or 0)
    regen = float(st.get("hprecover") or 0)
    atkspeed = float(st.get("atkspeed") or 100.0)
    hitrate = float(st.get("hitrate") or 1.0)
    if hitrate > 1:
        hitrate = hitrate / 100.0
    keys = keys_of(st)
    OPEN_DOORS.clear()
    BLOCKED.clear()
    for pb in (st.get("blocked") or []):
        try:
            BLOCKED.add((int(pb[0]), int(pb[1])))
        except Exception:
            pass
    for p3 in (st.get("opendoors") or []):
        try:
            OPEN_DOORS.add((int(p3[0]), int(p3[1])))
        except Exception:
            pass
    name_map = st.get("mapname") or ""
    d, mons_static, dist = reach_map(mid, pos, keys)
    mons = {}
    for m in (st.get("allmobs") or []):
        nm = str(m.get("n", ""))
        if nm.startswith("怪物"):
            mons[(int(m["x"]), int(m["y"]))] = monster_id(nm)
    if not st.get("allmobs") and not mons:
        mons = mons_static
    found = monster_lines(mid, pos, mons, dist, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)
    got = set(p2 for _d2, p2, _e2, _g2 in found)
    for p2, eid2 in mons.items():
        if p2 not in got:
            found.append((-1, p2, eid2, None))
    learn_comp(st)
    exact = {}
    variants = {}
    for row in (st.get("mobdmg") or []):
        try:
            eid = int(row.get("eid", -1))
        except Exception:
            continue
        if eid <= 0:
            continue
        exact[eid] = (int(row.get("dmg", -1)), int(row.get("nowin", 0)), int(row.get("sp", -1)))
        variants[eid] = (int(row.get("d0", -1)), int(row.get("d1", -1)), int(row.get("d2", -1)))
    if exact:
        fixed = []
        for n, p2, eid, dmg in found:
            ex = exact.get(eid)
            if ex:
                edmg, nowin, spv = ex
                if nowin in (1, 2):
                    dmg = None
                else:
                    dmg = edmg
                    rules.remember(eid, atk, dfn, edmg)
            fixed.append((n, p2, eid, dmg))
        found = fixed
    st_steps = {}
    for row in (st.get("mobsteps") or []):
        try:
            st_steps[(int(row[0]), int(row[1]))] = int(row[3])
        except Exception:
            pass
    if False and st_steps:
        found = [(st_steps.get(mpos, d2), mpos, eid2, dmg2) for d2, mpos, eid2, dmg2 in found]
    lines = ["H|%s 图%d  %s" % (name_map, mid, st.get("build") or "")]
    if not found:
        lines.append("本图无可达怪")
    detail = found[:3]
    rest = found[3:]
    for di, (dist2, mpos, eid, dmg) in enumerate(detail):
        if di > 0:
            lines.append("R")
        nm = str(DB["Enemies"][eid].get("name") or eid).split(":")[0]
        v, dt, ci = verdict_of(dmg, hp, maxhp, (DB["Enemies"][eid] or {}).get("atk"), dfn)
        steps = "不可达" if dist2 < 0 else ("%d步" % dist2)
        lines.append("M|%s %s|%s|%s|%d|%s" % (nm, steps, dt, v, ci, mana_suffix(exact, eid)))
        sk = SKILLS.get(str(eid))
        if sk:
            lines.append("S|被动: " + "/".join(sk[:3]))
        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg) or bestgear_line(st, eid, dmg))
        if bg:
            lines.append("G|%d|%s|%s|%s|%d" % (bg[0], bg[1], bg[2], bg[3], bg[4]))
            if bg[0] == 0 and dmg is not None:
                tb = trial_best(st, eid, dmg)
                if tb is not None and tb[0] < dmg:
                    try:
                        with open(os.path.join(GAME, "dsh_miss.log"), "a", encoding="utf-8") as lf:
                            lf.write("eid=%d cur=%d trial_best=%s slot=%d equip=%s atk=%d def=%d\n" % (
                                eid, dmg, tb[0], tb[2] + 1, st.get("equips"), atk, dfn))
                    except Exception:
                        pass



    lines.append("P")
    if rest:
        lines.append("H|-- 本图其他 %d 只 --" % len(rest))
        for dist2, mpos, eid, dmg in rest:
            nm = str(DB["Enemies"][eid].get("name") or eid).split(":")[0]
            v, dt, ci = verdict_of(dmg, hp, maxhp, (DB["Enemies"][eid] or {}).get("atk"), dfn)
            steps = "不可达" if dist2 < 0 else ("%d步" % dist2)
            lines.append("M|%s %s|%s|%s|%d|%s" % (pad(nm, 8), steps, dt, v, ci, mana_suffix(exact, eid)))

    # multi-hop cross-map using cached monsters
    sw = set()
    for x in str(st.get("switches") or "").split(","):
        if x.strip():
            sw.add(int(x))
    visited_maps = {mid}
    frontier = [(mid, pos)]
    others = []
    for depth in range(8):
        nxt = []
        for cur_map, cur_pos in frontier:
            try:
                dc = macro.load(cur_map)
            except Exception:
                continue
            doors_c, color_c, _mc, _ic, _pc = macro.scan(dc)
            locked_c = set(p2 for p2, c in color_c.items() if keys.get(c, 0) <= 0)
            if cur_map == mid:
                dist_c = dist
            else:
                dist_c = {cur_pos: 0}
                q = deque([cur_pos])
                while q:
                    cur = q.popleft()
                    for dx, dy in DIRS:
                        nb = (cur[0] + dx, cur[1] + dy)
                        if nb in dist_c or nb in locked_c:
                            continue
                        if not P.passable(cur_map, dc, *nb):
                            continue
                        dist_c[nb] = dist_c[cur] + 1
                        q.append(nb)
            for t in GATES:
                if t.get("from") != cur_map or not t.get("to_at"):
                    continue
                need = t.get("need") or {}
                if need.get("switches") and not set(need["switches"]) <= sw:
                    continue
                at = tuple(t["at"])
                if at not in dist_c:
                    continue
                to = t.get("to")
                if to in visited_maps:
                    continue
                visited_maps.add(to)
                entry = tuple(t["to_at"])
                nxt.append((to, entry))
                cached = CACHE.get(str(to))
                try:
                    d2 = macro.load(to)
                except Exception:
                    continue
                all_mobs = []
                if cached and cached.get("mobs"):
                    all_mobs = cached["mobs"]
                else:
                    for ev2 in (d2.get("events") or {}).values():
                        nm2 = str(ev2.get("name") or "")
                        if nm2.startswith("怪物"):
                            try:
                                all_mobs.append([ev2["x"], ev2["y"], int(nm2[2:5])])
                            except Exception:
                                pass
                doors2, color2, _m2, _i2, _p2 = macro.scan(d2)
                locked2 = set(p2 for p2, c in color2.items() if keys.get(c, 0) <= 0)
                dist2 = {entry: 0}
                q = deque([entry])
                while q:
                    cur = q.popleft()
                    for dx, dy in DIRS:
                        nb = (cur[0] + dx, cur[1] + dy)
                        if nb in dist2 or nb in locked2:
                            continue
                        if not P.passable(to, d2, *nb):
                            continue
                        dist2[nb] = dist2[cur] + 1
                        q.append(nb)
                mobs2 = {}
                for x, y, eid2 in all_mobs:
                    if (x, y) in dist2:
                        mobs2[(x, y)] = eid2
                if not mobs2:
                    continue
                found2 = monster_lines(to, entry, mobs2, dist2, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)
                for dist3, mpos3, eid3, dmg3 in found2:
                    if eid3 in exact:
                        dmg3 = exact[eid3][0]
                    nm = str(DB["Enemies"][eid3].get("name") or eid3).split(":")[0]
                    v, dt, ci = verdict_of(dmg3, hp, maxhp, (DB["Enemies"][eid3] or {}).get("atk"), dfn)
                    others.append("M|图%d %s|%s|%s|%d" % (to, pad(nm, 6), dt, v, ci))
        frontier = nxt
        if not frontier:
            break
    if others:
        lines.append("H|-- 其他可达图(缓存) %d --" % len(others))
        lines.extend(others)
    return lines


def main():
    loop = "--loop" in sys.argv
    while True:
        st = read_state()
        lines = analyse(st) if st else ["H|等待游戏状态..."]
        text = "\n".join(lines)
        try:
            open(NEXT, "w", encoding="utf-8", newline="").write(text)
        except Exception:
            pass
        try:
            json.dump(ADV, open(ADV_FILE, "w", encoding="utf-8"))
        except Exception:
            pass
        print("\n" + text)
        if not loop:
            break
        time.sleep(0.4)


if __name__ == "__main__":
    main()