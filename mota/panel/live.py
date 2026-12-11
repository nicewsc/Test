"""Combat advisor: reachable monsters on current and adjacent maps."""
import copy
import json
import os
import sys
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import paths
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
    cands.append(paths.game_dir())
    for c in cands:
        try:
            if os.path.exists(os.path.join(c, "Game.exe")):
                return c
        except Exception:
            pass
    return cands[-1]


GAME = _find_game()
IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
SHOW_BEST = True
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
SKILL_TYPES = {}
try:
    _es = json.load(open(os.path.join(HERE, "out", "enemy_skills.json"), encoding="utf-8"))
    _se = json.load(open(os.path.join(HERE, "out", "skill_effects.json"), encoding="utf-8"))
    try:
        _st = json.load(open(os.path.join(HERE, "out", "skill_types.json"), encoding="utf-8"))
        SKILL_TYPES = _st.get("monster") or {}
    except Exception:
        SKILL_TYPES = {}
    for _eid, _ids in _es.items():
        _rows = []
        for _sid in _ids:
            _row = _se.get(str(_sid)) or {}
            _nm = str(_row.get("name") or "").split(":")[0]
            if _nm:
                _rows.append((_nm, SKILL_TYPES.get(str(_sid), "被动")))
        if _rows:
            SKILLS[_eid] = _rows
except Exception:
    SKILLS = {}


def ensure_cmd_token():
    """为游戏内指令通道生成/读取令牌文件。"""
    path = os.path.join(IO, 'dsh_cmd_token.txt')
    try:
        if os.path.exists(path):
            with open(path, encoding='ascii', errors='replace') as f:
                tok = f.read().strip()
            if tok:
                return tok
        tok = '%032x' % int.from_bytes(os.urandom(16), 'big')
        # 原子写：先写临时文件再替换，避免游戏侧读到半截令牌
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='ascii') as f:
            f.write(tok)
        os.replace(tmp, path)
        return tok
    except OSError:
        return ''


_LAST_STATE = None


def read_state():
    """读取游戏状态；失败重试一次，仍失败则返回上次成功读到的状态。

    只有从未成功读到过才返回 None（首次启动），避免瞬时读失败清空面板。
    返回深拷贝：状态只有几 KB，避免调用方修改污染模块级缓存。
    """
    global _LAST_STATE
    for _i in range(2):
        try:
            with open(STATE, encoding="utf-8") as f:
                _LAST_STATE = json.load(f)
            return copy.deepcopy(_LAST_STATE)
        except Exception:
            if _i == 0:
                time.sleep(0.1)
    return copy.deepcopy(_LAST_STATE)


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
    if dmg >= 100000000:
        return ("无法战胜", "????", 4)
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
    # 临界：超出最大生命一点点（约 0.2% 或 30 点内），模拟误差可能翻转结论
    if dmg - hp <= max(30, int(hp * 0.002)):
        return ("临界", str(dmg), 3)
    return ("无法战胜", str(dmg), 4)



_FLOOD_CACHE = {}


def flood(mid, start, keys):
    """带缓存的 BFS 距离场（外部计算，不占游戏帧）。"""
    key = (mid, start, tuple(sorted((keys or {}).items())))
    hit = _FLOOD_CACHE.get(key)
    if hit is not None:
        return hit
    try:
        d = macro.load(mid)
    except Exception:
        return {}
    _doors, color, _m, _i, _p = macro.scan(d)
    locked = set(p2 for p2, c in color.items() if (keys or {}).get(c, 0) <= 0)
    dist = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        for dx, dy in DIRS:
            nb = (cur[0] + dx, cur[1] + dy)
            if nb in dist or nb in locked:
                continue
            if not P.passable(mid, d, *nb):
                continue
            dist[nb] = dist[cur] + 1
            q.append(nb)
    if len(_FLOOD_CACHE) > 12:
        _FLOOD_CACHE.clear()
    _FLOOD_CACHE[key] = dist
    return dist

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
    return ""


def mana_suffix(exact, eid):
    ex = exact.get(eid)
    if not ex or len(ex) < 3:
        return ""
    sp = ex[2]
    if sp < 0:
        return "(+%d)" % (-sp)
    return ""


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


def trial_best(st, eid, dmg):
    """geartrial 已移除：不再提供游戏内试算结果。"""
    return None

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






COLLECT = (
    ("血瓶", "血"),
    ("红宝石", "攻"),
    ("蓝宝石", "防"),
    ("生命上限", "血上限"),
    ("黄钥匙", "黄钥"),
    ("蓝钥匙", "蓝钥"),
    ("宝箱", "宝箱"),
)



SHOW_CROSS = False
SHOW_RES = False

def _disp_width(text):
    w = 0
    for ch in str(text):
        w += 2 if ord(ch) > 127 else 1
    return w


def wrap_s_line(text, limit=44):
    """把过长的 S 行按显示宽度折行（全角算 2）。"""
    words = str(text).split(" ")
    out, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if cur and _disp_width(trial) > limit:
            out.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        out.append(cur)
    return out


