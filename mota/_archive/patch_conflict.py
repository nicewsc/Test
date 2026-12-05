p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = 'def cached_seed_combos('
assert anchor in s

helper = '''_CONFLICT_CACHE = {'mtime': None, 'pairs': []}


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


def cached_seed_combos('''
s = s.replace(anchor, helper, 1)

# build_combos 末尾过滤
old = """    if cur not in combos:
        combos.append(cur[:])"""
assert old in s, 'tail anchor'
new = """    combos = [c for c in combos if conflict_ok(c)]
    if cur not in combos:
        combos.append(cur[:])"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('conflict filter wired into build_combos')
