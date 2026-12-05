p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    owned = list(st.get("weapons") or []) + list(st.get("armors") or []) + [g for g in cur if g]
    items = [0] + sorted(set(int(g) for g in owned))"""
assert old in s, 'items anchor'
new = """    owned = list(st.get("weapons") or []) + list(st.get("armors") or []) + [g for g in cur if g]
    items = [0] + sorted(set(int(g) for g in owned))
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
                break
    except Exception:
        pass"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('chapter pools wired into build_combos')