def parse_ss(st):
    out = set()
    raw = st.get("ss") or ""
    for part in str(raw).split(";"):
        bits = part.split(",")
        if len(bits) == 3:
            try:
                out.add((int(bits[0]), int(bits[1]), bits[2]))
            except ValueError:
                continue
    return out




def reachable_cells(mid, entries, keys):
    """从若干入口做泛洪，返回可走到的坐标集合。"""
    try:
        d = macro.load(mid)
    except Exception:
        return set()
    doors, door_color, _m, _i, _p = macro.scan(d)
    locked = set(p2 for p2, c in door_color.items() if keys.get(c, 0) <= 0)
    seen = set()
    q = deque()
    for e in entries:
        if e not in seen and P.passable(mid, d, *e):
            seen.add(e)
            q.append(e)
    while q:
        cur = q.popleft()
        for dx, dy in DIRS:
            nb = (cur[0] + dx, cur[1] + dy)
            if nb in seen or nb in locked:
                continue
            if not P.passable(mid, d, *nb):
                continue
            seen.add(nb)
            q.append(nb)
    return seen



def drop_cache(mid):
    """当前地图没有怪了：把它从已走过缓存里删掉。"""
    try:
        path = os.path.join(HERE, "out", "map_monsters_cache.json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if str(mid) in data:
            del data[str(mid)]
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, path)
    except Exception:
        pass



VISITED_FILE = os.path.join(HERE, 'out', 'visited_maps.json')
CLEARED_FILE = os.path.join(IO, 'cleared_maps.json')


def load_cleared():
    try:
        with open(CLEARED_FILE, encoding='utf-8') as f:
            return set(int(x) for x in json.load(f))
    except Exception:
        return set()


def mark_cleared(mid):
    try:
        data = load_cleared()
        data.add(int(mid))
        tmp = CLEARED_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(sorted(data), f)
        os.replace(tmp, CLEARED_FILE)
    except Exception:
        pass


def load_visited():
    try:
        with open(VISITED_FILE, encoding='utf-8') as f:
            return set(int(x) for x in json.load(f))
    except Exception:
        return set()


def mark_visited(mid):
    try:
        data = load_visited()
        if int(mid) in data:
            return
        data.add(int(mid))
        tmp = VISITED_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(sorted(data), f)
        os.replace(tmp, VISITED_FILE)
    except Exception:
        pass


def visited_maps_of():
    out = set()
    path = os.path.join(HERE, "out", "map_monsters_cache.json")
    try:
        with open(path, encoding="utf-8") as f:
            for k in json.load(f):
                try:
                    out.add(int(k))
                except ValueError:
                    continue
    except (OSError, ValueError):
        pass
    out |= load_visited()
    return out


def resources_of(mid, ss):
    """返回 [(kind, name, x, y, taken), ...]。"""
    out = []
    try:
        d = macro.load(mid)
    except Exception:
        return out
    for k, e in (d.get("events") or {}).items():
        nm = str(e.get("name") or "")
        kind = None
        for prefix, label in COLLECT:
            if nm.startswith(prefix):
                kind = label
                break
        if kind is None:
            continue
        pages = e.get("pages") or []
        ch = None
        if len(pages) > 1:
            cond = pages[1].get("cond") or {}
            if cond.get("self_switch_valid"):
                ch = cond.get("self_switch_ch")
        taken = False
        if ch:
            try:
                taken = (int(mid), int(k), str(ch)) in ss
            except (TypeError, ValueError):
                taken = False
        out.append((kind, nm, e.get("x") or 0, e.get("y") or 0, taken))
    return out



def mob_cur():
    """从 dsh_mobcur.txt 读取 (eid, nowin, sp, dmg)。"""
    out = []
    path = os.path.join(IO, 'dsh_mobcur.txt')
    try:
        if time.time() - os.path.getmtime(path) > 60:
            return []
    except OSError:
        return []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) != 4:
                    continue
                try:
                    out.append((int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])))
                except ValueError:
                    continue
    except OSError:
        pass
    try:
        with open(os.path.join(HERE, 'out', 'gear_history.json'), encoding='utf-8') as hf:
            hist = json.load(hf) or {}
    except Exception:
        hist = {}
    if not isinstance(hist, dict):
        hist = {}
    _have = set(r[0] for r in out)
    for k, v in hist.items():
        try:
            eid = int(k)
            dmg = int(v[1])
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if eid in _have:
            continue
        out.append((eid, 0, 0, dmg))
        _have.add(eid)
    return out



PLAYER_SKILL_NAMES = {}
try:
    _db2 = json.load(open(os.path.join(HERE, "out", "database.json"), encoding="utf-8"))
    for _sid2, _row2 in enumerate(_db2.get("Skills") or []):
        if _row2 and str(_row2.get("name") or ""):
            PLAYER_SKILL_NAMES[_sid2] = str(_row2["name"]).split("|")[0].split(":")[0]
