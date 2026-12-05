p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = "def build_combos(st):"
assert anchor in s

helper = '''def cached_seed_combos(st, slots, limit=10):
    """从缓存里取这只怪历史最优配装，作为搜索种子。"""
    try:
        _map = int(st.get('map') or 0)
    except (TypeError, ValueError):
        return []
    eids = set()
    try:
        eids = set(int(k) for k in (dict(monster_events(st)) or {}).keys())
    except Exception:
        eids = set()
    if not eids:
        return []
    best = {}
    try:
        with open(os.path.join(IO, 'calc_cache.txt'), encoding='utf-8', errors='replace') as f:
            for ln in f:
                p = ln.rstrip('\\n').split('|')
                if len(p) < 12 or p[0] != 'V4':
                    continue
                try:
                    if int(p[1]) != _map:
                        continue
                    eid = int(p[5])
                    if eid not in eids:
                        continue
                    if p[8] not in ('', '-') or p[9] not in ('P-', 'P'):
                        continue
                    arr = [int(x) for x in p[7].split(',') if x != '']
                    dmg = int(float(p[-1]))
                except ValueError:
                    continue
                if dmg <= 0 or dmg >= 100000000:
                    continue
                arr = (arr + [0] * slots)[:slots]
                key = tuple(arr)
                if eid not in best or dmg < best[eid][0]:
                    best[eid] = (dmg, key)
                elif key not in [k for _d, k in [best[eid]]]:
                    pass
    except OSError:
        return []
    out = []
    for _d, key in best.values():
        out.append(list(key))
    return out[:limit]


def build_combos(st):'''
if 'cached_seed_combos' not in s:
    s = s.replace(anchor, helper, 1)

old = """        else:
            # 组合爆炸：锁定首格（武器位），枚举其余格 + 单格替换 + 权重排序截断"""
new = """        else:
            # 组合爆炸：缓存种子 + 单格邻域 + 权重补充"""
assert old in s, 'branch anchor'
s = s.replace(old, new, 1)

old2 = """            combos = combos[:60]"""
new2 = """            # 缓存种子：历史上这只怪的最优配装，再做单格邻域
            _seeds = cached_seed_combos(st, slots)
            for _s in _seeds:
                if _s not in combos:
                    combos.append(_s)
                for _slot in range(slots):
                    for _g in items:
                        if _g == _s[_slot]:
                            continue
                        _c = _s[:]
                        _c[_slot] = _g
                        _nz = [x for x in _c if x]
                        if len(_nz) != len(set(_nz)):
                            continue
                        if _c not in combos:
                            combos.append(_c)
            combos = combos[:180]"""
assert old2 in s, 'cap anchor'
s = s.replace(old2, new2, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('cache-seeded neighborhood search added')
