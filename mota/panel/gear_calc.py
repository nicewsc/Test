"""枚举当前地图怪物的最优配装（按事件上下文），写出 dsh_gear.txt。"""

import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import live  # noqa: E402

GAME = live.GAME
IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
CALC = os.environ.get('DSH_CALC_EXE') or r'C:\Users\wsc\Desktop\MagicTower\helper\calc\Game.exe'
REQ = os.path.join(IO, 'calc_req.txt')
RESP = os.path.join(IO, 'calc_resp.txt')
LOG = os.path.join(IO, 'calc_log.txt')
OUT = os.path.join(IO, 'dsh_gear.txt')

# 超长战斗阈值（待测算，先保守）：超过这个回合数且不是回复流收益，就跳过
MAX_ROUNDS = 400

# 最近多少只怪做完整求值（面板显示与计算枚举都受它限制）
try:
    NEAR_MAX = max(1, int(os.environ.get('DSH_NEAR') or 3))
except (TypeError, ValueError):
    NEAR_MAX = 3


LOCK = os.path.join(IO, 'calc.lock')



def _pid_alive(pid):
    try:
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        ctypes.windll.kernel32.CloseHandle(h)
        return True
    except Exception:
        try:
            os.kill(int(pid), 0)
            return True
        except Exception:
            return False


def acquire_lock(timeout=300.0, wait=20.0):
    t0 = time.time()
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                owner = open(LOCK, 'r', encoding='ascii', errors='replace').read().strip()
                if owner and not _pid_alive(owner):
                    os.remove(LOCK)
                    continue
            except OSError:
                pass
            try:
                if time.time() - os.path.getmtime(LOCK) > timeout:
                    os.remove(LOCK)
                    continue
            except OSError:
                pass
            if time.time() - t0 > wait:
                return False
            time.sleep(0.5)
        except OSError:
            return False


def release_lock():
    try:
        owner = open(LOCK, 'r', encoding='ascii', errors='replace').read().strip()
    except OSError:
        return
    if owner != str(os.getpid()):
        return
    try:
        os.remove(LOCK)
    except OSError:
        pass







BLACK = os.path.join(IO, 'dsh_blacklist.txt')