except Exception:
    PLAYER_SKILL_NAMES = {}


def skill_best():
    """读取 dsh_skill.txt: eid|tag|dmg|base。"""
    out = {}
    path = os.path.join(IO, 'dsh_skill.txt')
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) != 4:
                    continue
                try:
                    eid = int(parts[0])
                    dmg = int(parts[2])
                    base = int(parts[3])
                except ValueError:
                    continue
                out[eid] = (parts[1], dmg, base)
    except OSError:
        pass
    return out


def mob_exact():
    """从 dsh_mobexact.txt 读取 (eid, nowin, sp, dmg)。"""
    out = []
    path = os.path.join(IO, 'dsh_mobexact.txt')
    try:
        if time.time() - os.path.getmtime(path) > 60:
            return []
    except OSError:
        return []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) != 4:
                    continue
                try:
                    out.append((int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])))
                except ValueError:
                    continue
    except OSError:
        pass
    return out




def cross_exact_map():
    """读取 helper/io/dsh_cross.txt：eid -> 精确伤害。"""
    out = {}
    path = os.path.join(IO, 'dsh_cross.txt')
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) != 2:
                    continue
                try:
                    out[int(parts[0])] = int(parts[1])
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def gear_recs():
    """读取 dsh_gear.txt 与 out/gear_history.json：eid -> (base, ids, dmg, tag)。"""
    out = {}
    path = os.path.join(IO, 'dsh_gear.txt')
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) < 4:
                    continue
                try:
                    out[int(parts[0])] = (int(parts[1]),
                                          [int(x) for x in parts[2].split(',') if x != ''],
                                          int(parts[3]),
                                          parts[4] if len(parts) > 4 else '')
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def gear_bases():
    """从 dsh_gear.txt 读取每只怪的「当前配装伤害」。"""
    out = {}
    path = os.path.join(IO, 'dsh_gear.txt')
    try:
        # 与 gear_file_line 一致：超过 120 秒没刷新就当过期，返回空（缓存命中时靠 os.utime 刷新 mtime）
        if time.time() - os.path.getmtime(path) > 120:
            return {}
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) < 4:
                    continue
                try:
                    out[int(parts[0])] = int(parts[1])
                except ValueError:
                    continue
    except OSError:
        pass
    return out



def _skill_cost(sid):
    try:
        with open(os.path.join(HERE, 'out', 'skill_costs.json'), encoding='utf-8') as f:
            d = json.load(f)
        return int(d.get(str(sid)) or 0)
    except Exception:
        return 0


def skill_tag_label(tag):
    if not tag:
        return ""
    tag = str(tag)
    try:
        if tag[0] == "s":
            return PLAYER_SKILL_NAMES.get(int(tag[1:]), "")
        if tag[0] == "k" and "_" in tag:
            slot, sid = tag[1:].split("_", 1)
            nm = PLAYER_SKILL_NAMES.get(int(sid), "")
            if nm:
                _c = _skill_cost(int(sid))
                _suffix = (" (%d蓝)" % _c) if _c else ""
                return "槽%d %s%s" % (int(slot) + 1, nm, _suffix)
        if tag[0] == "c":
            raw = [int(x) for x in tag[1:].split(",") if x != ""]
            parts = []
            for i, sid in enumerate(raw):
                if sid and sid > 0:
                    nm = PLAYER_SKILL_NAMES.get(sid, "")
                    if nm:
                        _c = _skill_cost(sid)
                        _suffix = (" (%d蓝)" % _c) if _c else ""
                        parts.append("槽%d %s%s" % (i + 1, nm, _suffix))
            return "、".join(parts)
    except (ValueError, IndexError):
        return ""
    return ""



def gear_skill_eids():
    """返回结果文件里带技能 tag 的怪物 eid 集合。"""
    out = set()
    try:
        with open(os.path.join(IO, "dsh_gear.txt"), encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) >= 5 and parts[4]:
                    try:
                        out.add(int(parts[0]))
                    except ValueError:
                        continue
    except OSError:
        pass
    return out


def _surrogate_preview_label(st, cur_dmg):
    """没有精确结果时，用装备权重模型给一个预估。"""
    try:
        import surrogate
        w = surrogate.item_weights()
    except Exception:
        return None
    if not w:
        return None
    try:
        slots = int(st.get('slots') or 2)
    except (TypeError, ValueError):
        slots = 2
    cur = [int(x) for x in (st.get('equips') or [])][:slots]
    owned = set()
    for g in (st.get('weapons') or []) + (st.get('armors') or []):
        try:
            owned.add(int(g))
        except (TypeError, ValueError):
            pass
    pool = sorted([i for i in owned if i], key=lambda i: w.get(i, 0.0))[:slots]
    if len(pool) < slots:
        return None
    names = "  ".join(gear_name(i) for i in pool)

    def _sc(xs):
        return sum(w.get(int(x), 0.0) for x in xs if x)

    if cur_dmg is None:
        return (0, "预估: %s" % names, "", "", 0, "")
    est = int(round(cur_dmg + _sc(pool) - _sc(cur)))
    # 线性外推容易飞出天际，超范围就不显示数字
    cap = max(10000, abs(int(cur_dmg)) * 3)
    if est < -cap or est > cap:
        return (0, "预估: %s" % names, "", "", 0, "")
    return (0, "预估: %s  ≈%d" % (names, est), "", "", 0, "")

