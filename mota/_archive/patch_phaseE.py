p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    rows = []
    for eid, evid in events:"""
new = """    # 阶段 E：最近 3 只怪，装备前 20 × 全部槽位标签（兜住「换装备+换槽位」）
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
        near = sorted([e[0] for e in events], key=lambda x: dist.get(x, 9999))[:3]
        all_tags = ['n'] + slot_tags
        lines = []
        if all_tags:
            for eid, evid in events:
                if eid not in near:
                    continue
                eqs = topA.get(eid) or [cur]
                if cur not in eqs:
                    eqs = eqs + [cur]
                for eq in eqs[:20]:
                    payload = ','.join(str(x) for x in eq)
                    for tag in all_tags:
                        lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
        if lines:
            for eid, tag, ids, dmg in ask(lines, 40.0):
                if dmg == -1:
                    continue
                if eid not in bestE or dmg < bestE[eid][1]:
                    bestE[eid] = (ids, dmg, tag)
    except Exception:
        bestE = {}

    rows = []
    for eid, evid in events:"""
assert old in s, 'rows anchor missing'
s = s.replace(old, new, 1)

old2 = """        if eid in bestD:
            cands.append((bestD[eid][1], bestD[eid][0], bestD[eid][2]))"""
new2 = """        if eid in bestD:
            cands.append((bestD[eid][1], bestD[eid][0], bestD[eid][2]))
        if eid in bestE:
            cands.append((bestE[eid][1], bestE[eid][0], bestE[eid][2]))"""
assert old2 in s, 'cands missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('phase E nearby cross added')