def load_blacklist():
    out = set()
    try:
        with open(BLACK, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if line:
                    out.add(line)
    except OSError:
        pass
    return out


def add_blacklist_from_log():
    """把最后一条 EVAL（导致卡死的组合）记入黑名单。"""
    try:
        text = open(LOG, encoding='utf-8', errors='replace').read()
    except OSError:
        return
    evals = re.findall(r'EVAL ([0-9]+\|[0-9,]+\|[0-9]+)', text)
    if not evals:
        return
    parts = evals[-1].split('|')
    if len(parts) != 3:
        return
    key = parts[0] + '|' + parts[2] + '|' + parts[1]
    try:
        open(BLACK, 'a', encoding='utf-8').write(key + chr(10))
    except OSError:
        pass


def monster_events(st):
    """返回 [(eid, evid), ...]，按 eid 分组；每个事件单独算（光环/协同与位置有关）。"""
    px = int(st.get("x") or 0)
    py = int(st.get("y") or 0)
    best = {}
    for m in (st.get("allmobs") or []):
        nm = str(m.get("n", ""))
        if not nm.startswith("怪物"):
            continue
        eid = live.monster_id(nm)
        if eid is None:
            continue
        try:
            evid = int(m.get("ev") or 0)
        except (TypeError, ValueError):
            evid = 0
        try:
            d = abs(int(m.get("x") or 0) - px) + abs(int(m.get("y") or 0) - py)
        except (TypeError, ValueError):
            d = 9999
        old_row = best.get(eid)
        if old_row is None or d < old_row[1]:
            best[eid] = (evid, d)
    return [(eid, evid) for eid, (evid, _d) in best.items()]


def _panel_events(st):
    """面板写进 near.json 的「近处事件」（含 evid），位置/地图对得上才采用。

    面板用寻路距离选最近 3 只，这里用曼哈顿距离，两套口径在同种怪有多个刷新点时会选到
    不同的事件，导致 evid 对不上、结果被面板判成「仅近处计算」。以面板的选择为准。
    """
    try:
        with open(os.path.join(HERE, 'out', 'near.json'), encoding='utf-8') as f:
            d = json.load(f)
        if not isinstance(d, dict):
            return []
        if d.get('pos') != [int(st.get('x') or 0), int(st.get('y') or 0)]:
            return []
        if int(d.get('map') or 0) != int(st.get('map') or 0):
            return []
        out = []
        for pair in (d.get('events') or []):
            try:
                e, v = int(pair[0]), int(pair[1])
            except (TypeError, ValueError, IndexError):
                continue
            if e > 0 and v > 0:
                out.append((e, v))
        return out
    except Exception:
        return []


def events_for(st):
    """以面板选中的事件为准，补上其余怪物（其余仍用 monster_events 的结果）。"""
    me = monster_events(st) if st else []
    pan = _panel_events(st) if st else []
    if not pan:
        return me
    fix = dict(pan)
    out = []
    seen = set()
    for eid, evid in me:
        out.append((eid, fix.get(eid, evid)))
        seen.add(eid)
    for eid, evid in pan:
        if eid not in seen:
            out.append((eid, evid))
    return out


LOCKFIRST = os.path.join(IO, 'lock_first.flag')


def first_locked():
    return os.path.exists(LOCKFIRST)


_SCHOOL_CACHE = {'mtime': None, 'data': {}}


def load_schools():
    path = os.path.join(HERE, 'out', 'equip_schools.json')
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return {}
    if _SCHOOL_CACHE['mtime'] == mt:
        return _SCHOOL_CACHE['data']
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        data = {}
    _SCHOOL_CACHE['mtime'] = mt
    _SCHOOL_CACHE['data'] = data
    return data


def detect_school(st):
    """按是否拥有流派核心件判断走到哪一流。"""
    data = load_schools()
    if not data:
        return None
    owned = set(int(g) for g in (st.get('weapons') or []) + (st.get('armors') or [])
                + [g for g in (st.get('equips') or []) if g])
    for key in ('physical', 'magic'):
        anchors = set(int(x) for x in ((data.get(key) or {}).get('anchors') or []))
        if owned & anchors:
            return key
    return None


def school_allowed_ids(school):
    """返回该流派允许的装备 id 集合；中立件两派通用。"""
    data = load_schools()
    if not data:
        return None
    all_ids = set()
    for key in ('magic', 'physical'):
        all_ids |= set(int(x) for x in ((data.get(key) or {}).get('ids') or []))
    neutral = set(int(x) for x in (data.get('neutral_ids') or []))
    if school is None:
        return neutral if neutral else set()
    ids = set(int(x) for x in ((data.get(school) or {}).get('ids') or []))
    return ids | neutral


_DYN_CAL = {}

_CONFLICT_CACHE = {'mtime': None, 'pairs': []}


def load_conflicts():
    """读互斥装备对（例如 恐鳌之戒 vs 奥术指环）。"""
    path = os.path.join(HERE, 'out', 'equip_conflicts.json')
    try:
        mt = os.path.getmtime(path)
    except OSError:
        _CONFLICT_CACHE['pairs'] = []
        return []
    if _CONFLICT_CACHE['mtime'] == mt:
        return _CONFLICT_CACHE['pairs']
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        pairs = [tuple(int(v) for v in pr) for pr in (data.get('pairs') or []) if len(pr) == 2]
    except Exception:
        pairs = []
    _CONFLICT_CACHE['mtime'] = mt
    _CONFLICT_CACHE['pairs'] = pairs
    return pairs


def conflict_ok(arr):
    """一套装备里不能同时出现互斥对。"""
    pairs = load_conflicts()
    if not pairs:
        return True
    s2 = set(int(x) for x in arr if x)
    for a, b in pairs:
        if a in s2 and b in s2:
            return False
    return True


def cached_seed_combos(st, slots, limit=10):
    """从缓存取当前地图、当前怪的历史最优配装，作为搜索种子。"""
    try:
        _map = int(st.get('map') or 0)
        eids = set(int(k) for k in dict(monster_events(st)).keys())
    except Exception:
        return []
    if not eids:
        return []
    best = {}
    try:
        with open(os.path.join(IO, 'calc_cache.txt'), encoding='utf-8', errors='replace') as f:
            for ln in f:
                p = ln.rstrip('\n').split('|')
                if len(p) < 12 or p[0] != 'V4':
                    continue
                try:
                    if int(p[1]) != _map:
                        continue
                    eid = int(p[5])
                    if eid not in eids:
                        continue
                    if p[8] != '' or p[9] not in ('P-', 'P'):
                        continue
                    arr = [int(x) for x in p[7].split(',') if x != '']
                    dmg = int(float(p[-1]))
                except ValueError:
                    continue
                if dmg <= 0 or dmg >= 100000000:
                    continue
                arr = (arr + [0] * slots)[:slots]
                if eid not in best or dmg < best[eid][0]:
                    best[eid] = (dmg, tuple(arr))
    except OSError:
        return []
    return [list(k) for _d, k in best.values()][:limit]


_DUP_CACHE = {'mtime': None, 'ids': None}


def _dup_whitelist():
    """允许重复装备的 id 集合，来自 panel/allow_dup_items.json；按 mtime 热加载。"""
    path = os.path.join(HERE, 'allow_dup_items.json')
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return {8, 84}
    if _DUP_CACHE['mtime'] == mt and _DUP_CACHE['ids'] is not None:
        return _DUP_CACHE['ids']
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        ids = set(int(x) for x in (d.get('ids') or []))
    except Exception:
        ids = {8, 84}
    _DUP_CACHE['mtime'] = mt
    _DUP_CACHE['ids'] = ids
    return ids


def _owned_counts(st):
    """从状态里的 wcount（形如 "8:2;150:1"）解析每件装备的总拥有数量。

    注入端会导出「背包数量 + 身上穿着数量」，所以背包里有两件、只穿一件时也能识别。
    旧快照没有这个字段，返回 {}。
    """
    s = st.get('wcount')
    if not isinstance(s, str) or not s:
        return {}
    out = {}
    for part in s.split(';'):
        if ':' not in part:
            continue
        k, v = part.split(':', 1)
        try:
            k = int(k)
            v = int(v)
        except ValueError:
            continue
        if k > 0 and v > 0:
            out[k] = v
    return out


def _allowed_dups(st):
    """每件装备最多能穿几件。

    游戏允许同名装备占多格，但这种情况很少，所以只对白名单里的装备放开，
    且必须确实拥有 >=2 件（优先用 wcount；旧快照没有时退回「身上穿着 >=2 件」）。
    """
    wl = _dup_whitelist()
    owned = _owned_counts(st)
    if owned:
        return {g: n for g, n in owned.items() if n >= 2 and g in wl}
    cnt = {}
    for g in (st.get('equips') or []):
        try:
            g = int(g)
        except (TypeError, ValueError):
            continue
        if g:
            cnt[g] = cnt.get(g, 0) + 1
    return {g: n for g, n in cnt.items() if n >= 2 and g in wl}


def dup_ok(arr, allow):
    seen = {}
    for g in arr:
        if not g:
            continue
        seen[g] = seen.get(g, 0) + 1
        if seen[g] > allow.get(g, 1):
            return False
    return True


_ZERO_STAT = {'ids': None}


def _zero_stat_ids():
    """DB 里「所有数值字段都是 0、名字也没有后缀效果」的装备 id。

    典型是分类到武器表的消耗品（123 次级净化药水、175 仙灵榴弹），
    选进候选等同空格。带后缀（如 `:A15`）或任一数值非零的装备不算。
    """
    if _ZERO_STAT['ids'] is not None:
        return _ZERO_STAT['ids']
    out = set()
    try:
        # 只扫 Weapons：本游戏的装备全部在武器表里（armors 为空），
        # 两张表的 id 会撞车（Armors[8] 是空行），一起扫会把正常装备误判成零值件。
        for kind in ('Weapons',):
            rows = live.DB.get(kind) or []
            for i, r in enumerate(rows):
                if not r or i == 0:
                    continue
                name = str(r.get('name') or '')
                if ':' in name:
                    continue
                nums = []
                for k in ('atk', 'pdef', 'mdef', 'str_plus', 'dex_plus', 'int_plus', 'agi_plus'):
                    try:
                        nums.append(int(r.get(k) or 0))
                    except (TypeError, ValueError):
                        nums.append(0)
                if all(x == 0 for x in nums):
                    out.add(i)
    except Exception:
        return set()
    _ZERO_STAT['ids'] = out
    return out


def build_combos(st):
    slots = int(st.get("slots") or 2)
    cur = [int(x) if x else 0 for x in (st.get("equips") or [])][:slots]
    while len(cur) < slots:
        cur.append(0)
    owned = list(st.get("weapons") or []) + list(st.get("armors") or []) + [g for g in cur if g]
    items = [0] + sorted(set(int(g) for g in owned))
    # 过滤「零属性件」：次级净化药水(123)、仙灵榴弹(175) 这类被归到武器表的消耗品，
    # 所有数值字段都是 0、名字也没有后缀效果，选进候选等同于空格，只会让推荐看着莫名其妙。
    # 当前装备着的保留（否则当前组合会从候选里消失）。
    try:
        _zeros = _zero_stat_ids()
        if _zeros:
            items = [g for g in items if g == 0 or g not in _zeros or g in cur]
    except Exception:
        pass
    # 章节装备池：按当前地图限定候选（装备池来自历史存档统计）
    try:
        _pools = json.load(open(os.path.join(HERE, 'out', 'chapter_pools.json'), encoding='utf-8'))
        _mid = int(st.get('map') or 0)
        for _k in sorted(_pools, key=lambda x: int(x)):
            _p = _pools[_k]
            if int(_p.get('min_map') or 0) <= _mid <= int(_p.get('max_map') or 10 ** 9):
                _allow = set(int(x) for x in (_p.get('ids') or []))
                _keep = [g for g in items if g == 0 or g in _allow or g in cur]
                if len(_keep) > 1:
                    items = [0] + sorted(set(_keep) - {0})
                _cap = int(_p.get('slots') or 0)
                if _cap > 0:
                    slots = min(slots, _cap)
                    cur = cur[:slots]
                    while len(cur) < slots:
                        cur.append(0)
                break
    except Exception:
        pass
    # 第三章起：按流派限定候选（中立件通用）
    try:
        _mid0 = int(st.get('map') or 0)
        if _mid0 > 124:
            _school = detect_school(st)
            _data = load_schools()
            _magic = set(int(x) for x in ((_data.get('magic') or {}).get('ids') or []))
            _phys = set(int(x) for x in ((_data.get('physical') or {}).get('ids') or []))
            if _school is None:
                _banned = _magic | _phys
            elif _school == 'magic':
                _banned = _phys
            else:
                _banned = _magic
            _keep2 = [g for g in items if g == 0 or (g not in _banned) or g in cur]
            if len(_keep2) > 1:
                items = [0] + sorted(set(_keep2) - {0})
    except Exception:
        pass
    # 5 格以上：组合数超阈值时，把池子收敛到「在穿 + 4 件备选」，保证可全枚举
    try:
        if slots >= 5:
            import math as _m
            _nz = len([g for g in items if g])
            _tot = sum(_m.comb(_nz, k) for k in range(slots + 1))
            if _tot > 1500:
                import surrogate as _sg
                _w = _sg.item_weights()
                _worn = [g for g in cur if g]
                _unk = [g for g in items if g and g not in _w]
                _rest = sorted([g for g in items if g and g not in _worn and g not in _unk],
                               key=lambda i: _w.get(i, 0.0))
                _budget = max(0, (slots + 4) - len(_worn) - len(_unk))
                _keep = _worn + _unk + _rest[:_budget]
                items = [0] + sorted(set(_keep))
    except Exception:
        if os.environ.get('DSH_DEBUG'):
            import traceback
            traceback.print_exc()
    _allow = _allowed_dups(st)
    combos = []
    if slots == 2:
        if first_locked():
            a0 = cur[0] if cur else 0
            for b in items:
                if b == a0 and b != 0:
                    continue
                combos.append([a0, b])
        else:
            import itertools as _it
            for c in _it.combinations_with_replacement(items, 2):
                if not dup_ok(c, _allow):
                    continue
                combos.append(list(c))
    else:
        import math
        _nz2 = len([g for g in items if g])
        total = sum(math.comb(_nz2, k) for k in range(slots + 1))
        if total <= 1500:
            # 组合数可控：直接全枚举（允许重复装备）
            import itertools
            for c in itertools.combinations_with_replacement(items, slots):
                if not dup_ok(c, _allow):
                    continue
                combos.append(list(c))
        else:
            # 组合爆炸：按优先级拼候选，最后统一去重保序截断。
            # 顺序：当前 → 未知权重试穿 → 缓存种子及单格邻域 → 全部单格替换 → 加权前 200
            # （先追加再截断会把后加的高优先级候选整段切掉，故先拼序列）
            import itertools
            import surrogate
            _w = surrogate.item_weights()
            _seen = set()
            _prio = []

            def _push(c):
                key = tuple(c)
                if key in _seen:
                    return
                _seen.add(key)
                _prio.append(list(c))

            _push(cur[:])
            # 新装备保护：权重未知（从没模拟过）的装备，逐槽位强制试一遍
            _unk = [i for i in items if i and i not in _w]
            for _g in _unk:
                for _slot in range(slots):
                    _c = cur[:]
                    _c[_slot] = _g
                    if not dup_ok(_c, _allow):
                        continue
                    _push(_c)
            # 缓存种子：历史最优组合本身 + 每个种子的一格替换邻域
            for _sd in cached_seed_combos(st, slots):
                _push(_sd)
                for _slot in range(slots):
                    for _g in items:
                        if _g == _sd[_slot]:
                            continue
                        _c = _sd[:]
                        _c[_slot] = _g
                        if not dup_ok(_c, _allow):
                            continue
                        _push(_c)
            # 全部单格替换
            for slot in range(slots):
                for g in items:
                    if g == cur[slot]:
                        continue
                    c = cur[:]
                    c[slot] = g
                    if not dup_ok(c, _allow):
                        continue
                    _push(c)
            # 加权兜底填充（组合爆炸时才走到这里；上限保持 200：种子邻域可能几百条，收小会切掉单格替换）
            _pool = sorted([i for i in items if i], key=lambda i: _w.get(i, 0.0))
            _k = min(len(_pool), max(slots + 6, 12))
            _pool = _pool[:_k]
            _cands = []
            for c in itertools.combinations(_pool, slots):
                _cands.append((sum(_w.get(i, 0.0) for i in c), list(c)))
            _cands.sort(key=lambda t: t[0])
            for _sc, c in _cands[:200]:
                _push(c)
            combos = _prio[:200]
    # 首格锁定开关：用户开着时，只保留首格不变的组合
    try:
        if first_locked() and slots >= 2:
            _fl = [c for c in combos if c and c[0] == cur[0]]
            if _fl:
                combos = _fl
    except Exception:
        pass
    combos = [c for c in combos if conflict_ok(c)]
    # 格子已开满且装备够用时，不允许「空着格子」的推荐
    try:
        _nz_items = len([g for g in items if g])
        if slots >= 3 and _nz_items >= slots:
            _full = [c for c in combos if len([g for g in c if g]) >= slots]
            if _full:
                combos = _full
    except Exception:
        pass
    if cur not in combos:
        combos.append(cur[:])
    # 当前配装固定放第一位：计算器据此输出 nowin / 耗蓝
    combos = [cur[:]] + [c for c in combos if c != cur]
    # 一并返回过滤后的 items：章节池 / 流派禁用 / 动态裁剪都已生效，供 G 阶段复用
    return slots, cur, combos, items




_UNSUPPORTED = {'n': 0}


def _invalid(v):
    """计算失败的哨兵。

    -1  真异常（Ruby rescue / core BUG）
    -2  core 能跑但这只怪的机制没实现（core 的 NotImplementedError）
    两者都不能当成「回血 2 点」参与比较。
    """
    return v == -1 or v == -2


def _eval_ok(v):
    """游戏内求值结果是否可用。

    负数代表回血，是有效值；要排除的是：
      -1 / -2  求值失败 / 机制未实现（core 的哨兵）
      >= 1e8   无法战胜
      <= -1e8  错误哨兵
    """
    if v is None or _invalid(v):
        return False
    return -100000000 < v < 100000000



def _enemy_stats(eid):
    """怪物攻击 / 防御 / 生命上限；查不到时返回保守值。"""
    foe = (live.DB.get("Enemies") or [None] * 2000)
    try:
        row = foe[int(eid)]
    except Exception:
        row = None
    if not row:
        return (0, 0, 1)
    return (int(row.get("atk") or 0), int(row.get("pdef") or 0), int(row.get("maxhp") or 1))


# 破防（armorbreak）、固伤、主动技能会让裸攻防的回合数严重高估：
# 实际几回合打完的组合，按「面板攻击 - 怪物防御」可能算成几十上百回合，
# 于是模拟前就被 rounds > max_rounds 丢掉，连带丢掉真正的最优解。
# 只对确有破防/技能的状态保守放大 per（缩小回合数），并放宽上限；
# 不取消上限，避免 400+ 回合的慢模拟拖垮刷新。
PIERCE_PER_SCALE = 2.0


def _pierce_or_skill(st):
    """状态里是否有破防、固伤或已装备的主动技能（有则裸攻防回合数不可全信）。

    注意：不能用 st['skills'] —— 那是「已学会」的技能列表，几乎永远非空，
    拿它判断等于无条件放宽，会把 400+ 回合的长战送进模拟拖到超时。
    这里只看破防、固伤、以及 combo 里真正装备上的技能。
    """
    try:
        if float(st.get('armorbreak') or 0) > 0:
            return True
        if float(st.get('skilldam') or 0) > 0:
            return True
    except (TypeError, ValueError):
        pass
    return any(x for x in (st.get('combo') or []))


def _combo_ok(st, eid, arr, cur, max_rounds=MAX_ROUNDS):
    """过滤掉「双方都打不出伤害」和「超长战斗」的组合。"""
    try:
        base_atk = int(st.get("atk") or 0) - sum(live.gear_atk(g) for g in cur if g)
        base_def = int(st.get("defv") or 0) - sum(live.gear_pdef(g) for g in cur if g)
        atk = base_atk + sum(live.gear_atk(g) for g in arr if g)
        dfn = base_def + sum(live.gear_pdef(g) for g in arr if g)
    except Exception:
        return True
    eatk, epdef, ehp = _enemy_stats(eid)
    per = atk - epdef
    if per <= 0 and eatk - dfn <= 0:
        return False          # 双方都打不动 → 死循环
    if per <= 0:
        return True           # 只是打不动，怪物能打你，有限回合
    _limit = max_rounds
    if _pierce_or_skill(st):
        per = int(per * PIERCE_PER_SCALE)
        _limit = max_rounds * 2
    rounds = (ehp + per - 1) // per
    if rounds > _limit:
        return False
    return True



CTX = os.path.join(IO, 'last_full.json')



TRAIN = os.path.join(HERE, 'out', 'train.jsonl')


def _log_sample(st, eid, ids, tag, dmg):
    """记录一条精确模拟样本，供公式层拟合使用。"""
    try:
        if _invalid(dmg) or dmg >= 9999999999999:
            return
        if os.path.exists(TRAIN) and os.path.getsize(TRAIN) > 8 * 1024 * 1024:
            return
        row = {
            'eid': int(eid),
            'ids': [int(x) for x in ids],
            'tag': tag or '',
            'dmg': int(dmg),
            'lv': int(float(st.get('level') or 0)),
            'atk': int(float(st.get('atk') or 0)),
            'dfn': int(float(st.get('dfn') or 0)),
            'mdef': int(float(st.get('mdef') or 0)),
            'maxhp': int(float(st.get('maxhp') or 0)),
            'sp': int(float(st.get('sp') or 0)),
        }
        with open(TRAIN, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    except (TypeError, ValueError, OSError):
        pass


# 只有这几个变量真的会改变战斗结果；把 vsel 整个塞进签名会让无关变量
# （计时、步数一类）把缓存冲掉，每次刷新都重算 6 格全枚举。
# 163/292 亡灵协同、192 灼伤、193 中毒、181 充能、226/227/284 被动、232 状态、
# 130 攻速补偿、231/237 夜魔祭品、301 带 buff25 时的攻速加成。
_CTX_VSEL = ('130', '163', '181', '192', '193', '226', '227', '231', '232',
             '237', '284', '292', '301')


def _near_eids(st, events):
    """与 _three_phase 里 near 的选取保持同一口径（near.json 坐标匹配优先）。"""
    try:
        _nf = os.path.join(HERE, 'out', 'near.json')
        with open(_nf, encoding='utf-8') as _f:
            _nj = json.load(_f)
        if isinstance(_nj, dict):
            _pos = [int(st.get('x') or 0), int(st.get('y') or 0)]
            if (_nj.get('pos') == _pos
                    and int(_nj.get('map') or 0) == int(st.get('map') or 0)):
                _eids = sorted(set(int(x) for x in (_nj.get('eids') or [])))
                # 空列表要退回曼哈顿，和 _three_phase 的 `if not near` 保持一致
                if _eids:
                    return _eids
        elif isinstance(_nj, list):
            _eids = sorted(set(int(x) for x in _nj))
            if _eids:
                return _eids
    except Exception:
        pass
    px = int(st.get('x') or 0)
    py = int(st.get('y') or 0)
    _dist = {}
    for m in (st.get('allmobs') or []):
        nm = str(m.get('n', ''))
        if not nm.startswith('怪物'):
            continue
        e2 = live.monster_id(nm)
        if e2 is None:
            continue
        try:
            d = abs(int(m.get('x') or 0) - px) + abs(int(m.get('y') or 0) - py)
        except (TypeError, ValueError):
            d = 9999
        if e2 not in _dist or d < _dist[e2]:
            _dist[e2] = d
    _order = sorted({e[0] for e in events}, key=lambda x: _dist.get(x, 9999))
    return sorted(_order[:NEAR_MAX])


def _hunt_digest():
    """dsh_hunt.txt 会被计算实例直接用于构造 Enemy_property（含猎手/光环），内容一变伤害就变。
    注意不能用 mtime：注入端每次导出都会重写这个文件。"""
    try:
        import hashlib
        with open(os.path.join(IO, 'dsh_hunt.txt'), 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()[:16]
    except Exception:
        return 'none'


def _ctx_sig(st, events):
    # 不含 x/y：位置的影响已经通过「近处怪集合 near」和「猎手/光环参数 hunt」体现；
    # 直接塞坐标只会让走两步就重算 9.5 秒。
    keys = ('map', 'equips', 'skills', 'combo', 'slots', 'weapons', 'armors',
            'atk', 'defv', 'armor', 'miss', 'atkspeed', 'hprecover', 'sprecover',
            'vampire', 'skilldam', 'armorbreak', 'prshield', 'rshield', 'level',
            'switches', 'v181', 'sp')
    parts = []
    for k in keys:
        parts.append('%s=%s' % (k, st.get(k)))
    _vsel = st.get('vsel') or {}
    _picked = []
    for _w in _CTX_VSEL:
        _v = _vsel.get(_w)
        if _v is None:
            try:
                _v = _vsel.get(int(_w))
            except (TypeError, ValueError):
                _v = None
        _picked.append('%s:%s' % (_w, _v))
    parts.append('vs=' + ','.join(_picked))
    hp = int(st.get('hp') or 0)
    maxhp = int(st.get('maxhp') or 1)
    parts.append('hp=%d' % ((hp * 50) // max(1, maxhp)))
    parts.append('ev=' + ','.join('%d:%d' % (e, v) for e, v in sorted(events)))
    # 真正被枚举的是 near（最近 3 只），ev 只保留每种怪的一个事件 id
    parts.append('near=' + ','.join(str(x) for x in _near_eids(st, events)))
    parts.append('hunt=' + _hunt_digest())
    parts.append('states=' + str(st.get('states')))
    # 候选生成逻辑的版本号：改了 build_combos 的过滤/优先级就把它 +1，
    # 否则旧签名命中缓存，改动要等下一次装备变化才生效。
    parts.append('cfg=zs1')
    return '|'.join(parts)


def _load_ctx():
    try:
        with open(CTX, encoding='utf-8') as f:
            d = json.load(f)
        return d.get('sig'), float(d.get('at') or 0)
    except Exception:
        return None, 0.0


def _save_ctx(sig):
    try:
        _atomic_write(CTX, json.dumps({'sig': sig, 'at': time.time()}, ensure_ascii=False))
    except Exception:
        pass


def _read_rows():
    rows = []
    try:
        with open(OUT, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) < 4:
                    continue
                try:
                    rows.append((int(parts[0]), int(parts[1]),
                                 [int(x) for x in parts[2].split(',') if x != ''],
                                 int(parts[3])))
                except ValueError:
                    continue
    except OSError:
        return []
    return rows


def refresh(quiet=False):
    _UNSUPPORTED['n'] = 0
    if not acquire_lock(wait=0.0):
        if not quiet:
            print('另一个计算正在进行，跳过')
        return []
    try:
        try:
            st = live.read_state()
            events = events_for(st) if st else []
            if st and events:
                _sig = _ctx_sig(st, events)
                _old, _at = _load_ctx()
                if _old == _sig and time.time() - _at < 600:
                    # 签名一致 ⇒ 影响伤害的输入全都一样，当前伤害不可能变。
                    # 这里以前会调一次 _emit_current「刷新当前伤害」，但它对每只怪
                    # 各做一次游戏内求值（3s + 6s 超时），实测一次要 46 秒，
                    # 而结果必然和上次相同。直接复用即可。
                    _rows = _read_rows()
                    if _rows:
                        # 结果仍然有效，但要刷新 mtime：verify.py 和 live 的自愈
                        # 都靠「dsh_gear.txt 够新」判断这一轮刷新成功。
                        try:
                            os.utime(OUT, None)
                        except OSError:
                            pass
                        return _rows
                _res = _refresh_locked(quiet)
                if _res:
                    _save_ctx(_sig)
                return _res
        except Exception:
            pass
        _rows = _read_rows()
        if _rows:
            return _rows
        return _refresh_locked(quiet)
    finally:
        release_lock()



SKILL_TYPES = {}
try:
    _st = json.load(open(os.path.join(HERE, "out", "skill_types.json"), encoding="utf-8"))
    SKILL_TYPES = _st.get("player") or {}
except Exception:
    SKILL_TYPES = {}



SKILL_SP = {}
try:
    _db = json.load(open(os.path.join(HERE, 'out', 'database.json'), encoding='utf-8'))
    for _i, _row in enumerate(_db.get('Skills') or []):
        if _row and _row.get('sp_cost') is not None:
            try:
                SKILL_SP[_i] = int(_row.get('sp_cost') or 0)
            except (TypeError, ValueError):
                pass
except Exception:
    SKILL_SP = {}



COST_FILE = os.path.join(HERE, 'out', 'skill_costs.json')


def _load_costs():
    try:
        with open(COST_FILE, encoding='utf-8') as f:
            return json.load(f) or {}
    except Exception:
        return {}


def _save_costs(d):
    try:
        _atomic_write(COST_FILE, json.dumps(d, ensure_ascii=False))
    except Exception:
        pass


def _read_exact_sp():
    try:
        with open(os.path.join(IO, 'dsh_mobexact.txt'), encoding='utf-8') as f:
            for line in f:
                p2 = line.strip().split('|')
                if len(p2) >= 4:
                    return int(p2[2])
    except Exception:
        pass
    return None


def _probe_skill_sp(st, events, cur, slots, sid, timeout=8.0):
    """实测某技能放在槽1时的耗蓝增量。"""
    if not events:
        return None
    eid, evid = events[0]
    payload = ','.join(str(x) for x in cur)

    import calc_server

    def ask(tag):
        for _attempt in range(3):
            if os.path.exists(RESP):
                os.remove(RESP)
            line = '%d|%s|%d|%d' % (eid, payload, slots, evid)
            if tag:
                line += '|' + tag
            with open(REQ, 'w', encoding='ascii') as f:
                f.write('SEQ %d\n%s' % (time.time_ns(), line))
            calc_server.ensure()
            t0 = time.time()
            while time.time() - t0 < timeout:
                if os.path.exists(RESP):
                    try:
                        text = open(RESP, encoding='utf-8').read()
                    except Exception:
                        text = ''
                    for row in text.splitlines():
                        cols = row.rsplit('|', 2)
                        if len(cols) >= 3:
                            body, spv, tg = cols[0], cols[1], cols[2]
                            if tg == (tag or ''):
                                try:
                                    return int(float(spv)) if spv else 0
                                except ValueError:
                                    return 0
                    break
                time.sleep(0.05)
            time.sleep(0.3)
        return None

    base = ask('')
    if base is None:
        return None
    sp = ask('k0_%d' % sid)
    if sp is None:
        return None
    return max(0, sp - base)


def ensure_skill_costs(st, events, cur, slots):
    costs = _load_costs()
    # 版本/上下文校验必须放在最前面：旧版本（耗蓝列恒为空时）实测出来的 0
    # 只要还留在文件里，蓝量不足时就永远走不到重测，0 会一直生效。
    try:
        ctx = 'v2|%s|%s' % (int(float(st.get('level') or 0)), int(float(st.get('maxsp') or 0)))
    except (TypeError, ValueError):
        ctx = 'v2|0|0'
    if costs.get('__ctx__') != ctx:
        for k in list(costs):
            if k != '__ctx__':
                del costs[k]
        costs['__ctx__'] = ctx
        _save_costs(costs)
    # 蓝量太低时技能会被游戏跳过，测不出真实耗蓝 → 本轮不测，沿用已有值
    try:
        _mp = float(st.get('sp') or 0)
        _maxmp = float(st.get('maxsp') or 0)
    except (TypeError, ValueError):
        _mp, _maxmp = 0.0, 0.0
    if _maxmp > 0 and _mp < _maxmp * 0.5:
        return costs
    changed = False
    for sid in (st.get('skills') or []):
        sid = int(sid)
        if str(sid) not in costs or str(sid) == '__ctx__':
            v = _probe_skill_sp(st, events, cur, slots, sid)
            if v is not None:
                costs[str(sid)] = v
                changed = True
    if changed:
        _save_costs(costs)
    return costs


def active_skills(st, costs=None):
    out = []
    try:
        maxsp = int(float(st.get('maxsp') or 0))
    except (TypeError, ValueError):
        maxsp = 0
    for sid in (st.get("skills") or []):
        try:
            sid = int(sid)
        except (TypeError, ValueError):
            continue
        if SKILL_TYPES.get(str(sid)) != "主动":
            continue
        if costs is not None:
            c = costs.get(str(sid)) if isinstance(costs, dict) else None
            try:
                mp = int(float(st.get('sp') or 0))
            except (TypeError, ValueError):
                mp = 0
            if c is not None and c > mp:
                continue
        out.append(sid)
    return out


def slot_advice(st, events, cur, slots, cur_dmg, limit=3, timeout=20.0):
    """固定当前装备，对最近 N 只受伤怪逐个槽位试技能；失败返回 {}。"""
    skills = active_skills(st)
    if not skills:
        return {}
    px = int(st.get("x") or 0)
    py = int(st.get("y") or 0)
    dist = {}
    for m in (st.get("allmobs") or []):
        nm = str(m.get("n", ""))
        if not nm.startswith("怪物"):
            continue
        eid = live.monster_id(nm)
        if eid is None:
            continue
        try:
            d = abs(int(m.get("x") or 0) - px) + abs(int(m.get("y") or 0) - py)
        except (TypeError, ValueError):
            d = 9999
        if eid not in dist or d < dist[eid]:
            dist[eid] = d

    hurt = [e for e in events if cur_dmg.get(e[0], 0) > 0]
    hurt.sort(key=lambda e: dist.get(e[0], 9999))
    targets = hurt[:limit]
    if not targets:
        return {}

    tags = []
    for sid in skills:
        for slot in range(10):
            tags.append("k%d_%d" % (slot, sid))
    lines = []
    for eid, evid in targets:
        payload = ','.join(str(x) for x in cur)
        for tag in tags:
            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))

    import calc_server
    seq = 'SEQ %d' % time.time_ns()
    if os.path.exists(RESP):
        os.remove(RESP)
    with open(REQ, 'w', encoding='ascii') as f:
        f.write(seq + '\n' + '\n'.join(lines))
    calc_server.ensure()
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.exists(RESP):
            break
        try:
            if calc_server.beat_age() > 600.0:
                return {}
        except Exception:
            pass
        time.sleep(0.05)
    if not os.path.exists(RESP):
        return {}
    out = {}
    try:
        with open(RESP, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) < 5:
                    continue
                try:
                    eid = int(parts[0])
                    dmg = int(parts[3])
                except ValueError:
                    continue
                tag = parts[5] if len(parts) > 5 else ''
                if _invalid(dmg) or not tag:
                    continue
                if eid not in out or dmg < out[eid][1]:
                    out[eid] = (tag, dmg)
    except OSError:
        return {}
    return out



def quick_check(st, events, cur, slots, timeout=15.0):
    """当前装备 + 单件替换的快速评估，返回 {eid: (cur_dmg, best_dmg)}。"""
    combos = [cur[:]]
    items = [0] + sorted(set(list(st.get('weapons') or []) + list(st.get('armors') or [])))
    for g in items:
        for c in ([g, cur[1]], [cur[0], g]):
            if c not in combos:
                combos.append(c)
    lines = []
    for eid, evid in events:
        payload = ';'.join(','.join(str(x) for x in c) for c in combos)
        lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))

    import calc_server
    seq = 'SEQ %d' % time.time_ns()
    if os.path.exists(RESP):
        os.remove(RESP)
    with open(REQ, 'w', encoding='ascii') as f:
        f.write(seq + '\n' + '\n'.join(lines))
    calc_server.ensure()
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.exists(RESP):
            break
        try:
            if calc_server.beat_age() > 600.0:
                return {}
        except Exception:
            pass
        time.sleep(0.05)
    if not os.path.exists(RESP):
        return {}
    out = {}
    try:
        with open(RESP, encoding='utf-8', errors='replace') as f:
            for line in f:
                parts = line.strip().split('|')
                if len(parts) < 4:
                    continue
                try:
                    eid = int(parts[0])
                    ids = [int(x) for x in parts[2].split(',') if x != '']
                    dmg = int(parts[3])
                except ValueError:
                    continue
                if _invalid(dmg):
                    continue
                rec = out.get(eid)
                if rec is None:
                    rec = [None, dmg]
                    out[eid] = rec
                if ids[:slots] == cur[:slots] and len(ids) == slots:
                    rec[0] = dmg
                if dmg < rec[1]:
                    rec[1] = dmg
    except OSError:
        return {}
    return dict((k, (v[0], v[1])) for k, v in out.items() if v[0] is not None)



STATE = os.path.join(GAME, 'dsh_state.json')
WORLD = os.path.join(IO, 'dsh_world.bin')


def _wait_world(timeout=1.0):
    """等世界快照追上状态文件，避免用旧快照计算。"""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            st_age = os.path.getmtime(STATE)
            wd_age = os.path.getmtime(WORLD)
        except OSError:
            return
        if wd_age >= st_age - 3.0:
            return
        time.sleep(0.1)




def _emit_current(st, events, cur, slots, timeout=8.0):
    """只算当前组合，让面板的「当前伤害」尽快刷新（计算器会顺手写 dsh_mobexact.txt）。"""
    # 正式计算持锁期间不要抢请求文件（会互相覆盖 RESP）
    if os.path.exists(LOCK):
        return
    if not events:
        return
    lines = []
    payload = ','.join(str(x) for x in cur)
    for eid, evid in events:
        lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))
    try:
        import calc_server
        seq = 'SEQ %d' % time.time_ns()
        if os.path.exists(RESP):
            os.remove(RESP)
        with open(REQ, 'w', encoding='ascii') as f:
            f.write(seq + '\n' + '\n'.join(lines))
        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                break
            time.sleep(0.05)
        if not os.path.exists(RESP):
            return
        rows2 = []
        try:
            with open(RESP, encoding='utf-8', errors='replace') as f:
                for line in f:
                    parts = line.strip().split('|')
                    if len(parts) < 4:
                        continue
                    try:
                        eid = int(parts[0])
                        dmg = int(parts[3])
                    except ValueError:
                        continue
                    if _invalid(dmg):
                        continue
                    rows2.append((eid, dmg))
        except OSError:
            return
        # 用游戏内「带猎手/光环」的求值（与地图红字同源）
        try:
            import ingame as _ig3
            _csv3 = ','.join(str(x) for x in cur[:slots])
            _gd3 = {}
            for _e3, _d3 in rows2:
                _r3 = _ig3.eval_once(_e3, slots, [_csv3], timeout=3.0)
                if _r3:
                    _v3 = _r3[0][1]
                    # 负数代表回血，是有效值；只排除 >=1e8 的「无法战胜」与 <=-1e8 的错误哨兵
                    if _eval_ok(_v3):
                        _gd3[_e3] = _v3
            if _gd3:
                rows2 = [(_e3, _gd3.get(_e3, _d3)) for _e3, _d3 in rows2]
        except Exception:
            pass
        # 当前伤害优先用游戏内求值（含光环），失败则用模型值
        try:
            import ingame as _ig6
            _csv6 = ','.join(str(x) for x in cur[:slots])
            _gd6 = {}
            for _e6, _d6 in rows2:
                _r6 = _ig6.eval_once(_e6, slots, [_csv6], timeout=6.0)
                if _r6:
                    _v6 = _r6[0][1]
                    # 同 _v3：负数回血保留，只排除两端哨兵
                    if _eval_ok(_v6):
                        _gd6[_e6] = _v6
            if _gd6:
                rows2 = [(_e6, _gd6.get(_e6, _d6)) for _e6, _d6 in rows2]
        except Exception:
            pass
        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))
    except Exception:
        pass