_HUNT_CACHE = {'at': 0.0, 'sigs': {}}


def _hunt_signatures():
    """eid -> 该 eid 所有刷新点的 hunt/光环参数集合（5 秒缓存）。

    dsh_hunt.txt 每行是 `eid\\thunt字符串`，同一 eid 的多个刷新点会有多行。
    集合大小 > 1 说明这个 eid 各刷新点参数不同，结果不能复用。
    """
    now = time.time()
    if now - _HUNT_CACHE['at'] < 5.0:
        return _HUNT_CACHE['sigs']
    sigs = {}
    try:
        with open(os.path.join(IO, 'dsh_hunt.txt'), encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.rstrip('\n').split('\t')
                if len(parts) < 2 or not parts[0].strip().isdigit():
                    continue
                sigs.setdefault(str(int(parts[0])), set()).add(parts[1].strip())
    except OSError:
        pass
    _HUNT_CACHE['at'] = now
    _HUNT_CACHE['sigs'] = sigs
    return sigs


def _hunt_varies(eid):
    """这个 eid 的各刷新点参数是否不同（不同才必须严格按 evid 匹配）。"""
    sigs = _hunt_signatures().get(str(int(eid))) or set()
    return len(sigs) > 1


_KILL_CACHE = {'key': None, 'last': {}}


def _last_kills():
    """eid -> 最近一次击杀记录（读 dsh_kills.jsonl 尾部，按 mtime+size 缓存）。

    行格式：时间\\t地图\\t事件id\\teid\\t名字\\t最大生命\\t累计伤害\\t等级\\t装备\\t攻击\\t防御\\t三维
    """
    path = os.path.join(IO, 'dsh_kills.jsonl')
    try:
        stt = os.stat(path)
        key = (stt.st_mtime, stt.st_size)
    except OSError:
        _KILL_CACHE['key'] = None
        _KILL_CACHE['last'] = {}
        return {}
    if _KILL_CACHE['key'] == key:
        return _KILL_CACHE['last']
    last = {}
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                p = line.rstrip('\n').split('\t')
                if len(p) < 7 or not p[3].isdigit():
                    continue
                last[int(p[3])] = {'time': p[0], 'map': p[1], 'evid': p[2],
                                   'name': p[4], 'maxhp': p[5], 'dealt': p[6]}
    except OSError:
        pass
    _KILL_CACHE['key'] = key
    _KILL_CACHE['last'] = last
    return last


def gear_file_line(st, eid, cur_dmg, evid=None):
    path = os.path.join(IO, "dsh_gear.txt")
    try:
        if not os.path.exists(path):
            return None
        if time.time() - os.path.getmtime(path) > 120:
            return None
        rows = {}
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) < 4 or parts[0] == "":
                    continue
                try:
                    _rev = int(parts[5]) if len(parts) > 5 and parts[5].strip().isdigit() else 0
                    try:
                        _pas = int(parts[6]) if len(parts) > 6 and parts[6].strip().lstrip("-").isdigit() else -1
                    except (TypeError, ValueError):
                        _pas = -1
                    rows[int(parts[0])] = (int(parts[1]),
                                           [int(x) for x in parts[2].split(",") if x != ""],
                                           int(parts[3]), parts[4] if len(parts) > 4 else "",
                                           _rev, _pas, parts[6] if len(parts) > 6 else "")
                except Exception:
                    continue
    except Exception:
        return None
    rec = rows.get(int(eid))
    # 同种怪可能有多个刷新点（evid 不同）：只有当「按事件变化的参数」存在时才必须严丝合缝，
    # 否则（例如 dsh_hunt.txt 为空、光环是全局的）各刷新点的数值本来就一样，可以复用
    if (rec is not None and evid and len(rec) > 4 and rec[4]
            and int(rec[4]) != int(evid) and _hunt_varies(eid)):
        rec = None
    if rec is None:
        # 只有最近的几只怪会预算最优，远处的没有行是正常的
        return (0, "最优: 仅近处计算", "", "", 0, "")
    base, ids, d, tag = rec[:4]
    _rowpas = rec[5] if len(rec) > 5 else -1
    # 推荐装备和当前一致却没有技能 tag，却给出不同数值 → 用当前值兜底
    try:
        cur_ids = [int(x) for x in (st.get('equips') or [])[:len(ids)]]
        if not tag and ids[:len(cur_ids)] == cur_ids and base is not None and d != base:
            d = base
    except (TypeError, ValueError, IndexError):
        pass
    if d >= 9999999999999 and tag:
        return (1, "最优: 技能可解", "—", "", 2, tag)
    if d == -1 or d >= 9999999999999:
        return (0, "最优: 计算中…", "", "", 0, "")
    # 降幅超过 70% 视为不可信——但只针对「模型算出来的值」。
    # 第 7 列是 'g' 时这一行是游戏内求值的（含光环），降幅再大也可信。
    _ge = (str(rec[6]) if len(rec) > 6 else '') == 'g'
    try:
        if not _ge and base is not None and 0 < base < 100000000 and d > 0 and d < base * 0.3:
            return (0, "最优: 当前已最优", "", "", 0, "")
        # 结果里的基准值缺失/无效时，用面板当前伤害兜底做同样检查
        if (not _ge and (base is None or base <= 0) and cur_dmg and cur_dmg > 0
                and d > 0 and d < cur_dmg * 0.3):
            return (0, "最优: 当前已最优", "", "", 0, "")
    except Exception:
        pass
    if cur_dmg is not None and d >= cur_dmg:
        return (0, "最优: 当前已最优", "", "", 0, "")
    slots = int(st.get("slots") or len(ids))
    parts5 = []
    for g in ids[:slots]:
        parts5.append(gear_name(g) if g else "空")
    _label = "  ".join(parts5)
    _locked = False
    try:
        _locked = os.path.exists(os.path.join(IO, "lock_first.flag"))
    except Exception:
        pass
    _prefix = "最优（锁定）" if _locked else "最优"
    if tag:
        _prefix = _prefix + "（估）"
    try:
        _age = time.time() - os.path.getmtime(os.path.join(IO, "dsh_gear.txt"))
        if _age > 180:
            _prefix = _prefix + "（旧）"
    except Exception:
        pass
    _spark = ""
    try:
        if cur_dmg is not None:
            _delta = int(d) - int(cur_dmg)
            if _delta:
                _spark = "%+d" % _delta
    except (TypeError, ValueError):
        _spark = ""
    try:
        _sw = "," + str(st.get("switches") or "").strip(",") + ","
        _curpas = 1 if ",69," in _sw else 0
        if _rowpas is not None and int(_rowpas) >= 0 and int(_rowpas) != _curpas:
            _prefix = "换被动 " + _prefix
    except (TypeError, ValueError):
        pass
    return (1, _prefix + ": " + _label, str(d), _spark, ci_for(st, d), tag,
            (rec[6] if len(rec) > 6 else ""))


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
        # 游戏没导出 bestgear（或这一只不在里面）时不要谎报「当前已最优」，
        # 否则面板对每只怪都显示已最优，会让人以为没得换
        return (0, "最优: 未计算", "", "", 0, "")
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
            return (0, "最优: 无法计算", "", "", 0, "")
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
            return (0, "最优: 当前已最优", "", "", 0, "")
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
    ev_pos = {}
    for m in (st.get("allmobs") or []):
        nm = str(m.get("n", ""))
        if nm.startswith("怪物"):
            mons[(int(m["x"]), int(m["y"]))] = monster_id(nm)
            try:
                ev_pos[(int(m["x"]), int(m["y"]))] = int(m.get("ev") or 0)
            except (TypeError, ValueError):
                ev_pos[(int(m["x"]), int(m["y"]))] = 0
    if not st.get("allmobs") and not mons:
        mons = mons_static
    found = monster_lines(mid, pos, mons, dist, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)
    _skill_eids = gear_skill_eids()
    got = set(p2 for _d2, p2, _e2, _g2 in found)
    for p2, eid2 in mons.items():
        if p2 not in got:
            found.append((-1, p2, eid2, None))
    if not mons and not (st.get('allmobs') or []):
        drop_cache(mid)
    learn_comp(st)
    exact = {}
    _skillbest = skill_best()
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
    try:
        for _eid, _base in gear_bases().items():
            if _base is not None and _base != -1:
                # 保留已有的 nowin/sp：dsh_gear.txt 只有伤害，别把已判负（nowin=1/2）抹成 0
                _prev = exact.get(_eid)
                exact[_eid] = (_base, _prev[1] if _prev else 0, _prev[2] if _prev else 0)
    except Exception:
        pass
    try:
        for _eid, _nw, _sp, _d in mob_cur():
            if _d is not None and _d != -1:
                _prev = exact.get(_eid)
                _keep = _prev[2] if _prev and len(_prev) > 2 else _sp
                exact[_eid] = (_d, _nw, _keep)
    except Exception:
        pass
    try:
        for _eid, _nw, _sp, _d in mob_exact():
            _cur = exact.get(_eid)
            _dmg = _d if _d != -1 else (_cur[0] if _cur else -1)
            exact[_eid] = (_dmg, _nw, _sp)
    except Exception:
        pass
    # dsh_mobcur（游戏内带光环求值）最终优先
    try:
        for _eid, _nw, _sp, _d in mob_cur():
            if _d is not None and _d != -1:
                exact[_eid] = (_d, _nw, _sp)
    except Exception:
        pass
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
    _school_tag = ''
    try:
        import gear_calc as _gc
        _sch = _gc.detect_school(st)
        _school_tag = '  [法术流]' if _sch == 'magic' else ('  [物理流]' if _sch == 'physical' else '  [通用]')
    except Exception:
        _school_tag = ''
    lines = ["H|%s 图%d  %s%s" % (name_map, mid, st.get("build") or "", _school_tag)]
    try:
        if time.time() - os.path.getmtime(os.path.join(GAME, 'dsh_state.json')) > 30:
            lines[0] = lines[0] + '  [暂停]'
    except Exception:
        pass
    if not found:
        lines.append("本图无可达怪")
    _cmap = {}
    _pmap = {}
    # 被动技能 id → 显示名（都是 scope=3 的被动，见 gear_calc.PASSIVES）
    _PASSIVE_NAMES = {
        226: "冰海之潮Lv1", 227: "冰海之川Lv1",
        253: "冰海之潮Lv2", 254: "冰海之川Lv2",
        328: "川潮悲歌Lv2", 331: "川潮悲歌Lv3",
    }
    try:
        import gear_calc as _gcn
        _near_max = int(getattr(_gcn, 'NEAR_MAX', 3))
    except Exception:
        _near_max = 3
    detail = found[:_near_max]
    try:
        with open(os.path.join(HERE, 'out', 'near.json'), 'w', encoding='utf-8') as _f:
            _evs = []
            for _d, _p, _e, _g in detail:
                if _e is None:
                    continue
                _evid = ev_pos.get(tuple(_p)) if isinstance(_p, (tuple, list)) else None
                if _evid:
                    _evs.append([int(_e), int(_evid)])
            json.dump({'pos': [int(st.get('x') or 0), int(st.get('y') or 0)],
                       'map': int(st.get('map') or 0),
                       'eids': sorted(set(e for _d, _p, e, _g in detail if e is not None)),
                       'events': _evs}, _f)
    except Exception:
        pass
    rest = found[3:]
    for di, (dist2, mpos, eid, dmg) in enumerate(detail):
        if di > 0:
            lines.append("R")
        nm = str(DB["Enemies"][eid].get("name") or eid).split(":")[0]
        _ev0 = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None
        if isinstance(dmg, int) and dmg >= 100000000 and eid in _skill_eids:
            v, dt, ci = ("普攻失效·技能可解", "????", 3)
        else:
            v, dt, ci = (verdict_of(dmg, hp, maxhp) if eid in exact
                           else verdict_of(dmg, hp, maxhp, (DB["Enemies"][eid] or {}).get("atk"), dfn))
        lines.append("M|%s|%s|%s|%d|%s" % (nm, dt, v, ci, mana_suffix(exact, eid)))
        sk = SKILLS.get(str(eid))
        _parts = []
        if sk:
            for _type in ("光环", "召唤", "主动", "支援", "被动", "???"):
                _names2 = [n for (n, t) in sk if t == _type]
                if _names2:
                    _parts.append(_type + "：" + "/".join(_names2[:3]))
        _kill = _last_kills().get(int(eid))
        if _kill is not None and _kill.get('time'):
            _hm = _kill['time'][6:11].strip()
            _parts.append("上次击杀 " + _hm if _hm else "上次击杀过")
        if _parts:
            lines.append("S|" + "  ".join(_parts))
        _ev = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None
        try:
            with open(os.path.join(IO, 'dsh_passive.txt'), encoding='utf-8', errors='replace') as _pf:
                for _pl in _pf:
                    _pp = _pl.strip().split('|')
                    if len(_pp) >= 4 and _pp[0].isdigit():
                        _pmap[(int(_pp[0]), int(_pp[1]))] = (int(_pp[2]), int(_pp[3]))
        except OSError:
            pass
        try:
            with open(os.path.join(IO, 'dsh_charge.txt'), encoding='utf-8', errors='replace') as _cf:
                for _cl in _cf:
                    _cp = _cl.strip().split('|')
                    if len(_cp) >= 4 and _cp[0].isdigit():
                        _cmap[(int(_cp[0]), int(_cp[1]))] = (int(_cp[2]), int(_cp[3]))
        except OSError:
            pass
        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg, _ev) or bestgear_line(st, eid, dmg))
        # 光环怪的「当前伤害」来自地图红字（含光环），而「最优」是模型值（不含光环），
        # 两者相减没有意义，会把差值放大成好几千 → 不显示差值，并在标签上注明
        _aura = bool(sk) and any(t == '光环' for (_n, t) in sk)
        _geval = (str(bg[6]) if len(bg) > 6 else '') == 'g'
        # 只有在「有具体推荐数值、且该数值不是游戏裁决来的」时才提示未含光环；
        # 「当前已最优」「未计算」这种没有数值的行不要加这句
        if bg and _aura and eid in exact and not _geval and str(bg[2]).strip():
            try:
                _b = list(bg)
                if len(_b) >= 4:
                    _b[3] = ''
                if '未含光环' not in str(_b[1]):
                    _b[1] = str(_b[1]) + '（未含光环）'
                bg = tuple(_b)
            except Exception:
                pass
        if bg:
            lines.append("G|%d|%s|%s|%s|%d" % (bg[0], bg[1], bg[2], bg[3], bg[4]))
            if len(bg) > 5 and bg[5]:
                _sl = skill_tag_label(bg[5])
                if _sl:
                    lines.append("S|技能: %s → %s" % (_sl, bg[2]))
            _pk = (_pmap.get((int(eid), int(_ev))) if _ev is not None else None)
            if _pk is not None:
                _pn = _PASSIVE_NAMES.get(_pk[0])
                if _pn:
                    lines.append("D|被动: 建议切到 %s（受伤 %d）" % (_pn, _pk[1]))
                else:
                    lines.append("D|被动: 建议切换到 %d（受伤 %d）" % (_pk[0], _pk[1]))
            _ck = (_cmap.get((int(eid), int(_ev))) if _ev is not None else None)
            if _ck is not None:
                _stv, _cdmg = _ck
                lines.append("D|充能: 建议%s（受伤 %d）" % ("开启" if _stv == -1 else "关闭", _cdmg))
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
            v, dt, ci = (verdict_of(dmg, hp, maxhp) if eid in exact
                       else verdict_of(dmg, hp, maxhp, (DB["Enemies"][eid] or {}).get("atk"), dfn))
            _ex = exact.get(eid)
            _no = bool(_ex and _ex[1] in (1, 2))
            if dmg is None or dmg <= 0 or _no:
                lines.append("M|%s||%s|%d|%s" % (pad(nm, 8), "", 0, ""))
            else:
                lines.append("M|%s|%s|%s|%d|%s" % (pad(nm, 8), dt, v, ci, mana_suffix(exact, eid)))

    _recs = gear_recs()
    _cross = cross_exact_map()
    # multi-hop cross-map using cached monsters
    sw = set()
    for x in str(st.get("switches") or "").split(","):
        if x.strip():
            sw.add(int(x))
    visited_maps = {mid}
    known_maps = visited_maps_of() | {mid}
    frontier = [(mid, pos)]
    others = []
    for depth in range(4):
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
                dist_c = flood(cur_map, cur_pos, keys)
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
                if to not in known_maps:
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
                dist2 = flood(to, entry, keys)
                mobs2 = {}
                for x, y, eid2 in all_mobs:
                    if (x, y) in dist2:
                        mobs2[(x, y)] = eid2
                if not mobs2:
                    continue
                found2 = monster_lines(to, entry, mobs2, dist2, keys, atk, dfn, armor, miss, hp, maxhp, regen, hitrate)
                for dist3, mpos3, eid3, dmg3 in found2:
                    if eid3 in _cross:
                        dmg3 = _cross[eid3]
                    elif eid3 in _recs:
                        dmg3 = _recs[eid3][2]
                    elif eid3 in exact:
                        dmg3 = exact[eid3][0]
                    nm = str(DB["Enemies"][eid3].get("name") or eid3).split(":")[0]
                    v, dt, ci = verdict_of(dmg3, hp, maxhp, (DB["Enemies"][eid3] or {}).get("atk"), dfn)
                    others.append((to, eid3, nm, dmg3, dt, v, ci))
        frontier = nxt
        if not frontier:
            break
    # 已走过的图即使当前不可达，也列出怪物（只显示名字，方便查漏怪）
    _seen_maps = set(o[0] for o in others)
    for _m2 in sorted(known_maps):
        if _m2 == mid or _m2 in _seen_maps:
            continue
        _c = CACHE.get(str(_m2)) or {}
        _seen_e = set()
        for _mx, _my, _eid2 in (_c.get('mobs') or []):
            if _eid2 in _seen_e:
                continue
            _seen_e.add(_eid2)
            try:
                _nm2 = str(DB["Enemies"][_eid2].get("name") or _eid2).split(":")[0]
            except Exception:
                continue
            others.append((_m2, _eid2, _nm2, None, "", "", 0))

    _cleared_cross = load_cleared()
    others = [o for o in others if o[0] not in _cleared_cross]
    if not SHOW_CROSS:
        others = []

    if others:
        grouped = {}
        for to2, eid2, nm2, dmg2, dt2, v2, ci2 in others:
            key = (to2, eid2)
            row = grouped.get(key)
            if row is None:
                grouped[key] = [nm2, dmg2, dt2, v2, ci2, 1]
            else:
                row[5] += 1
                if dmg2 is not None and (row[1] is None or dmg2 > row[1]):
                    row[1] = dmg2
                    row[2] = dt2
                    row[3] = v2
                    row[4] = ci2
        by_map = {}
        for (to2, eid2), row in grouped.items():
            by_map.setdefault(to2, []).append(row)
        order = sorted(by_map.keys(), key=lambda m: -max(
            [(r[1] if r[1] is not None else -1) for r in by_map[m]]))
        lines.append("H|-- 其他可达图 %d 张（估算/精确）--" % len(order))
        shown = 0
        for mid2 in order:
            rows2 = sorted(by_map[mid2], key=lambda r: -(r[1] if r[1] is not None else -1))
            lines.append("H|图%d（%d 种）" % (mid2, len(rows2)))
            for nm2, dmg2, dt2, v2, ci2, cnt2 in rows2[:8]:
                shown += 1
                if shown > 24:
                    break
                label = nm2 + (" x%d" % cnt2 if cnt2 > 1 else "")
                if dmg2 is None or dmg2 <= 0:
                    lines.append("M|%s||%s|%d|%s" % ("  " + pad(label, 8), "", 0, ""))
                else:
                    lines.append("M|%s|%s|%s|%d|%s" % ("  " + pad(label, 8), dt2, v2, ci2, ""))
            if shown > 24:
                lines.append("H|（还有更多，未列出）")
                break
    try:
        ss = parse_ss(st)
        mark_visited(mid)
        for _sm in set(x[0] for x in ss):
            mark_visited(_sm)
        if not (st.get('allmobs') or []):
            mark_cleared(mid)
        cleared = load_cleared()
        seen = visited_maps_of()
        seen.add(mid)
        keys = dict(st.get("keys") or {})
        rows = []
        for m2 in (seen if SHOW_RES else ()):
            if m2 in cleared and m2 != mid:
                continue
            rr = resources_of(m2, ss)
            left2 = [r for r in rr if not r[4]]
            if not left2:
                continue
            if left2:
                rows.append((m2, left2))
        rows.sort(key=lambda kv: (0 if kv[0] == mid else 1, kv[0]))
        if rows:
            lines.append("H|-- 已走过的图 剩余 %d 张 --" % len(rows))
            for m2, left2 in rows:
                g2 = {}
                for kind, nm, rx, ry, _tk in left2:
                    g2[nm] = g2.get(nm, 0) + 1
                parts = ["%s×%d" % (nm, c) for nm, c in sorted(g2.items(), key=lambda kv: -kv[1])]
                tag = "（本图）" if m2 == mid else ""
                lines.append("B|图%d%s" % (m2, tag))
                body = " ".join(parts)
                for piece in wrap_s_line(body, 40):
                    lines.append("S|  " + piece)
    except Exception:
        pass
    wrapped = []
    for line in lines:
        if line.startswith("S|") and _disp_width(line[2:]) > 44:
            for piece in wrap_s_line(line[2:]):
                wrapped.append("S|" + piece)
        else:
            wrapped.append(line)
    try:
        _focus = False
        for _d3, _p3, _e3, _g3 in found:
            for _nm3, _tp3 in (SKILLS.get(str(_e3)) or []):
                if '集火' in str(_nm3) or '集火' in str(_tp3):
                    _focus = True
                    break
            if _focus:
                break
        _vals = []
        for _ln in wrapped:
            if _ln.startswith('M|'):
                _pp = _ln.split('|')
                if len(_pp) > 2 and _pp[2].strip().lstrip('+').isdigit():
                    _v2 = int(_pp[2].replace('+', ''))
                    if abs(_v2) < 100000000:
                        _vals.append(_v2)
        if _focus and len(_vals) > 1:
            wrapped.insert(1, 'B|集火合计: %d（%d 只）' % (sum(_vals), len(_vals)))
    except Exception:
        pass
    return wrapped


