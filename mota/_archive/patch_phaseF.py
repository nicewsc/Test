p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    rows = []
    for eid, evid in events:"""
new = """    # 阶段 F：最近 3 只，试「两个槽位同时换技能」
    bestF = {}
    try:
        if skills and near:
            lines = []
            pairs = []
            for i in range(10):
                for j in range(i + 1, 10):
                    for a in skills:
                        for b in skills:
                            if a == b:
                                continue
                            pairs.append((i, a, j, b))
            for eid, evid in events:
                if eid not in near:
                    continue
                eq = (bestE.get(eid) or bestA.get(eid) or (cur, 0))[0]
                payload = ','.join(str(x) for x in eq)
                for i, a, j, b in pairs:
                    arr = [-1] * 10
                    arr[i] = a
                    arr[j] = b
                    tag = 'c' + ','.join(str(x) for x in arr)
                    lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
            if lines:
                for eid, tag, ids, dmg in ask(lines, 40.0):
                    if dmg == -1:
                        continue
                    if eid not in bestF or dmg < bestF[eid][1]:
                        bestF[eid] = (ids, dmg, tag)
    except Exception:
        bestF = {}

    rows = []
    for eid, evid in events:"""
assert old in s, 'rows anchor missing'
s = s.replace(old, new, 1)

old2 = """        if eid in bestE:
            cands.append((bestE[eid][1], bestE[eid][0], bestE[eid][2]))"""
new2 = """        if eid in bestE:
            cands.append((bestE[eid][1], bestE[eid][0], bestE[eid][2]))
        if eid in bestF:
            cands.append((bestF[eid][1], bestF[eid][0], bestF[eid][2]))"""
assert old2 in s, 'cands missing'
s = s.replace(old2, new2, 1)

s = s.replace("'D': len(bestD), 'E': len(bestE),", "'D': len(bestD), 'E': len(bestE), 'F': len(bestF),", 1)

open(p, 'w', encoding='utf-8').write(s)
print('phase F (two-slot skills) added')
