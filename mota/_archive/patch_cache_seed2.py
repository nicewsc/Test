p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

assert 'cached_seed_combos' not in s
anchor = 'def build_combos(st):'
helper = '''def cached_seed_combos(st, slots, limit=10):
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
                p = ln.rstrip('\\n').split('|')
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


def build_combos(st):'''
s = s.replace(anchor, helper, 1)

old = """            combos = combos[:200]
    if cur not in combos:"""
assert old in s, 'cap anchor'
new = """            _seeds = cached_seed_combos(st, slots)
            for _sd in _seeds:
                if _sd not in combos:
                    combos.append(_sd)
                for _slot in range(slots):
                    for _g in items:
                        if _g == _sd[_slot]:
                            continue
                        _c = _sd[:]
                        _c[_slot] = _g
                        _nz = [x for x in _c if x]
                        if len(_nz) != len(set(_nz)):
                            continue
                        if _c not in combos:
                            combos.append(_c)
            combos = combos[:200]
    if cur not in combos:"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('cache seeds integrated')