def main():
    loop = "--loop" in sys.argv
    _last_force = 0.0
    while True:
        # 自愈：结果文件超过 90 秒没更新，就远程触发一次强制刷新
        try:
            _age = time.time() - os.path.getmtime(os.path.join(IO, 'dsh_gear.txt'))
            if _age > 90 and time.time() - _last_force > 60:
                open(os.path.join(IO, 'force_refresh.flag'), 'w').write('1')
                _last_force = time.time()
        except Exception:
            pass
        st = read_state()
        lines = analyse(st) if st else ["H|等待游戏状态..."]
        text = "\n".join(lines)
        # st 为 None 只可能是从未成功读到过状态：首次启动仍写占位提示；
        # 已有上一帧内容时保留，避免 overlay 瞬间变空白
        _skip_write = False
        if st is None:
            try:
                _skip_write = os.path.getsize(NEXT) > 0
            except OSError:
                _skip_write = False
        try:
            if not _skip_write:
                # 原子写：overlay 每 400ms 读该文件，避免读到半截行
                _tmp = NEXT + ".tmp"
                with open(_tmp, "w", encoding="utf-8", newline="") as _nf:
                    _nf.write(text)
                os.replace(_tmp, NEXT)
        except Exception:
            pass
        try:
            json.dump(ADV, open(ADV_FILE, "w", encoding="utf-8"))
        except Exception:
            pass
        print("\n" + text)
        if not loop:
            break
        time.sleep(0.5)


if __name__ == "__main__":
    main()