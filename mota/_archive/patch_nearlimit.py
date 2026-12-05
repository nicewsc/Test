p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) 三阶段开头计算 near 集合
old = """    slots_n = slots
    base_combos = None"""
new = """    px = int(st.get('x') or 0)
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
    near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:3])"""
assert old in s, 'phase head missing'
s = s.replace(old, new, 1)

# 2) 阶段 C 只做 near
s = s.replace("""        for eid, evid in events:
            tag = bestB.get(eid)
            if not tag:
                continue""",
              """        for eid, evid in events:
            if eid not in near:
                continue
            tag = bestB.get(eid)
            if not tag:
                continue""", 1)

# 3) 阶段 D 只做 near
s = s.replace("""            for eid, evid in hurt:
                eqs = topA.get(eid) or [cur]""",
              """            for eid, evid in hurt:
                if eid not in near:
                    continue
                eqs = topA.get(eid) or [cur]""", 1)

open(p, 'w', encoding='utf-8').write(s)
print('cross phases limited to nearest 3')
