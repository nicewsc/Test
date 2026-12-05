p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 阶段 A 保留前 5 名
old = """    resA = ask(lines, 30.0)
    base = {}
    bestA = {}
    for eid, tag, ids, dmg in resA:
        if dmg == -1:
            continue
        if ids[:slots] == cur[:slots]:
            base[eid] = dmg
        if eid not in bestA or dmg < bestA[eid][1]:
            bestA[eid] = (ids, dmg)"""
new = """    resA = ask(lines, 30.0)
    base = {}
    bestA = {}
    topA = {}
    for eid, tag, ids, dmg in resA:
        if dmg == -1:
            continue
        if ids[:slots] == cur[:slots]:
            base[eid] = dmg
        if eid not in bestA or dmg < bestA[eid][1]:
            bestA[eid] = (ids, dmg)
        lst = topA.setdefault(eid, [])
        lst.append((dmg, ids))
    for eid in topA:
        topA[eid] = [t[1] for t in sorted(topA[eid], key=lambda x: x[0])[:5]]"""
assert old in s, 'phase A block missing'
s = s.replace(old, new, 1)

# 阶段 B 保留前 5 个 tag
old2 = """        for eid, tag, ids, dmg in ask(lines, 30.0):
            if dmg == -1 or not tag:
                continue
            if eid not in bestB or dmg < bestB[eid][1]:
                bestB[eid] = (tag, dmg)"""
new2 = """        topB = {}
        for eid, tag, ids, dmg in ask(lines, 30.0):
            if dmg == -1 or not tag:
                continue
            if eid not in bestB or dmg < bestB[eid][1]:
                bestB[eid] = (tag, dmg)
            topB.setdefault(eid, []).append((dmg, tag))
        for eid in topB:
            topB[eid] = [t[1] for t in sorted(topB[eid], key=lambda x: x[0])[:5]]"""
assert old2 in s, 'phase B block missing'
s = s.replace(old2, new2, 1)

# 阶段 D：装备前5 × 技能前5 交叉
old3 = """    rows = []
    for eid, evid in events:"""
new3 = """    # 阶段 D：装备前 5 × 技能前 5 交叉验证
    bestD = {}
    try:
        if hurt and slot_tags:
            lines = []
            for eid, evid in hurt:
                eqs = topA.get(eid) or [cur]
                tgs = topB.get(eid) or []
                if not tgs:
                    continue
                for eq in eqs[:5]:
                    payload = ','.join(str(x) for x in eq)
                    for tag in tgs[:5]:
                        lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
            if lines:
                for eid, tag, ids, dmg in ask(lines, 30.0):
                    if dmg == -1:
                        continue
                    if eid not in bestD or dmg < bestD[eid][1]:
                        bestD[eid] = (ids, dmg, tag)
    except Exception:
        bestD = {}

    rows = []
    for eid, evid in events:"""
assert old3 in s, 'rows anchor missing'
s = s.replace(old3, new3, 1)

old4 = """        if eid in bestC:
            cands.append((bestC[eid][1], bestC[eid][0], bestC[eid][2]))"""
new4 = """        if eid in bestC:
            cands.append((bestC[eid][1], bestC[eid][0], bestC[eid][2]))
        if eid in bestD:
            cands.append((bestD[eid][1], bestD[eid][0], bestD[eid][2]))"""
assert old4 in s, 'cands block missing'
s = s.replace(old4, new4, 1)

open(p, 'w', encoding='utf-8').write(s)
print('phase D cross check added')