def _atomic_write(path, text):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(tmp, path)



_recovered_this_run = [False]


def _recover_server():
    if _recovered_this_run[0]:
        return
    _recovered_this_run[0] = True
    try:
        add_blacklist_from_log()
    except Exception:
        pass
    try:
        import calc_server
        calc_server.stop()
        calc_server.ensure()
    except Exception:
        pass


def _three_phase(st, events, cur, slots, quiet=True):
    """装备 → 技能 → 再装备（带最优技能），取三者最优。"""
    black = load_blacklist()
    try:
        _costs = ensure_skill_costs(st, events, cur, slots)
    except Exception:
        _costs = {}
    skills = active_skills(st, _costs)
    slot_tags = []
    try:
        _max_slot = int(os.environ.get('DSH_SKILL_SLOTS', '12'))
    except ValueError:
        _max_slot = 2
    # 同一技能摆在不同槽位伤害不同，且因怪而异（实测 eid 191 的 k5 是 k0 的 2.5 倍），
    # 所以要真正按槽位逐个试；按槽位优先排列（先 0 后 1…），技能多时靠上限截断。
    _MAX_SLOT_TAGS = 48
    _placed = set(int(x) for x in (st.get('combo') or []) if x)
    # 计算端把 combo 固定补到 10 格，slot>=10 的标签会被静默忽略（等于没放技能），
    # 所以这里也要按 10 封顶，避免高槽状态下拿到错误的「没技能」伤害。
    for slot in range(min(_max_slot, slots, 10)):
        for sid in skills:
            if sid in _placed:
                continue
            tag = 'k%d_%d' % (slot, sid)
            if tag in slot_tags:
                continue
            if len(slot_tags) >= _MAX_SLOT_TAGS:
                break
            slot_tags.append(tag)
        if len(slot_tags) >= _MAX_SLOT_TAGS:
            break

    def combos_for(eid, evid):
        keep = [c for c in combos if True]  # placeholder, replaced below
        return keep

    px = int(st.get('x') or 0)
    py = int(st.get('y') or 0)
    _dist = {}
    for m in (st.get('allmobs') or []):
        nm = str(m.get('n', ''))
        if not nm.startswith('怪物'):
            continue
        e2 = live.monster_id(nm)
        if e2 is None:
            continue
        try:
            d = abs(int(m.get('x') or 0) - px) + abs(int(m.get('y') or 0) - py)
        except (TypeError, ValueError):
            d = 9999
        if e2 not in _dist or d < _dist[e2]:
            _dist[e2] = d
    # 优先用面板写的 near.json（寻路距离），但必须坐标一致
    near = set()
    try:
        _nf = os.path.join(HERE, 'out', 'near.json')
        with open(_nf, encoding='utf-8') as _f:
            _nj = json.load(_f)
        if isinstance(_nj, dict):
            _pos = [int(st.get('x') or 0), int(st.get('y') or 0)]
            _mid = int(st.get('map') or 0)
            if _nj.get('pos') == _pos and int(_nj.get('map') or 0) == _mid:
                near = set(int(x) for x in (_nj.get('eids') or []))
        elif isinstance(_nj, list):
            near = set(int(x) for x in _nj)
    except Exception:
        near = set()
    if not near:
        near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:NEAR_MAX])

    import calc_server

    _timings = []
    _phase_deadline = time.time() + 180.0

    def ask(lines, timeout=25.0, label=''):
        import calc_server
        if time.time() > _phase_deadline:
            return []
        _t0 = time.time()
        seq = 'SEQ %d' % time.time_ns()
        if os.path.exists(RESP):
            os.remove(RESP)
        with open(REQ, 'w', encoding='ascii') as f:
            f.write(seq + '\n' + '\n'.join(lines))
        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                break
            try:
                if calc_server.beat_age() > 600.0:
                    return []
            except Exception:
                pass
            time.sleep(0.05)
        if not os.path.exists(RESP):
            globals()['_CONSEC_TIMEOUT'] = globals().get('_CONSEC_TIMEOUT', 0) + 1
            if globals()['_CONSEC_TIMEOUT'] >= 2:
                globals()['_CONSEC_TIMEOUT'] = 0
                try:
                    import calc_server
                    calc_server.stop()
                    time.sleep(1.0)
                    calc_server.start()
                except Exception:
                    pass
            else:
                _recover_server()
            _timings.append((label + '_timeout', round(time.time() - _t0, 2), 0))
            return []
        out = []
        try:
            # 批次结果可能还没写完：条数不足时稍等重读（最多 3 次）
            _last_size = -1
            _stable = 0
            _deadline = time.time() + min(timeout, 120.0)
            while time.time() < _deadline:
                out = []
                try:
                    _sz = os.path.getsize(RESP)
                except OSError:
                    _sz = -1
                _done = False
                with open(RESP, encoding='utf-8', errors='replace') as f:
                    for line in f:
                        if line.startswith('DONE|'):
                            _done = True
                            continue
                        parts = line.strip().split('|')
                        if len(parts) < 4:
                            continue
                        try:
                            eid = int(parts[0])
                            ids = [int(x) for x in parts[2].split(',') if x != '']
                            dmg = int(parts[3])
                        except ValueError:
                            continue
                        tag = parts[5] if len(parts) > 5 else ''
                        if dmg == -2:
                            _UNSUPPORTED['n'] += 1
                        out.append((eid, tag, ids, dmg))
                if _done and out:
                    break
                if len(out) >= len(lines):
                    break
                if _sz == _last_size:
                    _stable += 1
                    if _stable >= 2 and out:
                        break
                else:
                    _stable = 0
                _last_size = _sz
                time.sleep(0.05)
            for eid, tag, ids, dmg in out:
                try:
                    _log_sample(st, eid, ids, tag, dmg)
                except Exception:
                    pass
        except OSError:
            return []
        finally:
            _timings.append((label, round(time.time() - _t0, 2), len(out) if 'out' in dir() else 0))
        globals()['_CONSEC_TIMEOUT'] = 0
        return out

    # 候选装备
    slots, cur, combos_all, _items_all = build_combos(st)

    def equip_candidates(eid, evid):
        keep = [c for c in combos_all
                if _combo_ok(st, eid, c, cur)
                and ('%d|%d|%s' % (eid, evid, ','.join(str(x) for x in c))) not in black]
        return keep or [cur]

    # 阶段 A：装备（当前技能）
    def quick_candidates(eid, evid):
        items2 = [0] + sorted(set(list(st.get('weapons') or []) + list(st.get('armors') or [])))
        cs = [cur[:]]
        for g in items2:
            for c in ([g, cur[1]], [cur[0], g]):
                if c not in cs:
                    cs.append(c)
        return cs

    lines = []
    # 面板只显示最近两只怪，远处的怪不参与计算
    for eid, evid in [(e, v) for e, v in events if e in near]:
        cand = equip_candidates(eid, evid) if eid in near else quick_candidates(eid, evid)
        payload = ';'.join(','.join(str(x) for x in c) for c in cand)
        lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))
    resA = ask(lines, 90.0, 'A')
    base = {}
    bestA = {}
    topA = {}
    for eid, tag, ids, dmg in resA:
        if _invalid(dmg):
            continue
        if ids[:slots] == cur[:slots]:
            base[eid] = dmg
        if eid not in bestA or dmg < bestA[eid][1]:
            bestA[eid] = (ids, dmg)
        lst = topA.setdefault(eid, [])
        lst.append((dmg, ids))
    for eid in topA:
        topA[eid] = [t[1] for t in sorted(topA[eid], key=lambda x: x[0])[:20]]

    # 阶段 A2：从 A 的最优出发再扩一圈（多轮单格替换）
    try:
        _pool = sorted({g for c in combos_all for g in c if g})
        _lock = first_locked()
        _lines2 = []
        _a2_seen = set()
        for _eid, _evid in [(e, v) for e, v in events if e in near]:
            _b = bestA.get(_eid)
            if not _b:
                continue
            _seeds = [list(_b[0][:slots])]
            for _ids in (topA.get(_eid) or [])[:2]:
                _s2 = list(_ids[:slots])
                if _s2 not in _seeds:
                    _seeds.append(_s2)
            for _arr in _seeds:
                for _slot in range(slots):
                    if _lock and _slot == 0:
                        continue
                    for _g in _pool + [0]:
                        if _g == _arr[_slot]:
                            continue
                        _c = _arr[:]
                        _c[_slot] = _g
                        if not dup_ok(_c, _allowed_dups(st)):
                            continue
                        if not conflict_ok(_c):
                            continue
                        _seen = (_eid, tuple(_c))
                        if _seen in _a2_seen:
                            continue
                        _a2_seen.add(_seen)
                        _lines2.append('%d|%s|%d|%d' % (
                            _eid, ','.join(str(x) for x in _c), slots, _evid))
        if _lines2:
            _lines2 = _lines2[:320]
            for _eid, _tag, _ids, _dmg in ask(_lines2, 60.0, 'A2'):
                if _invalid(_dmg):
                    continue
                if _eid not in bestA or _dmg < bestA[_eid][1]:
                    bestA[_eid] = (_ids, _dmg)
    except Exception:
        pass

    # 动态校准已停用（面板当前伤害改由游戏端直接写入）

    # 普攻打不动的怪（伤害 ≤0）也参与技能搜索：技能可能是固定伤害/破防
    near_pos = set(e for e in near
                   if bestA.get(e, (None, 0))[1] > 0 or skills)

    # 阶段 B：技能（当前装备），只看会受伤的怪
    hurt = [e for e in events
            if bestA.get(e[0], (None, 0))[1] > 0 and slot_tags and e[0] in near_pos]
    bestB = {}
    if hurt and slot_tags:
        lines = []
        for eid, evid in hurt:
            payload = ','.join(str(x) for x in cur)
            for tag in slot_tags:
                lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
        topB = {}
        for eid, tag, ids, dmg in ask(lines, 15.0, 'B'):
            if _invalid(dmg) or not tag:
                continue
            if eid not in bestB or dmg < bestB[eid][1]:
                bestB[eid] = (tag, dmg)
            topB.setdefault(eid, []).append((dmg, tag))
        for eid in topB:
            topB[eid] = [t[1] for t in sorted(topB[eid], key=lambda x: x[0])[:5]]

    # 阶段 C：带最优技能再枚举装备
    bestC = {}
    if bestB:
        lines = []
        for eid, evid in events:
            if eid not in near_pos:
                continue
            tag = bestB.get(eid)
            if not tag:
                continue
            # 只对 A 阶段的前几名装备复验技能，避免重复全枚举
            _eqs = list((topA.get(eid) or [cur])[:5])
            if cur not in _eqs:
                _eqs.append(cur)
            payload = ';'.join(','.join(str(x) for x in c) for c in _eqs)
            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag[0]))
        if lines:
            for eid, tag, ids, dmg in ask(lines, 18.0, 'C'):
                if _invalid(dmg):
                    continue
                if eid not in bestC or dmg < bestC[eid][1]:
                    bestC[eid] = (ids, dmg, tag)

    # 阶段 D：装备前 5 × 技能前 5 交叉验证
    bestD = {}
    try:
        if hurt and slot_tags:
            lines = []
            for eid, evid in hurt:
                if eid not in near_pos:
                    continue
                eqs = topA.get(eid) or [cur]
                tgs = topB.get(eid) or []
                if not tgs:
                    continue
                for eq in eqs[:3]:
                    payload = ','.join(str(x) for x in eq)
                    for tag in tgs[:3]:
                        lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
            if lines:
                for eid, tag, ids, dmg in ask(lines, 15.0, 'D'):
                    if _invalid(dmg):
                        continue
                    if eid not in bestD or dmg < bestD[eid][1]:
                        bestD[eid] = (ids, dmg, tag)
    except Exception:
        bestD = {}

    # 阶段 E：最近 3 只怪，装备前 20 × 全部槽位标签（兜住「换装备+换槽位」）
    bestE = {}
    try:
        px = int(st.get('x') or 0)
        py = int(st.get('y') or 0)
        dist = {}
        for m in (st.get('allmobs') or []):
            nm = str(m.get('n', ''))
            if not nm.startswith('怪物'):
                continue
            e2 = live.monster_id(nm)
            if e2 is None:
                continue
            try:
                d = abs(int(m.get('x') or 0) - px) + abs(int(m.get('y') or 0) - py)
            except (TypeError, ValueError):
                d = 9999
            if e2 not in dist or d < dist[e2]:
                dist[e2] = d
        near = []
        try:
            _nf2 = os.path.join(HERE, 'out', 'near.json')
            if time.time() - os.path.getmtime(_nf2) < 20:
                with open(_nf2, encoding='utf-8') as _f2:
                    _nj2 = json.load(_f2)
                # 与 _near_eids 同口径：dict 要 pos/map 与当前状态一致才采用，list 保持兼容
                if isinstance(_nj2, dict):
                    _pos2 = [int(st.get('x') or 0), int(st.get('y') or 0)]
                    if (_nj2.get('pos') == _pos2
                            and int(_nj2.get('map') or 0) == int(st.get('map') or 0)):
                        near = sorted(set(int(x) for x in (_nj2.get('eids') or [])))
                elif isinstance(_nj2, list):
                    near = sorted(set(int(x) for x in _nj2))
        except Exception:
            near = []
        if not near:
            near = sorted([e[0] for e in events], key=lambda x: dist.get(x, 9999))[:NEAR_MAX]
        all_tags = list(slot_tags)
        lines = []
        if all_tags:
            for eid, evid in events:
                if eid not in near_pos:
                    continue
                eqs = topA.get(eid) or [cur]
                if cur not in eqs:
                    eqs = eqs + [cur]
                for eq in (eqs[:3] if first_locked() else eqs[:8]):
                    payload = ','.join(str(x) for x in eq)
                    for tag in all_tags:
                        lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
        if lines:
            for eid, tag, ids, dmg in ask(lines, 20.0, 'E'):
                if _invalid(dmg):
                    continue
                if eid not in bestE or dmg < bestE[eid][1]:
                    bestE[eid] = (ids, dmg, tag)
    except Exception:
        bestE = {}

    # 阶段 F：最近 3 只，试「两个槽位同时换技能」
    bestF = {}
    try:
        if skills and near:
            lines = []
            pairs = []
            try:
                _sk = int(os.environ.get('DSH_SKILL_SLOTS', '12'))
            except ValueError:
                _sk = 2
            for a in skills:
                for b in skills:
                    # 同一技能不能摆两次（游戏里不合法）
                    if a == b:
                        continue
                    pairs.append((0, a, 1, b))
            # 双技能组合成本高：每只怪最多试 80 种组合
            pairs = pairs[:80]
            for eid, evid in events:
                if eid not in near_pos:
                    continue
                eq = (bestE.get(eid) or bestA.get(eid) or (cur, 0))[0]
                payload = ','.join(str(x) for x in eq)
                for i, a, j, b in pairs:
                    arr = [-1] * 12
                    arr[i] = a
                    arr[j] = b
                    tag = 'c' + ','.join(str(x) for x in arr)
                    lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
            if lines:
                for eid, tag, ids, dmg in ask(lines, 20.0, 'F'):
                    if _invalid(dmg):
                        continue
                    if eid not in bestF or dmg < bestF[eid][1]:
                        bestF[eid] = (ids, dmg, tag)
    except Exception:
        bestF = {}

    # 阶段 G：邻域精修（适配 3~6 格，两轮单格替换）
    bestG = {}
    try:
        # 只用 build_combos 过滤后的池子（章节池 / 流派禁用 / 动态裁剪已生效），
        # 并确保当前在穿的装备仍在候选里
        items2 = sorted(set([0] + list(_items_all) + [g for g in cur if g]))
        for eid, evid in events:
            if eid not in near_pos:
                continue
            base_ids = None
            base_dmg = None
            base_tag = ''
            for cand in (bestF.get(eid), bestE.get(eid), bestC.get(eid), bestA.get(eid)):
                if cand:
                    if base_dmg is None or cand[1] < base_dmg:
                        base_ids = cand[0]
                        base_dmg = cand[1]
                        base_tag = cand[2] if len(cand) > 2 else ''
            if base_ids is None:
                continue
            cur_ids = list(base_ids)
            for _round in range(2):
                lines = []
                _slots_iter = range(len(cur_ids))
                if first_locked():
                    _slots_iter = range(1, len(cur_ids))
                for slot in _slots_iter:
                    for g in items2:
                        if cur_ids[slot] == g:
                            continue
                        if g and g in cur_ids:
                            continue
                        trial = list(cur_ids)
                        trial[slot] = g
                        if not conflict_ok(trial):
                            continue
                        payload = ','.join(str(x) for x in trial)
                        if base_tag:
                            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, base_tag))
                        else:
                            lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))
                if not lines:
                    break
                got = ask(lines, 15.0, 'G')
                better = None
                for _e, tag2, ids2, dmg2 in got:
                    if _invalid(dmg2):
                        continue
                    if _dmg_better := (base_dmg is None or dmg2 < base_dmg):
                        if better is None or dmg2 < better[1]:
                            better = (ids2, dmg2, tag2)
                if better:
                    cur_ids, base_dmg, base_tag = better[0], better[1], better[2] or base_tag
                else:
                    break
            bestG[eid] = (cur_ids, base_dmg, base_tag)
    except Exception:
        bestG = {}

    rows = []
    for eid, evid in events:
        cands = []
        if eid in bestA:
            cands.append((bestA[eid][1], bestA[eid][0], ''))
        if eid in bestB:
            cands.append((bestB[eid][1], cur, bestB[eid][0]))
        if eid in bestC:
            cands.append((bestC[eid][1], bestC[eid][0], bestC[eid][2]))
        if eid in bestD:
            cands.append((bestD[eid][1], bestD[eid][0], bestD[eid][2]))
        if eid in bestE:
            cands.append((bestE[eid][1], bestE[eid][0], bestE[eid][2]))
        if eid in bestF:
            cands.append((bestF[eid][1], bestF[eid][0], bestF[eid][2]))
        if eid in bestG:
            cands.append((bestG[eid][1], bestG[eid][0], bestG[eid][2]))
        def _safe(c):
            return dup_ok(c[1], _allowed_dups(st))
        cands = [c for c in cands if _safe(c)]
        # 技能类建议只丢弃 0 < dmg < 当前*0.3 的正伤害偏差值；回血(dmg<=0)不参与过滤
        _base2 = base.get(eid)
        if _base2 is not None and 0 < _base2 < 100000000:
            cands = [c for c in cands
                     if not (c[2] and c[2][:1] in ('c', 'k', 's')
                             and 0 < c[0] < _base2 * 0.3)]
            # 哨兵(>=1e8)一律剔除；全是哨兵时保留原值，避免整行消失
            _finite = [c for c in cands if c[0] < 100000000]
            if _finite:
                cands = _finite
        _cur_skills = set(int(x) for x in (st.get('combo') or []) if x)

        def _is_permute(c):
            tg = c[2] or ''
            if not tg.startswith('c'):
                return False
            try:
                arrp = [int(x) for x in tg[1:].split(',') if x not in ('', '-1')]
            except ValueError:
                return False
            return set(x for x in arrp if x > 0) == _cur_skills

        cands = [c for c in cands if not _is_permute(c)]
        if not cands:
            continue
        # 普攻判负（哨兵）时：有限伤害含回血优先。负错误哨兵不是回血。
        if _base2 is not None and _base2 >= 100000000:
            _valid = [c for c in cands if -9999999999999 < c[0] < 100000000]
            _tagged = [c for c in _valid if c[2]]
            if _tagged:
                cands = _tagged
            elif _valid:
                cands = _valid
            else:
                # 连回血都没有才显示哨兵；先拿掉负哨兵，避免 min() 当成巨额回血
                cands = [c for c in cands if c[0] > -9999999999999]
                if not cands:
                    continue
        dmg, ids, tag = min(cands, key=lambda x: x[0])
        rows.append((eid, base.get(eid, dmg), ids, dmg, tag))

    try:
        dbg = {
            'cur': cur, 'slots': slots,
            'A': len(bestA), 'B': len(bestB), 'C': len(bestC),
            'D': len(bestD), 'E': len(bestE), 'F': len(bestF), 'G': len(bestG),
            'near': near if 'near' in dir() else [],
        }
        json.dump(dbg, open(os.path.join(HERE, 'out', 'phase_debug.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
    except Exception:
        pass

    try:
        json.dump({'at': time.strftime('%H:%M:%S'), 'timings': _timings},
                  open(os.path.join(IO, 'phase_times.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
    except Exception:
        pass

    try:
        _emit_current(st, events, cur, slots)
    except Exception:
        pass

    # 让游戏裁决「推荐值」（含光环）。带技能的候选也送进去：
    # 注入端支持 k<slot>_<id> 标签，会临时改 combo 再求值。
    # 「当前伤害」不再重复求值——它已经由 dsh_mobcur（地图红字本体）拿到，
    # 这里的 rows 里 base 就是那个值，再算一次纯属浪费（每只怪省一次往返）。
    _GEVAL = set()
    try:
        import ingame as _ig7
        _cur7 = ','.join(str(x) for x in cur[:slots])
        # eid → 最近的刷新点 id：同 eid 多刷新点必须按显示的那个求值
        _evid7 = {}
        for _pe, _pv in events:
            _evid7.setdefault(_pe, _pv)
        _rows7 = []
        for _e7, _b7, _i7, _d7, _t7 in rows:
            _cand7 = ','.join(str(x) for x in (_i7 or [])[:slots])
            # base 有游戏红字值（dsh_mobcur）时不用再算当前；没有、或拿到的是哨兵
            # （9999999999999 / >=1e8）时，才补算一次。否则 _b7 会退化成模型值或哨兵，
            # 面板就会拿「最优」和它比，算出 -9999999981705 这种荒唐差值。
            if not _eval_ok(base.get(_e7)) and _cur7:
                try:
                    _r7 = _ig7.eval_once(_e7, slots, [_cur7], timeout=6.0, evid=_evid7.get(_e7, 0))
                    if _r7 and _eval_ok(_r7[0][1]):
                        _b7 = _r7[0][1]
                except Exception:
                    pass
            # 可信度闸：有些怪（领域怪/猎手怪）的红字走 $floorenemies+$fledam，
            # 求值走的是 Enemy_property.new(eid,evid)，两条路不一样，求值会系统性偏低。
            # 用「当前装备」求一次和红字对比，差太多说明这条路对这只怪不适用，整行丢掉，
            # 面板显示「仅近处计算」而不是给出错得离谱的推荐。
            if _cur7 and _eval_ok(base.get(_e7)):
                _ok_cur7 = True
                try:
                    _rc7 = _ig7.eval_once(_e7, slots, [_cur7], timeout=6.0, evid=_evid7.get(_e7, 0))
                    if _rc7 and _eval_ok(_rc7[0][1]):
                        _bv = float(base.get(_e7))
                        if abs(_rc7[0][1] - _bv) > max(1.0, abs(_bv) * 0.2):
                            _ok_cur7 = False
                except Exception:
                    pass
                if not _ok_cur7:
                    continue
            if _cand7:
                _best_d = None
                try:
                    _r8 = _ig7.eval_once(_e7, slots, [_cand7], tags=[_t7 or ''], timeout=6.0, evid=_evid7.get(_e7, 0))
                    if _r8:
                        _best_d = _r8[0][1]
                except Exception:
                    pass
                if _eval_ok(_best_d):
                    _d7 = _best_d
                    _GEVAL.add(_e7)
            _rows7.append((_e7, _b7, _i7, _d7, _t7))
        rows = _rows7
    except Exception:
        pass
    # 第 6 列事件 id、第 7 列「是否经游戏求值」：
    # evid 让面板区分同种怪的不同刷新点；'g' 表示这行是游戏裁决过的（含光环），
    # 面板据此决定要不要显示「最优 vs 当前」的差值。
    _evid_map = {}
    for _pe, _pv in events:
        _evid_map.setdefault(_pe, _pv)
    _atomic_write(OUT, '\n'.join('%d|%d|%s|%d|%s|%d|%s' % (
        e, b, ','.join(str(x) for x in i2), d2, t2 or '', _evid_map.get(e, 0),
        'g' if e in _GEVAL else '')
        for e, b, i2, d2, t2 in rows))
    # 充能建议：带「充能」的装备，保留技能标签，分别试开/关
    try:
        _evd = dict(events_for(st))
        _v181 = st.get('v181') or {}
        _charge_ids = []
        for _g in cur:
            if not _g:
                continue
            try:
                _row = (live.DB.get('Weapons') or [])[_g]
                _desc = str((_row or {}).get('description') or '')
            except Exception:
                _desc = ''
            if _desc.startswith('充能'):
                _cur_v = int(_v181.get(str(_g), 0) or 0)
                if _cur_v in (-1, 0):
                    _charge_ids.append(int(_g))
        try:
            with open(os.path.join(IO, 'dsh_charge_dbg.txt'), 'w', encoding='utf-8') as _df:
                _df.write('cur=%r\nids=%r\nrows=%d\nhave_live_db=%r\n' % (
                    cur, _charge_ids, len(rows), (live.DB is not None)))
        except Exception:
            pass
        _adv = []
        if os.environ.get('DSH_CHARGE_ADV') == '1' and _charge_ids and rows:
            _lines = []
            _meta = []
            for _r in rows:
                _e = _r[0]
                _ev = _evd.get(_e, 0)
                _tg = _r[4] or ''
                for _arr in (_r[2], cur):
                    for _state in (-1, 0):
                        _spec = ';'.join('%d:%d' % (i, _state) for i in _charge_ids)
                        _lines.append('%d|%s|%d|%d|%s|%d||%s' % (
                            _e, ','.join(str(x) for x in _arr), slots, _ev, _tg, 0, _spec))
                        _meta.append((_e, _state))
            _res = ask(_lines, 25.0, 'H')
            try:
                with open(os.path.join(IO, 'dsh_charge_dbg.txt'), 'a', encoding='utf-8') as _af:
                    _af.write('ask lines=%d res=%d ids=%r\n' % (len(_lines), len(_res), _charge_ids))
            except Exception:
                pass
            _best = {}
            for _i, (_e, _tag, _ids, _dmg) in enumerate(_res):
                if _invalid(_dmg) or _i >= len(_meta):
                    continue
                _state = _meta[_i][1]
                if _e not in _best or _dmg < _best[_e][0]:
                    _best[_e] = (_dmg, _state, list(_ids))
            _cur_on = all(int(_v181.get(str(i), 0) or 0) == -1 for i in _charge_ids)
            _cur_stv = -1 if _cur_on else 0
            try:
                with open(os.path.join(IO, 'dsh_charge_dbg.txt'), 'a', encoding='utf-8') as _af:
                    _af.write('best=%r cur_stv=%r charge_ids=%r v181=%r rows=%r\n' % (
                        _best, _cur_stv, _charge_ids, _v181, [(r[0], r[3], r[4]) for r in rows]))
            except Exception:
                pass
            for _r in rows:
                _b = _best.get(_r[0])
                if not _b:
                    continue
                _dmg2, _stv2, _ids2 = _b
                if _dmg2 < _r[3] and _stv2 != _cur_stv:
                    _adv.append('%d|%d|%d|%d|%s' % (_r[0], _evd.get(_r[0], 0), _stv2, _dmg2,
                                                    ','.join(str(x) for x in _ids2)))
        _atomic_write(os.path.join(IO, 'dsh_charge.txt'), '\n'.join(_adv))
        # 被动建议：遍历所有可选的被动（潮/川/川潮悲歌 各级），找比当前更优的
        try:
            _vsel = st.get('vsel') or {}
            _cur284 = 0
            try:
                _cur284 = int(_vsel.get('284') or 0)
            except (TypeError, ValueError):
                _cur284 = 0
            # 可选的被动技能 id（都是 scope=3 的被动）：
            #   226 冰海之潮Lv1 / 253 冰海之潮Lv2
            #   227 冰海之川Lv1 / 254 冰海之川Lv2 ← 254 会让 Ruby 自身
            #     ZeroDivisionError（93706232:1001 的 maxhp/a[2].to_i，a[2]=0），
            #     游戏里选了应该也会崩，所以排除
            #   328 川潮悲歌Lv2 / 331 川潮悲歌Lv3
            PASSIVES = (226, 227, 253, 328, 331)
            if _cur284 not in PASSIVES:
                _cur284 = 227
            _others = [x for x in PASSIVES if x != _cur284]
            _padv = []
            if os.environ.get('DSH_PASSIVE_ADV') == '1' and rows and _others:
                _lines = []
                _meta = []
                for _r in rows:
                    _e = _r[0]
                    _ev = _evd.get(_e, 0)
                    _tg = _r[4] or ''
                    for _p in _others:
                        for _arr in (_r[2], cur):
                            _lines.append('%d|%s|%d|%d|%s|%d|%d|' % (
                                _e, ','.join(str(x) for x in _arr), slots,
                                _ev, _tg, 0, _p))
                            _meta.append((_e, _p))
                # 每怪 2 套装备 × (可选被动数) 条，超时按条数放大
                _pres = ask(_lines, 25.0 + 8.0 * len(_others), 'I')
                _pbest = {}
                for _i, (_e, _tag, _ids, _dmg) in enumerate(_pres):
                    if _invalid(_dmg) or _i >= len(_meta):
                        continue
                    if _e not in _pbest or _dmg < _pbest[_e][0]:
                        _pbest[_e] = (_dmg, list(_ids), _meta[_i][1])
                for _r in rows:
                    _b = _pbest.get(_r[0])
                    if not _b:
                        continue
                    if _b[0] < _r[3]:
                        _padv.append('%d|%d|%d|%d|%s' % (
                            _r[0], _evd.get(_r[0], 0), _b[2], _b[0],
                            ','.join(str(x) for x in _b[1])))
            _atomic_write(os.path.join(IO, 'dsh_passive.txt'), '\n'.join(_padv))
        except Exception:
            pass
    except Exception:
        pass
    except Exception:
        try:
            import traceback as _tb
            with open(os.path.join(IO, 'dsh_charge_err.txt'), 'w', encoding='utf-8') as _ef:
                _ef.write(_tb.format_exc())
        except Exception:
            pass
    try:
        hist_path = os.path.join(HERE, 'out', 'gear_history.json')
        hist = {}
        if os.path.exists(hist_path):
            with open(hist_path, encoding='utf-8') as hf:
                hist = json.load(hf) or {}
        for eid, base2, ids, dmg, tag in rows:
            hist[str(eid)] = [ids, dmg]
        with open(hist_path, 'w', encoding='utf-8') as hf:
            json.dump(hist, hf, ensure_ascii=False)
    except Exception:
        pass
    return [(e, b, i2, d2) for e, b, i2, d2, _t in rows]


def _refresh_locked(quiet=False):
    st = live.read_state()
    if not st:
        return []
    _wait_world()
    try:
        _ev = events_for(st)
        _cur = [int(x) for x in (st.get('equips') or [])]
        _slots = int(st.get('slots') or 2)
        _emit_current(st, _ev, _cur, _slots)
    except Exception:
        pass
    events = events_for(st)
    if not events:
        return []
    slots, cur, combos, _items = build_combos(st)

    # 装备/技能变化 → 必须完整枚举；只有属性/血量变化才允许快速路径
    _loadout = '%s|%s|%s' % (st.get('equips'), st.get('skills'), st.get('slots'))
    _sig_path = os.path.join(IO, 'last_loadout.txt')
    _last = ''
    try:
        with open(_sig_path, encoding='utf-8', errors='replace') as lf:
            _last = lf.read().strip()
    except OSError:
        pass
    _loadout_changed = (_loadout != _last)
    if _loadout_changed:
        try:
            with open(_sig_path, 'w', encoding='utf-8') as lf:
                lf.write(_loadout)
        except OSError:
            pass

    quick = {}
    if False and not _loadout_changed:
        try:
            quick = quick_check(st, events, cur, slots, 15.0)
        except Exception:
            quick = {}
    if quick:
        need_full = False
        for _eid, (_qd, _qb) in quick.items():
            if _qb < _qd - max(3.0, abs(_qd) * 0.08):
                need_full = True
                break
        if not need_full:
            adv = {}
            try:
                adv = slot_advice(st, events, cur, slots,
                                  dict((e, v[0]) for e, v in quick.items()), 3, 20.0)
            except Exception:
                adv = {}
            # 读现有结果，只有更优才覆盖
            _old = {}
            try:
                with open(OUT, encoding='utf-8', errors='replace') as of:
                    for ln in of:
                        p3 = ln.strip().split('|')
                        if len(p3) < 4:
                            continue
                        try:
                            _old[int(p3[0])] = (int(p3[1]),
                                                [int(x) for x in p3[2].split(',') if x != ''],
                                                int(p3[3]),
                                                p3[4] if len(p3) > 4 else '')
                        except ValueError:
                            continue
            except OSError:
                _old = {}

            rows = []
            for _eid, (_qd, _qb) in quick.items():
                _ids = cur
                _dmg = _qd
                _tag = ''
                _a = adv.get(_eid)
                if _a:
                    _tag = _a[0]
                    if _a[1] < _dmg:
                        _ids, _dmg = cur, _a[1]
                _prev = _old.get(_eid)
                if _prev and _prev[2] <= _dmg:
                    rows.append((_eid, _prev[0], _prev[1], _prev[2], _prev[3]))
                else:
                    rows.append((_eid, _qd, _ids, _dmg, _tag))
            # 与 _three_phase 同样固定 6 列：eid|base|ids|dmg|tag|evid
            _evid_map = {}
            for _pe, _pv in events:
                _evid_map.setdefault(_pe, _pv)
            _atomic_write(OUT, '\n'.join('%d|%d|%s|%d|%s|%d' % (
                e, b, ','.join(str(x) for x in i2), d2, t2 or '', _evid_map.get(e, 0))
                for e, b, i2, d2, t2 in rows))
            return [(e, b, i2, d2) for e, b, i2, d2, _t in rows]

    try:
        _res = _three_phase(st, events, cur, slots, quiet)
    except Exception:
        _res = []
    if _res:
        return _res

    black = load_blacklist()
    lines = []
    for eid, evid in events:
        keep = [c for c in combos
                if _combo_ok(st, eid, c, cur)
                and ('%d|%d|%s' % (eid, evid, ','.join(str(x) for x in c))) not in black]
        if not keep:
            keep = [cur]
        payload = ';'.join(','.join(str(x) for x in c) for c in keep)
        lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))
    SEQ = 'SEQ %d' % time.time_ns()
    with open(REQ, 'w', encoding='ascii') as f:
        f.write(SEQ + '\n' + '\n'.join(lines))
    try:
        with open(LOG, 'a', encoding='utf-8') as lf:
            lf.write('--- REQ ' + str(time.time()) + chr(10))
    except OSError:
        pass
    if os.path.exists(RESP):
        os.remove(RESP)
    if not quiet:
        print('%d 个怪物事件，每只 %d 组候选，启动计算实例 ...' % (len(events), len(combos)))

    import calc_server
    calc_server.ensure()

    def wait_resp(seconds=20.0):
        t0 = time.time()
        while time.time() - t0 < seconds:
            if os.path.exists(RESP):
                return True
            try:
                if calc_server.beat_age() > 35.0:
                    if not quiet:
                        print('实例心跳停止，判定卡死')
                    return False
            except Exception:
                pass
            time.sleep(0.05)
        return False

    if not wait_resp():
        if not quiet:
            print('计算超时，重启常驻实例后重试 ...')
        try:
            add_blacklist_from_log()
        except Exception:
            pass
        calc_server.stop()
        calc_server.ensure()
        try:
            black2 = load_blacklist()
            SEQ = 'SEQ %d' % time.time_ns()
            payload = open(REQ, encoding='ascii', errors='replace').read()
            body = payload.split('\n', 1)[1] if '\n' in payload else payload
            kept = []
            for line in body.split('\n'):
                parts = line.split('|')
                if len(parts) >= 3:
                    key = '%s|%s|%s' % (parts[0], parts[3] if len(parts) > 3 else '0', parts[1])
                    if key in black2:
                        continue
                kept.append(line)
            with open(REQ, 'w', encoding='ascii') as f:
                f.write(SEQ + '\n' + '\n'.join(kept))
        except OSError:
            pass
        if not wait_resp(30.0):
            if not quiet:
                print('重试仍超时，放弃本次计算')
            return []
    if not os.path.exists(RESP):
        if not quiet:
            print('没有结果，日志：%s' % LOG)
        return []

    exact = {}
    for row in (st.get("mobdmg") or []):
        try:
            exact[int(row.get("eid", -1))] = int(row.get("dmg", -1))
        except (TypeError, ValueError):
            continue

    best = {}
    cur_dmg = {}
    for line in open(RESP, encoding='utf-8', errors='replace'):
        parts = line.strip().split('|')
        # 响应为 eid|evid|arr|dmg|sp|tag，与 ask() 一致
        if len(parts) < 6:
            continue
        try:
            eid = int(parts[0])
            _evid = int(parts[1])
            ids = [int(x) for x in parts[2].split(',') if x != '']
            dmg = int(parts[3])
            tag = parts[5]
        except ValueError:
            continue
        if _invalid(dmg):
            continue
        if ids == cur:
            cur_dmg[eid] = dmg
        old = best.get(eid)
        if old is None or dmg < old[1]:
            best[eid] = (ids, dmg, tag)

    rows = []
    skipped = 0
    for eid, (ids, dmg, tag) in best.items():
        base = exact.get(eid)
        calc_cur = cur_dmg.get(eid)
        if base is not None and base != -1 and calc_cur is not None and calc_cur != -1:
            limit = max(3.0, abs(base) * 0.15)
            if abs(calc_cur - base) > limit:
                skipped += 1
                continue
        if base is None or base < 0:
            base = cur_dmg.get(eid, dmg)
        rows.append((eid, base, ids, dmg, tag))
    if skipped:
        print('跳过 %d 只：计算实例与游戏当前值偏差过大（事件光环/协同未计入）' % skipped)

    advice = {}
    try:
        equip_dmg = dict((e, v[1]) for e, v in best.items())
        advice = slot_advice(st, events, cur, slots, equip_dmg, 3, 20.0)
    except Exception:
        advice = {}
    merged = []
    for eid, base, ids, dmg, tag0 in rows:
        tag = tag0
        a = advice.get(eid)
        if a:
            tag = a[0]
            if a[1] < dmg:
                ids, dmg = cur, a[1]
        merged.append((eid, base, ids, dmg, tag))

    # 固定 6 列：eid|base|ids|dmg|tag|evid（tag 为空占位，evid 供面板区分刷新点）
    _evid_map = {}
    for _pe, _pv in events:
        _evid_map.setdefault(_pe, _pv)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join('%d|%d|%s|%d|%s|%d' % (
            eid, base, ','.join(str(x) for x in ids), dmg, tag or '', _evid_map.get(eid, 0))
            for eid, base, ids, dmg, tag in merged))

    # 历史推荐（跨图复用同 id）
    try:
        hist_path = os.path.join(HERE, 'out', 'gear_history.json')
        hist = {}
        if os.path.exists(hist_path):
            with open(hist_path, encoding='utf-8') as hf:
                hist = json.load(hf) or {}
        for eid, base, ids, dmg, tag in merged:
            hist[str(eid)] = [ids, dmg]
        with open(hist_path, 'w', encoding='utf-8') as hf:
            json.dump(hist, hf, ensure_ascii=False)
    except Exception:
        pass
    return [(eid, base, ids, dmg) for eid, base, ids, dmg, _t in merged]


def main():
    rows = refresh()
    if not rows:
        print('没有结果')
        return 1
    print('已写出 %d 条 -> %s' % (len(rows), OUT))
    for eid, base, ids, dmg in sorted(rows):
        names = [live.gear_name(g) if g else '空' for g in ids]
        foe = str((live.DB["Enemies"][eid] or {}).get("name") or eid).split(':')[0]
        text = ('回%d' % (-dmg)) if dmg < 0 else ('损%d' % dmg)
        print('  %-10s %s -> %s（当前 %d）' % (foe, ' + '.join(names), text, base))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
